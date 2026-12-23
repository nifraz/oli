ITEM = "#list .it"


def test_fold(library, open_page):
    page = open_page(library)
    assert page.js("HD.fold('  É.R. Ünni—Krishnan! ')") == "e r unni krishnan"
    assert page.js("HD.fold('காதல் கொண்டேன்')") == "காதல் கொண்டேன்"
