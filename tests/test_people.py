"""Who listens at a shared server: profiles, PINs, devices, the owner, and what each one saves."""
import threading

import pytest

import people


class Clock:
    def __init__(self):
        self.now = 1_800_000_000.0

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def store(clock):
    with people.People(None, code="ABCD-2345", clock=clock) as p:
        yield p


def refused(status, f, *args, **more):
    with pytest.raises(people.Refused) as e:
        f(*args, **more)
    assert e.value.status == status, e.value
    return e.value


def test_a_profile_and_its_devices(store):
    key, me = store.add("  Anna  ", "", "Phone")
    assert me["name"] == "Anna" and not me["owner"] and not me["pin"]
    again, same = store.enter(me["id"], "", "Laptop")
    assert again != key and same["id"] == me["id"]
    assert store.who(key).profile == store.who(again).profile == me["id"]
    assert store.who("") is None and store.who("nonsense") is None
    assert [p["name"] for p in store.everyone()] == ["Anna"]
    assert {d["label"]: d["here"] for d in store.devices(store.who(key))} == {"Phone": True, "Laptop": False}


def test_the_key_itself_is_not_kept(tmp_path):
    with people.People(tmp_path / "people.db") as p:
        key, _ = p.add("Anna", "1234", "Phone")
    kept = b"".join(f.read_bytes() for f in tmp_path.iterdir())
    assert key.encode() not in kept and b"1234" not in kept
    with people.People(tmp_path / "people.db") as p:  # after a restart
        assert p.who(key).name == "Anna"


def test_names(store):
    store.add("Anna", "", "")
    refused(409, store.add, "anna ", "", "")  # nobody could tell them apart
    for bad in ("", "   ", "x" * 41, 5, None):
        refused(400, store.add, bad, "", "")
    _, me = store.add("இளையா\x00\n", "", "")
    assert me["name"] == "இளையா"


@pytest.mark.parametrize("pin", ["123", "123456789", "12a4", 1234, "１２３４"])
def test_a_pin_is_4_to_8_digits(store, pin):
    refused(400, store.add, "Anna", pin, "")
    assert store.everyone() == []


def test_a_wrong_pin(store, clock):
    _, me = store.add("Anna", "1234", "")
    assert store.everyone()[0]["pin"] is True
    refused(401, store.enter, me["id"], "", "")  # no guess
    for _ in range(5):
        refused(401, store.enter, me["id"], "9999", "")
    refused(429, store.enter, me["id"], "1234", "")  # also the right one has to wait now
    clock.now += 31
    assert store.enter(me["id"], "1234", "")[1]["name"] == "Anna"
    refused(401, store.enter, me["id"], "9999", "")  # and it starts from the beginning
    assert store.enter(me["id"], "1234", "")
    refused(404, store.enter, "gone", "", "")


def test_the_wait_grows(store, clock):
    _, me = store.add("Anna", "1234", "")
    waits = []
    for _ in range(5):
        refused(401, store.enter, me["id"], "9999", "")
    for _ in range(4):
        waits.append(refused(429, store.enter, me["id"], "9999", "").wait)
        clock.now += waits[-1] + 1
        refused(401, store.enter, me["id"], "9999", "")
    assert waits == sorted(waits) and waits[-1] > waits[0] and max(waits) <= people.LONGEST_WAIT


def test_many_guesses_at_once_count_one_by_one(store):
    _, me = store.add("Anna", "1234", "")
    said = []

    def guess(pin):
        try:
            store.enter(me["id"], pin, "")
        except people.Refused as e:
            said.append(e.status)
    jobs = [threading.Thread(target=guess, args=(f"{n:04}",)) for n in range(5000, 5030)]
    [j.start() for j in jobs]
    [j.join() for j in jobs]
    assert said.count(401) == people.TRIES and said.count(429) == 30 - people.TRIES


def test_too_many_new_profiles(store, clock):
    for n in range(people.NEW_AN_HOUR):
        store.add(f"P{n}", "", "", "10.0.0.5")
    refused(429, store.add, "One more", "", "", "10.0.0.5")
    store.add("Somebody else", "", "", "10.0.0.6")
    clock.now += 3601
    store.add("One more", "", "", "10.0.0.5")


def test_changing_a_profile(store):
    key, me = store.add("Anna", "", "")
    store.add("Ben", "", "")
    refused(409, store.change, store.who(key), name="ben")
    store.change(store.who(key), name="ANNA")  # her own name, written in another way
    store.change(store.who(key), pin="4321")
    refused(401, store.enter, me["id"], "", "")
    assert store.enter(me["id"], "4321", "")[1]["name"] == "ANNA"
    store.change(store.who(key), pin="")
    assert store.enter(me["id"], "", "")


def test_signing_out(store):
    key, me = store.add("Anna", "", "Phone")
    other, _ = store.enter(me["id"], "", "Laptop")
    stranger, _ = store.add("Ben", "", "Tablet")
    laptop = next(d["id"] for d in store.devices(store.who(key)) if d["label"] == "Laptop")
    refused(404, store.leave, store.who(stranger), laptop)
    store.leave(store.who(key), laptop)
    assert store.who(other) is None and store.who(key)
    store.leave(store.who(key))
    assert store.who(key) is None and store.who(stranger)


# ---- the owner
def test_the_owner_needs_the_code_and_a_pin(store):
    key, _ = store.add("Anna", "", "")
    refused(401, store.own, store.who(key), "WRONG")
    refused(409, store.own, store.who(key), "ABCD-2345")  # anyone could choose this name
    store.change(store.who(key), pin="1234")
    store.own(store.who(key), " abcd2345 ")  # as people type it
    assert store.who(key).owner and store.everyone()[0]["owner"]
    refused(409, store.change, store.who(key), pin="")


def test_guessing_the_code(store, clock):
    key, _ = store.add("Anna", "1234", "")
    for _ in range(people.TRIES):
        refused(401, store.own, store.who(key), "WRONG")
    refused(429, store.own, store.who(key), "ABCD-2345")
    clock.now += 31
    store.own(store.who(key), "ABCD-2345")


def test_an_owner_without_a_profile(store):
    """A server without profiles still has things that only its owner may do."""
    key, _ = store.own(None, "ABCD-2345", "Desk")
    who = store.who(key)
    assert who.owner and who.profile is None
    assert store.everyone() == []


def test_the_code_can_be_read_and_typed():
    codes = {people.new_code() for _ in range(200)}
    assert len(codes) == 200 and all(len(c) == 9 and c[4] == "-" and not set(c) & set("01OIL") for c in codes)


def test_only_the_owner_manages_others(store):
    anna, me = store.add("Anna", "1234", "")
    ben, him = store.add("Ben", "5678", "")
    refused(403, store.unpin, store.who(ben), me["id"])
    refused(403, store.remove, store.who(ben), me["id"])
    store.own(store.who(anna), "ABCD-2345")
    store.unpin(store.who(anna), him["id"])
    assert store.enter(him["id"], "", "")
    store.remove(store.who(anna), him["id"])
    assert store.who(ben) is None and [p["name"] for p in store.everyone()] == ["Anna"]
    refused(404, store.remove, store.who(anna), him["id"])


def test_an_owner_whose_pin_goes_is_the_owner_no_more(store):
    """Else whoever chooses that name next would be."""
    anna, me = store.add("Anna", "1234", "")
    ben, _ = store.add("Ben", "5678", "")
    for key in (anna, ben):
        store.own(store.who(key), "ABCD-2345")
    store.unpin(store.who(ben), me["id"])
    assert not store.who(anna).owner


def test_one_removes_oneself(store):
    key, me = store.add("Anna", "", "")
    store.sync(store.who(key), 0, [["fav", "s1", 1, 5]])
    store.remove(store.who(key), me["id"])
    assert store.everyone() == [] and store.db.execute("SELECT count(*) FROM record").fetchone() == (0,)


# ---- what they save
def pull(store, key, since=0):
    out = store.sync(store.who(key), since, [])
    return out["rev"], {(k, i): v for k, i, v, _ in out["changes"]}


def test_changes_go_to_the_other_devices(store):
    phone, me = store.add("Anna", "", "")
    desk, _ = store.enter(me["id"], "", "")
    said = store.sync(store.who(phone), 0, [["fav", "s1", 1, 5], ["rate", "s1", 4, 6]])
    assert said["done"] and said["changes"] == []
    rev, has = pull(store, desk)
    assert rev == said["rev"] and has == {("fav", "s1"): 1, ("rate", "s1"): 4}
    assert pull(store, desk, rev) == (rev, {})
    store.sync(store.who(desk), rev, [["fav", "s1", None, 7]])  # no longer a favourite
    assert pull(store, phone, rev)[1] == {("fav", "s1"): None}


def test_whoever_is_behind_hears_first(store):
    """Nothing is written over what a device has not seen. It puts both together and comes again."""
    phone, me = store.add("Anna", "", "")
    desk, _ = store.enter(me["id"], "", "")
    first = store.sync(store.who(phone), 0, [["rate", "s1", 4, 6]])
    late = store.sync(store.who(desk), 0, [["rate", "s1", 2, 5]])
    assert not late["done"] and late["changes"] == [["rate", "s1", 4, 6]] and late["rev"] == first["rev"]
    assert store.sync(store.who(desk), late["rev"], [["rate", "s1", 2, 9]])["done"]
    assert pull(store, phone)[1] == {("rate", "s1"): 2}


def test_profiles_do_not_mix(store):
    anna, _ = store.add("Anna", "", "")
    ben, _ = store.add("Ben", "", "")
    store.sync(store.who(anna), 0, [["fav", "s1", 1, 5]])
    assert pull(store, ben) == (0, {})


def test_a_lot_comes_in_parts(store, monkeypatch):
    monkeypatch.setattr(people, "PART", 100)
    phone, me = store.add("Anna", "", "")
    desk, _ = store.enter(me["id"], "", "")
    store.sync(store.who(phone), 0, [["log", f"{n}|s", n, 5] for n in range(250)])
    since, got, more, parts = 0, [], True, 0
    while more:
        out = store.sync(store.who(desk), since, [])
        since, more, parts = out["rev"], out["more"], parts + 1
        got += out["changes"]
    assert parts == 3 and len({i for _, i, _, _ in got}) == 250
    # and while there is more to hear, nothing is taken
    assert not store.sync(store.who(desk), 0, [["fav", "x", 1, 1]])["done"]


@pytest.mark.parametrize("bad", [[["nonsense", "k", 1, 1]], [["fav", "k" * 401, 1, 1]], [["fav", 5, 1, 1]], [["fav", "k", 1, "x"]], [["fav", "k", 1, float("nan")]],
                                 [["fav", "k", 1]], "x", [5], [["fav", "k", "x" * (people.BIGGEST + 1), 1]],
                                 [["fav", "\ud800", 1, 1]], [["fav", "k", float("nan"), 1]]])
def test_what_is_wrong_changes_nothing(store, bad):
    key, _ = store.add("Anna", "", "")
    good = [["fav", "good", 1, 1]]
    refused(400, store.sync, store.who(key), 0, good + bad if isinstance(bad, list) else bad)
    assert pull(store, key) == (0, {})


@pytest.mark.parametrize("since", [-1, "0", None, 1.5, True, 99])
def test_a_place_that_never_was(store, since):
    key, _ = store.add("Anna", "", "")
    if since == 99:  # the server was set back to an older copy: the device has to begin again
        assert store.sync(store.who(key), 99, [["fav", "x", 1, 1]])["again"]
    else:
        refused(400, store.sync, store.who(key), since, [])


def test_nobody_fills_the_disk(store, monkeypatch):
    monkeypatch.setattr(people, "ROOM", 1000)
    key, _ = store.add("Anna", "", "")
    rev = store.sync(store.who(key), 0, [["lists", "a", "x" * 700, 1]])["rev"]
    refused(413, store.sync, store.who(key), rev, [["lists", "b", "x" * 700, 1]])
    assert store.sync(store.who(key), rev, [["lists", "a", "y" * 800, 1]])["done"]  # in place of the other


def test_a_clock_that_is_wrong(store, clock):
    """What a device with a clock in the future changed would win for ever."""
    key, _ = store.add("Anna", "", "")
    store.sync(store.who(key), 0, [["rate", "s", 3, clock.now + 9e9]])
    assert store.sync(store.who(key), 0, [])["changes"][0][3] == clock.now


def test_half_a_letter(store):
    """A damaged tag can hold one, and must not stop everything else."""
    key, _ = store.add("Anna", "", "")
    store.sync(store.who(key), 0, [["lists", "Mine", ["\ud800", "அ"], 1]])
    assert pull(store, key)[1] == {("lists", "Mine"): ["\ud800", "அ"]}


def test_without_a_profile_nothing_is_kept(store):
    key, _ = store.own(None, "ABCD-2345")
    refused(403, store.sync, store.who(key), 0, [])


def test_two_at_once(tmp_path):
    with people.People(tmp_path / "p.db") as p:
        key, me = p.add("Anna", "", "")
        keys = [key, *(p.enter(me["id"], "", "")[0] for _ in range(5))]

        def work(n):
            since = 0
            for i in range(20):
                while True:
                    out = p.sync(p.who(keys[n]), since, [["log", f"{n}|{i}", 1, 1]])
                    since = out["rev"]
                    if out["done"]:
                        break
        jobs = [threading.Thread(target=work, args=(n,)) for n in range(6)]
        [j.start() for j in jobs]
        [j.join() for j in jobs]
        assert len(p.sync(p.who(key), 0, [])["changes"]) == 120


# ---- shared playlists
SONGS = [{"id": "a", "t": "One", "a": ["X"]}, {"id": "b", "t": "Two", "a": []}]


@pytest.fixture
def three():
    with people.People() as p:
        yield p, *(p.who(p.add(name, "", "", str(n))[0]) for n, name in enumerate(("Asha", "Ravi", "Mina")))


def _seen(p, who):
    return [x["name"] for x in p.shared(who, {})["lists"]]


def test_who_sees_a_shared_playlist(three):
    p, asha, ravi, mina = three
    one = p.share(asha, " Rain ", SONGS, False, [ravi.profile, "nobody", asha.profile], False)["id"]
    assert [_seen(p, w) for w in (asha, ravi, mina)] == [["Rain"], ["Rain"], []]
    assert p.shared(asha, {})["lists"] == [{"id": one, "name": "Rain", "by": "Asha", "mine": True, "edit": True, "all": False, "rev": 1, "everyone": False, "with": [ravi.profile], "songs": SONGS}]
    assert p.shared(ravi, {})["lists"] == [{"id": one, "name": "Rain", "by": "Asha", "mine": False, "edit": False, "all": False, "rev": 1, "songs": SONGS}]
    assert "songs" not in p.shared(ravi, {one: 1})["lists"][0]
    p.share(asha, None, None, True, [], True, one)
    assert _seen(p, mina) == ["Rain"] and p.shared(mina, {})["lists"][0]["edit"]
    p.share(asha, None, None, False, [mina.profile], True, one)
    assert [_seen(p, w) for w in (ravi, mina)] == [[], ["Rain"]]


def test_changing_a_shared_playlist(three):
    p, asha, ravi, mina = three
    one = p.share(asha, "Rain", SONGS, False, [ravi.profile], False)["id"]
    with pytest.raises(people.Refused, match="Only Asha") as e:
        p.edit(ravi, one, 1, "Rain", [])
    assert e.value.status == 403
    with pytest.raises(people.Refused) as e:  # someone who does not see it hears nothing about it
        p.edit(mina, one, 1, "Rain", [])
    assert e.value.status == 404
    p.share(asha, None, None, False, [ravi.profile], True, one)
    assert p.edit(ravi, one, 1, "Mine now", SONGS[:1]) == {"done": True, "rev": 2}
    late = p.edit(asha, one, 1, "Rainy", SONGS + SONGS)
    assert not late["done"] and late["list"]["rev"] == 2 and late["list"]["songs"] == SONGS[:1] and late["list"]["name"] == "Rain"
    assert p.edit(asha, one, 2, "Rainy", SONGS)["done"] and _seen(p, ravi) == ["Rainy"]


def test_an_end_to_sharing(three):
    p, asha, ravi, mina = three
    one = p.share(asha, "Rain", SONGS, True, [], True)["id"]
    p.unshare(ravi, one)  # only out of Ravi's sight
    assert [_seen(p, w) for w in (asha, ravi, mina)] == [["Rain"], [], ["Rain"]]
    p.share(asha, None, None, True, [], False, one)  # and it stays so
    assert _seen(p, ravi) == []
    p.share(asha, None, None, False, [ravi.profile], False, one)  # but not when it is for Ravi by name
    assert _seen(p, ravi) == ["Rain"]
    p.unshare(asha, one)
    assert [_seen(p, w) for w in (asha, ravi, mina)] == [[], [], []]
    p.share(ravi, "Sun", SONGS, True, [], True)
    p.remove(ravi, ravi.profile)
    assert _seen(p, mina) == []


@pytest.mark.parametrize("name,songs,chosen", [("", SONGS, []), (None, SONGS, []), ("x" * 201, SONGS, []), ("A", None, []), ("A", [{"id": 1}], []), ("A", ["x"], []),
                                              ("A", [{"id": "a", "t": "x" * 2_100_000, "a": []}], []), ("A", SONGS, "all"), ("A", SONGS, [1])])
def test_a_bad_shared_playlist(three, name, songs, chosen):
    p, asha, *_ = three
    with pytest.raises(people.Refused) as e:
        p.share(asha, name, songs, False, chosen, False)
    assert e.value.status == 400 and _seen(p, asha) == []


def test_sharing_needs_a_profile(three):
    p, *_ = three
    for ask in (lambda w: p.shared(w, {}), lambda w: p.share(w, "A", SONGS, True, [], True), lambda w: p.edit(w, "x", 1, "A", SONGS), lambda w: p.unshare(w, "x")):
        for who in (None, p.who(p.own(None, p.code)[0])):
            with pytest.raises(people.Refused) as e:
                ask(who)
            assert e.value.status == 403


def test_not_too_many(three, monkeypatch):
    p, asha, *_ = three
    monkeypatch.setattr(people, "SHARED", 2)
    for n in range(2):
        p.share(asha, str(n), SONGS, True, [], True)
    with pytest.raises(people.Refused) as e:
        p.share(asha, "3", SONGS, True, [], True)
    assert e.value.status == 413


# ---- what plays on the other devices of a profile ----

@pytest.fixture
def two(store):
    phone, me = store.add("Anna", "", "Phone")
    laptop, _ = store.enter(me["id"], "", "Laptop")
    return store.who(phone), store.who(laptop)


def test_a_command_reaches_the_page_that_waits(two, clock):
    phone, laptop = two
    links, got = people.Links(clock), []
    links.here(laptop, "Laptop", "t1", {"t": "Song", "on": True}, 0)
    clock.now += 3
    seen = links.others(phone, "t2", None, 0)
    assert seen["there"] == [{"tab": "t1", "label": "Laptop", "state": {"t": "Song", "on": True}, "age": 3}]
    waits = threading.Thread(target=lambda: got.append(links.here(laptop, "Laptop", "t1", None, 20)))
    waits.start()
    links.tell(phone, "t1", {"do": "next"})
    waits.join(5)
    assert got == [{"do": [{"do": "next"}]}]
    # one that came while nobody waited is there the next time, once
    links.tell(phone, "t1", {"do": "toggle"})
    assert links.here(laptop, "Laptop", "t1", {"t": "Song"}, 0) == {"do": []}  # it only told something
    assert links.here(laptop, "Laptop", "t1", None, 1) == {"do": [{"do": "toggle"}]}


def test_others_wait_for_news(two, clock):
    phone, laptop = two
    links, got = people.Links(clock), []
    known = links.others(phone, "t2", None, 0)["version"]
    waits = threading.Thread(target=lambda: got.append(links.others(phone, "t2", known, 20)))
    waits.start()
    links.here(laptop, "Laptop", "t1", {"t": "Song"}, 0)
    waits.join(5)
    assert [x["tab"] for x in got[0]["there"]] == ["t1"]
    assert links.others(laptop, "t1", None, 0)["there"] == []  # not itself


def test_only_the_same_profile(store, two, clock):
    phone, laptop = two
    stranger = store.who(store.add("Ravi", "", "Tablet")[0])
    links = people.Links(clock)
    links.here(laptop, "Laptop", "t1", {"t": "Song"}, 0)
    assert links.others(stranger, "t9", None, 0)["there"] == []
    refused(404, links.tell, stranger, "t1", {"do": "next"})
    refused(403, links.here, phone, "Phone", "t1", None, 0)  # the page of another device
    for bad in (None, [], "next", {"do": 1}):
        refused(400, links.tell, phone, "t1", bad)
    refused(400, links.here, laptop, "Laptop", "", {}, 0)
    refused(400, links.here, laptop, "Laptop", "t1", [1], 0)


def test_a_page_that_is_gone(two, clock):
    phone, laptop = two
    links = people.Links(clock)
    links.here(laptop, "Laptop", "t1", {"t": "Song"}, 0)
    clock.now += links.GONE + 1
    assert links.others(phone, "t2", None, 0)["there"] == []
    refused(404, links.tell, phone, "t1", {"do": "next"})
    for i in range(links.TABS):
        links.here(laptop, "Laptop", f"n{i}", {}, 0)
    refused(429, links.here, laptop, "Laptop", "one more", {}, 0)
    links.forget(phone, laptop.device)
    refused(404, links.tell, phone, "n0", {"do": "next"})


def test_nobody_waits_when_the_server_stops(two):
    links = people.Links()
    waits = [threading.Thread(target=links.here, args=(two[0], "", "a", None, 25)), threading.Thread(target=links.others, args=(two[1], "b", 1, 25))]
    for t in waits:
        t.start()
    links.close()
    for t in waits:
        t.join(3)
    assert not any(t.is_alive() for t in waits)


def test_until_waits_for_the_right_state(two, clock):
    """What was told before does not count, and what comes after only when it is right."""
    phone, laptop = two
    links, got = people.Links(clock), []
    links.here(laptop, "Laptop", "t1", {"on": True, "n": 1}, 0)
    known = links.told(phone, "t1")
    assert links.until(phone, "t1", known, lambda s: s["on"], .05) == (None, False)
    waits = threading.Thread(target=lambda: got.append(links.until(phone, "t1", known, lambda s: s["on"], 20)))
    waits.start()
    links.here(laptop, "Laptop", "t1", {"on": False, "n": 2}, 0)
    links.here(laptop, "Laptop", "t1", {"on": True, "n": 3}, 0)
    waits.join(5)
    assert got == [({"on": True, "n": 3}, True)]
    links.here(laptop, "Laptop", "t1", {"on": False, "n": 4}, 0)
    assert links.until(phone, "t1", known, lambda s: s["on"], .05) == ({"on": False, "n": 4}, False)
    assert links.told(phone, "nobody") == 0 and links.until(phone, "nobody", 0, lambda s: True, .05) == (None, False)
