/* ---- help, keys and about ---- one window. A point of Help is [title, text, where it is, more words that find it]. {spot} in the text is the key of that action, and <Ctrl+K> is a key too.
   "Where" opens what is needed and gives the element to light up */
const visible_=e=>e?.getClientRects().length?e:null;
const inPane=(k,sel)=>{need(k);const r=P[k]?.root;return sel&&visible_(r?.querySelector(sel))||r},onHome=t=>{const r=inPane('home');return[...r.querySelectorAll('.ways button')].find(b=>b.textContent===t)||r};
/* a button of the player bar, or the place where it can be brought back */
const onBar=i=>{if(visible_($(i)))return $(i);HD.settings('bar');return $('barticks')},inSet=(k,i)=>{HD.settings(k);return $(i).closest('.ln,label.c')||$(i)},theBox=()=>$('q'),theSongs=()=>inPane('songs'),theLine=()=>$('line');
const HELP=[
['Find',[['Search','Type a title, an album or a person. Actors and directors work too, when the film details are there. Spelling matters little: “kadhal” finds “Kaadhalan”. Songs that only sound the same come last.',theBox],
  ['Back to where you were','<Alt+←> or the back button of the mouse goes to the search, the filter, the album or the tab before, and <Alt+→> forward again.',null,'history undo'],
  ['What you looked for last','Click the empty search box for your last searches and albums.',theBox,'recent history'],
  ['By a line you remember','Type some words of the lyrics in the search box or in <Ctrl+K>, in Tamil or in English letters.',theBox,'lyrics sung'],
  ['Find or do anything','<Ctrl+K> finds songs, albums and people, and does nearly everything Oli can do. “+ 2 versions” there opens the other versions of a song, also with <→>. Details lists them too.',()=>visible_($('ck'))||$('q'),'commands versions'],
  ['Only some songs','Click names in Filter. Ctrl+click picks several. Right-click a name for all songs by that person, or to leave them out.',()=>inPane('filter'),'composer singer actor year genre'],
  ['Keep a search','“Save search”, beside the search box, or on a phone in the menu there, keeps the words and filters in the Playlists panel.',()=>visible_($('savesearch'))||$('q'),'save'],
  ['Go to a letter','The letters beside a long list go to a place in it. Point at one for its parts, such as Ka, Ki and Ko, or drag along them. When the list is sorted by year or time, they are decades or minutes.',()=>inPane('songs','.abc'),'alphabet strip'],
  ['Where is this song?','{spot} shows the song that plays in its list.',()=>inPane('songs','.spot')]]],
['Play',[['Play a list','Double-click a song. The rest of that list lines up after it.',theSongs],
  ['Play next, and more','Point at a song: the button on its cover plays it, and the two over its time are “Play next” and “More”. A right-click has playlists, the queue, a mix of similar songs, its folder and more. It works on the player bar too.',theSongs,'menu right-click folder'],
  ['Drag songs','Drag songs or an album to a place in Playing, or to a playlist in “Playlists”. A short line shows where they will go.',theSongs,'drop mouse'],
  ['Go back or forward','Click in the progress bar, or turn the mouse wheel over it for 5 seconds. {back} and {forward} go 10. The wheel moves every other slider too. Point at the bar for the time there, and for the line that is sung if the lyrics have times.',theLine,'rewind seek wheel'],
  ['Mark a moment','{mark} marks it, and you can write a note. Click the mark on the progress bar to go there.',theLine,'bookmark note'],
  ['Music without an end','“Endless” in Playing adds similar songs when the queue runs low.',()=>inPane('queue','.endless'),'endless'],
  ['A queue you left','“Queues” in Playing brings it back, at the same song and second.',()=>inPane('queue','.queues'),'earlier queues'],
  ['Stop by itself','The stopwatch stops the music after a while, a song, an album or three songs. It gets quiet slowly.',()=>onBar('sleep'),'sleep timer'],
  ['On a phone','Tap a song to play it. Its three dots have the stars, the heart, playlists and more. Tap the song at the bottom, or pull it up, for its waveform, the format and size of its file, shuffle, repeat and the sleep timer. The lyrics, the equaliser and the spectrum open in there, in the place of the cover, and “Next” opens the queue. The lit button or the small cover brings the cover back. Hold a button to read its name. The screen stays on while you read the lyrics of the song that plays. The three dots beside the search box have Filter, Details, Lyrics and the sound tools.',null,'mobile touch android iphone small screen'],
  ['With a finger','On the cover of the song that plays, or on the player at the bottom, push to the side for the next song or the one before. Pull the player up to open the song that plays, and its cover down to close it. In Playing, drag a song by the lines at its end to move it.',null,'swipe gesture reorder mobile touch phone tablet'],
  ['On a tablet','The songs stay, with one panel beside them. The names above that panel change it to Playing, Details or Lyrics, and the button at the end of the tabs puts it away. Filter opens over the songs.',null,'ipad touch side panel'],
  ['Mini player','{mini} opens a small window that stays on top. Drag its corner, or press its last button: it is a slim bar, a card, a big cover with the next songs, or the skin’s own object such as a cassette. A click on the cover shows the song in Oli, and the mouse wheel changes the volume.',()=>onBar('mini'),'small window cassette'],
  ['Full screen','{full} shows the same view as before, without the browser around it.',()=>onBar('full')]]],
['Discover',[['Home','The albums you played last, everything shuffled, films released on this day, albums you liked and have not played for 60 days, and albums you have never played.',()=>inPane('home'),'rediscover'],
  ['A journey','Finds a way from one song to another in which each song fits the one before it. “Journey from here…” is in the menu of a song.',()=>onHome('Journey')],
  ['Pick a DJ','A DJ lines up songs with one idea, and says why.',()=>onHome('Pick a DJ'),'radio'],
  ['Calm or lively','Listens to your songs, for as long as you let it, and then draws a map of them. Mixes and journeys use it, and Filter gets a list for it.',()=>onHome('Calm or lively'),'mood map'],
  ['Guess the song','Plays five seconds and gives four answers.',()=>onHome('Guess the song'),'game quiz'],
  ['Playlists that fill themselves','“+ Rules” in Playlists makes one, such as songs by one composer you haven’t played for 90 days.',()=>inPane('lists','.rules'),'smart rules'],
  ['Songs you skip','They come up less in mixes, with DJs and in shuffle. “Often skipped” in Playlists lists them.',()=>inPane('lists')]]],
['Know more',[['A card about it','Rest on a cover for a card about the song or the album.',theSongs,'hover'],
  ['A cover in large','Click the cover in the player bar or in Details. Another click makes it small again.',()=>$('now').querySelector('.cov'),'picture zoom'],
  ['Names that are cut off','Point at one to read all of it. Rest on a button or a heading, and it says what a click does.',()=>inPane('songs','.hd'),'hover'],
  ['A composer or singer','“About …” over the song list, or with a right-click on a name, opens a page about them: years, partners, and albums you have not played.',()=>inPane('filter'),'person artist'],
  ['The story of a film','“Story” in Details opens the Wikipedia text about the film, if the film details have it.',()=>inPane('details','.story_'),'wikipedia'],
  ['Your listening','Statistics, in “Panels”, shows what you listen to and when. Click a day there to see its songs.',()=>inPane('stats'),'statistics diary']]],
['Lyrics',[['Tamil or English letters','Tamil words can be shown as they are, in English letters, or both. Choose it at the top of the Lyrics panel. {lyrics} shows or hides it.',()=>inPane('lyrics'),'script transliteration'],
  ['Give the lines their times','The clock in the Lyrics panel: play the song and press the space bar as each line begins. The times can be saved as an .lrc file, which other players read.',()=>inPane('lyrics','.clock'),'lrc timing'],
  ['Sing along','{sing} shows the words big on the whole screen.',()=>inPane('lyrics','.sing'),'karaoke']]],
['Sound',[['Sound tools','The equaliser, the live picture, the meters and the waveform work once you let the page read your music folder. It never changes it.',()=>inSet('sound','tools'),'permission folder'],
  ['Equaliser','{eq} shows or hides it. It has 10, 15 or 18 bands, and presets by genre and by tone.',()=>inPane('eq'),'bass treble'],
  ['The live picture','{spectrum} shows or hides it. Point at it for the frequency, the note, the level of both sides, and how long ago it was. Faint lines show the harmonics.',()=>inPane('spectrum'),'spectrum spectrogram'],
  ['Back in the live picture','Drag it to see the last five minutes, and turn the mouse wheel over it to see more or less time. Double-click a place to play from there. “Back to now” returns.',()=>inPane('spectrum'),'history'],
  ['Freeze and hold','{freeze} stops the picture but not the music. {hold} keeps the average of now as a line, to compare with. The button beside them has the colours, the scale and more.',()=>inPane('spectrum','.lv')],
  ['A whole song, and visuals','They are in the list above the live picture. “Whole song” shows all of a song, once it has been listened through. “Visuals” are moving pictures made from the music: click one for the next, and {picture} shows them on the full screen.',()=>inPane('spectrum'),'pictures'],
  ['Meters','Stereo, loudness and balance of what you hear. They are in “Panels”.',()=>inPane('meters'),'loudness'],
  ['Colours of the waveform','In the progress bar, red is bass, yellow is the middle with the voice, and blue is high. Settings turns the colours off.',theLine,'progress bar'],
  ['Albums that run on','“Join songs without a gap” plays an album as one piece of sound. It needs the sound tools, FLAC files, and crossfade off.',()=>inSet('sound','join'),'gapless join gap']]],
['Make it yours',[['Panels','Drag a panel by its heading to move it, and drag the gaps to resize. “Panels” shows or hides them, and can lock them.',()=>$('panels'),'layout move lock'],
  ['How the panels look','Six styles, the space between, and the headings. “…” in a heading has “Look of this panel”: songs by album or as a table, what Details shows, the size of the lyrics and more.',()=>inSet('panels','panestyles'),'style gap glass outline cards by album table two lines row height'],
  ['Room when you need it','Double-click a heading to fold the panel. {middle} leaves only the middle column. “…” enlarges a panel for a while, until <Esc>, or makes the panels of a column tabs in one place.',()=>$('sides'),'fold enlarge maximise hide columns tabs'],
  ['Tabs','Each tab is a layout. + has ready-made ones, and saves the present one as new. Right-click a tab to rename, reset or delete it.',()=>$('tabs'),'layout arrangement'],
  ['Columns','Click a column heading to sort, drag it to move it, right-click it for more columns.',()=>inPane('songs','.hd'),'sort heading'],
  ['Colours and sizes','Settings has the colours, the light of the cover, density, corners, letters, a black background, more contrast and what is in the menu of a song.',()=>inSet('look','accents'),'theme settings look'],
  ['Skins','Ten other looks, from a wooden radio to a song book, and one that you mix yourself. Each draws the progress in its own way, and skins like Cassette also dress album covers, playing rows, Side A and Side B, and the mini player. Panels and buttons stay where they are. In <Ctrl+K>, type “skin”.',()=>inSet('look','skins'),'theme look style glass radio cassette kolam song book silk amplifier text nineties spines'],
  ['The player bar','Six styles, its height, the room for the song, the names and figures on it, the progress and its buttons, in any order. A right-click on a part of the bar has the choices for it. What does not fit in a narrow window is in “More”, at its end.',()=>inSet('bar','barstyles'),'style slim island bitrate size format buttons order top'],
  ['Your own keys','Click a key in “Keys”, then press the one you want.',null,'shortcuts']]],
['Music and data',[['New music','After adding or changing music, double-click “Update Oli” in your music folder, or run <build_player.py>, and reload.',null,'update rebuild add'],
  ['What you save','Favourites, playlists and ratings are saved only in this browser. Settings can keep a copy by itself, in a file you choose once.',()=>inSet('data','auto'),'backup copy export'],
  ['A window of its own','“Oli” in your music folder opens a window of its own, which you can pin to the taskbar.',null,'taskbar shortcut app'],
  ['Oli as an app','Opened from its web address in Chrome or Edge, Oli can be installed: “Install Oli” in Settings. It then has a window of its own, and opens your folder by itself.',()=>inSet('app','verlook'),'install window desktop program folder permission'],
  ['More room at the top','In the window of the installed Oli, click the small arrow beside its buttons. The title bar goes, and the tabs and the search take its place. Drag an empty part of that row to move the window.',null,'title bar arrow window controls'],
  ['From the taskbar','A right-click on the icon of the installed Oli has previous, play or pause, next, “Shuffle everything” and “Search”.',null,'taskbar menu icon controls installed shuffle search'],
  ['Songs from elsewhere','Drop music files on the page, or open them with the installed Oli from the file manager. They play next, and are not added to your library.',null,'open with file manager drop download outside'],
  ['Your folder without asking','In a tab, the browser asks for your folder at each visit. Choose “Allow on every visit” when it does, or install Oli.',null,'permission allow every visit folder'],
  ['New versions','Oli says when there is a new one, and changes only when you choose “Restart”. Player.html looks only when you ask it to.',()=>inSet('app','verlook'),'update version release restart'],
  ['If the drive drops out','The next three songs still play when the sound tools are on. Then Oli waits, and goes on when the drive is back.',null,'usb disconnected'],
  ['Songs that can’t play','Chrome and Edge can’t play .m4a (ALAC) songs. They are marked and skipped, unless they come from your own server. Oli leaves out AIFF, WMA and APE files.',null,'alac m4a aiff wma ape formats mp3'],
  ['A secure address','From another computer, browsers keep some things for addresses that begin with https: the live view, the meters, songs joined without a gap, downloads, and Oli as an app of its own. The README says how to get one.',null,'http https certificate server phone install offline']]]];
/* the keys by what they are for. Those that can't be changed are [what, keys] */
const KEYGROUPS=[['Play',['play','next','prev','back','forward','louder','quieter','favourite','mark']],['In a list of songs',[['Move through the songs','↑ ↓'],['Play','Enter'],['Go to a letter, and its next part','Shift+A–Z'],['Rate, 0 clears','0–5'],['Select all','Ctrl+A'],['Remove from playlist or queue','Delete'],['Move the song there','Alt+↑ ↓']]],
  ['Show or hide',['queue','details','lyrics','eq','spectrum','middle','sing','mini','full']],['Find',['search',['Find or do anything','Ctrl+K'],['Back to where you were','Alt+← →'],'spot','help']],['The live picture',['picture','freeze','hold']]];
const keyText=(p,t)=>{for(const x of t.split(/(\{\w+\}|<[^>]+>)/))if(/^[{<]/.test(x)){const k=x[0]==='<'?x.slice(1,-1):HD.KEYS[x.slice(1,-1)];el('kbd',x[0]==='<'?k:k?keyName(k):'(no key)',p)}else p.append(x)};

const helpBox=$('help'),helpFind=helpBox.querySelector('nav input'),helpNav=helpBox.querySelector('nav .to'),helpPage=helpBox.querySelector('.page'),helpHead=helpBox.querySelector('h2');
let helpAt='topics',topic='Find',waiting=null,taken=null;
/* i: 'help', 'keys' or 'about' */
function info(i,at){for(const d of document.querySelectorAll('.sheet'))d.close();$('set').hidden=true;showEnd();helpAt=i==='help'?'topics':i;if(at)topic=at;helpFind.value='';waiting=taken=null;paintHelp();helpBox.showModal();if(i!=='help')helpNav.querySelector('[aria-pressed=true]')?.focus({preventScroll:true})}
for(const[t]of HELP)el('button',t,helpNav).dataset.t=t;el('hr',null,helpNav);el('button','Keys',helpNav).dataset.p='keys';el('button','About Oli',helpNav).dataset.p='about';
helpNav.onclick=e=>{const b=e.target.closest('button');if(!b)return;helpAt=b.dataset.p||'topics';if(b.dataset.t)topic=b.dataset.t;helpFind.value='';waiting=taken=null;paintHelp()};helpFind.oninput=()=>{waiting=taken=null;paintHelp()};
function paintHelp(stay){const y=stay?helpPage.scrollTop:0,q=helpFind.value.trim(),at=q?'found':helpAt;helpPage.replaceChildren();helpPage.dataset.p=at;for(const b of helpNav.querySelectorAll('button'))b.setAttribute('aria-pressed',!q&&(b.dataset.p?b.dataset.p===helpAt:helpAt==='topics'&&b.dataset.t===topic));
  helpHead.textContent={found:'Found',keys:'Keys',about:'About Oli'}[at]||topic;helpHead.parentNode.classList.toggle('over',at==='about');if(at==='found')foundIn(q);else if(at==='keys')paintKeys();else if(at==='about')paintAbout();else for(const x of HELP.find(h=>h[0]===topic)[1])point(x);helpPage.scrollTop=y}
function point(x,where){const r=el('div',null,helpPage,'point'),t=el('b',x[0],r);if(where)el('span','in '+where,t,'m s');keyText(el('p',null,r,'m'),x[1]);const b=x[2]?el('button','Show me',r,'btn'):x[0]==='Your own keys'?el('button','Keys',r,'btn'):null;if(b)b.onclick=()=>x[2]?showMe(x):info('keys')}
/* one letter is a key, and more are words */
const helpWords=x=>' '+HD.fold([x[0],x[1].replace(/\{(\w+)\}/g,(m,a)=>ACTIONS[a][0]),x[3]].join(' ')),fixedKeys=KEYGROUPS.flatMap(g=>g[1]).filter(Array.isArray);
function foundIn(q){const one=q.length===1&&q.toLowerCase(),want=HD.fold(q).split(' ').filter(Boolean),fits=t=>want.length>0&&want.every(w=>t.includes(' '+w)),now=HD.KEYS;
  const points=one?[]:HELP.flatMap(([t,xs])=>xs.filter(x=>fits(helpWords(x))).map(x=>[x,t])).sort(([p],[q])=>fits(' '+HD.fold(q[0]))-fits(' '+HD.fold(p[0]))),keys=Object.keys(ACTIONS).filter(a=>one?now[a]===one:fits(' '+HD.fold(ACTIONS[a][0]))),fixed=fixedKeys.filter(([t,k])=>one?k==='0–5'&&/[0-5]/.test(one):fits(' '+HD.fold(t+' '+k)));
  for(const[x,t]of points)point(x,t);if(keys.length||fixed.length){if(!one)el('h3','Keys',helpPage);for(const k of[...keys,...fixed])keyLine(helpPage,k)}if(!helpPage.children.length)el('p',one?'The key '+keyName(one)+' does nothing yet.':'Nothing about “'+q+'” here.',helpPage,'m')}

/* ---- keys ---- only what differs from the first keys is saved. A key has one action */
const setKeys=keys=>{const own=Object.fromEntries(Object.entries(keys).filter(([a,k])=>ACTIONS[a]&&ACTIONS[a][1]!==k));setSetting('keys',Object.keys(own).length?own:undefined)};
const focusKey=a=>helpPage.querySelector('.key[data-a='+a+']')?.focus({preventScroll:true});
const giveKey=(a,k,sure)=>{const keys=HD.KEYS,had=k&&Object.keys(ACTIONS).find(x=>x!==a&&keys[x]===k);waiting=taken=null;if(had&&!sure)taken={a,k,had};else{keys[a]=k;if(had)keys[had]='';setKeys(keys)}paintHelp(true);const go=helpPage.querySelector('.askk .go');if(go)go.focus({preventScroll:true});else focusKey(a)};
function keyLine(par,x){const r=el('div',null,par,'kline');if(Array.isArray(x)){el('span',x[0],r);el('kbd',x[1],r);return}
  const k=HD.KEYS[x],[name,first]=ACTIONS[x];r.dataset.k=x;el('span',name,r);if(k!==first)action(r,'undo','undo','Back to '+keyName(first),()=>giveKey(x,first));
  const b=el('button',waiting===x?'Press a key…':k?keyName(k):'None',r,'key'+(waiting===x?' wait':!k?' none_':k!==first?' own':''));b.dataset.a=x;b.setAttribute('aria-label',name+': '+b.textContent);b.onclick=()=>{waiting=x;taken=null;paintHelp(true);focusKey(x)};
  if(taken?.a===x){const d=el('div',null,r,'askk'),{k,had}=taken;d.setAttribute('role','alert');el('span',keyName(k)+' is for “'+ACTIONS[had][0]+'”.',d);el('button','Use it here',d,'btn go').onclick=()=>giveKey(x,k,true);el('button','Leave it',d,'btn').onclick=()=>{taken=null;paintHelp(true);focusKey(x)}}}
/* the picture is for the eye and the mouse. The lines below say the same */
function keyboard(par){const now=HD.KEYS,of=k=>Object.keys(ACTIONS).find(a=>now[a]===k),rows=[...'1234567890|qwertyuiop|asdfghjkl|zxcvbnm,./?'.split('|').map(r=>[...r]),[' ','arrowleft','arrowup','arrowdown','arrowright']],has=new Set(rows.flat());for(const k of Object.values(now))if(k&&!has.has(k)){has.add(k);rows[4].push(k)}
  const box=el('div',null,par,'board'),START='Point at a key. The dark ones are free.',say=el('p',START,null,'m');box.setAttribute('aria-hidden','true');for(const row of rows){const d=el('div',null,box);for(const k of row){const a=of(k),rates=/^[0-5]$/.test(k),b=el('button',keyName(k),d,a||rates?'use':'');b.tabIndex=-1;b.dataset.b=k;if(k===' ')b.classList.add('space');b.onpointerenter=()=>say.textContent=keyName(k)+': '+(a?ACTIONS[a][0]:rates?'Rate the chosen songs':'free');b.onpointerleave=()=>say.textContent=START;
      if(a)b.onclick=()=>{const l=helpPage.querySelector('.kline[data-k='+a+']');for(const x of helpPage.querySelectorAll('.at'))x.classList.remove('at');l.classList.add('at');l.scrollIntoView({block:'center'})}}}box.append(say)}
function paintKeys(){keyboard(helpPage);const g=el('div',null,helpPage,'kgroups'),told=new Set(KEYGROUPS.flatMap(x=>x[1])),rest=Object.keys(ACTIONS).filter(a=>!told.has(a));for(const[t,xs]of[...KEYGROUPS,...rest.length?[['More',rest]]:[]]){const s=el('section',null,g);el('h3',t,s);for(const x of xs)keyLine(s,x)}
  const f=el('div',null,helpPage,'row');el('span','Click a key, then press the new one. Backspace leaves it without a key, and Escape as it was.',f,'m');if(Object.keys(setting('keys',{})).length)el('button','Reset all',f,'btn reset').onclick=()=>{waiting=taken=null;setKeys({});paintHelp(true)}}
helpBox.addEventListener('keydown',e=>{if(!waiting)return;e.preventDefault();e.stopPropagation();const k=e.key.toLowerCase(),a=waiting;if(k==='escape'){waiting=null;paintHelp(true);return focusKey(a)}
  if(k==='backspace')return giveKey(a,'');if(['tab','enter','shift','control','alt','altgraph','meta','capslock','dead','unidentified','process'].includes(k)||e.ctrlKey||e.metaKey||e.altKey)return;giveKey(a,k)},true);
helpBox.oncancel=e=>{if(waiting)e.preventDefault()};helpBox.onclose=()=>{waiting=taken=null};$('keysb').onclick=()=>info('keys');

/* ---- about ---- */
let newFolders=[];
/* [what, whether it is well, how it is, what to do about it, and the work] */
const states=()=>{const when=t=>new Date(t).toLocaleString([],{dateStyle:'medium',timeStyle:'short'}),data=()=>{helpBox.close();HD.settings('data')},copied=HD.store.get('copiedAt'),n=newFolders.length,canTools=HD.source.supportsDirectAudio||!!window.showDirectoryPicker;
  return[['Song list',!!LIB&&!n,!LIB?'It is missing':n?many(n,'new folder')+(n>1?' are':' is')+' not in it':'Read '+when(LIB.built),'How to update',()=>info('help','Music and data')],
    ['Sound tools',snd.on,snd.on?'On':canTools?'Off: no equaliser and no new waveforms':'This browser does not have them',canTools?'Turn on':'',async()=>{await snd.ask();if(helpBox.open&&helpAt==='about')paintHelp(true)}],
    ['Your data',!!auto.handle&&auto.able&&!auto.odd&&!auto.trouble,!auto.handle?'Only in this browser':!auto.able?'The copy waits for your permission':auto.odd||auto.trouble?'The copy was not written':'Copied by itself'+(copied?', last on '+when(copied*1000):''),auto.handle?'Look':'Keep a copy',data],
    ...PLAIN_HTTP?[['Address',false,'Not secure (http): no live view and no downloads','Why',()=>info('help','Music and data')]]:[]]};
const details_=()=>['Oli '+HD.version+(HD.build?', build '+HD.build:''),...LIB?[many(HD.songs.length,'song')+', '+many(HD.albums.length,'album')]:[],...states().map(([t,,how])=>t+': '+how),'Window: '+innerWidth+' x '+innerHeight+' at '+Math.round(devicePixelRatio*100)+'%','Browser: '+navigator.userAgent].join('\n');
/* the sun turns and grows for a moment, and the waves go out from it, one after the other */
const shine=sign=>{const g=sign.querySelector('.sun');if(lessMotion.matches)return;for(const a of g.getAnimations({subtree:true}))if(!(a instanceof CSSTransition))a.cancel();g.querySelector('path').animate([{transform:'rotate(0) scale(1)'},{transform:'rotate(180deg) scale(1.18)',offset:.5},{transform:'rotate(360deg) scale(1)'}],{duration:1100,easing:'ease-in-out'});g.querySelector('circle').animate([{transform:'scale(1)'},{transform:'scale(1.3)',offset:.5},{transform:'scale(1)'}],{duration:1100,easing:'ease-in-out'})};
const sound_=sign=>{if(lessMotion.matches)return;sign.querySelectorAll('.waves path').forEach((p,i)=>{for(const a of p.getAnimations())a.cancel();p.animate([{opacity:1,transform:'scale(1)'},{opacity:0,transform:'scale(1.15)',offset:.3},{opacity:0,transform:'scale(.6)',offset:.31},{opacity:1,transform:'scale(1)'}],{duration:640,delay:i*130,iterations:2,easing:'ease-out'})})};
function paintAbout(){const hero=el('div',null,helpPage,'hero'),covers=HD.albums.filter(a=>a.v&&a.v<=192).sort((p,q)=>p.v*37%193-q.v*37%193);
  /* always the same covers, from the first sheets, so that nothing moves and little is loaded */
  if(covers.length>=12){hero.classList.add('walled');const w=el('div',null,hero,'wall');for(let i=0;i<84;i++)HD.cover(covers[i%covers.length],54,w)}
  const sign=el('button',null,hero,'badge');sign.append($('app').querySelector('svg').cloneNode(true));sign.setAttribute('aria-label','Oli: sound and light');sign.onclick=()=>{shine(sign);sound_(sign)};
  /* the two waves are one line of the picture, and here each moves by itself */const both=sign.querySelector('.waves path');for(const d of both.getAttribute('d').split(/(?=M)/)){const p=both.cloneNode();p.setAttribute('d',d);both.parentNode.append(p)}both.remove();el('h2','Oli',hero);el('p','A player for the music you own',hero);
  const two=el('div',null,hero,'two');for(const[t,said,means,half]of[['ஒலி','oli','sound','waves'],['ஒளி','oḷi','light','sun']]){const b=el('button',null,two),light=on=>{for(const g of sign.querySelectorAll('g'))g.classList.toggle('dim',on&&!g.classList.contains(half))};el('b',t,b).lang='ta';el('i',said,b);el('span',means,b);b.onpointerenter=b.onfocus=()=>light(true);b.onpointerleave=b.onblur=()=>light(false);b.onclick=()=>half==='sun'?shine(sign):sound_(sign)}
  const go=f=>()=>{helpBox.close();f()},f=el('div',null,helpPage,'figures'),ys=HD.albums.map(a=>+(a.y||'').slice(0,4)).filter(y=>y>1000);
  for(const[n,t,act]of[[HD.songs.length,'Songs',()=>{HD.setSource({kind:'library'});need('songs')}],[HD.albums.length,'Albums',()=>need('albums')],[Math.round(sum(HD.songs)/3600),'Hours'],[ys.length?[...new Set([Math.min(...ys),Math.max(...ys)])].join('–'):'–','Years',()=>need('filter')]]){const b=el(act&&LIB?'button':'div',null,f);el('b',LIB?typeof n==='number'?n.toLocaleString('en'):n:'–',b);el('span',t,b);if(act&&LIB)b.onclick=go(act)}
  const dl=el('dl',null,helpPage,'points');for(const[t,ok,how,act,f]of states()){el('dt',t,dl);const d=el('dd',null,dl);el('i',null,d,'lamp'+(ok?'':' no'));el('span',how,d);if(!ok&&act)el('button',act,d,'btn').onclick=f}
  /* what is the same for everyone is in page.html */
  dl.append($('facts').content.cloneNode(true));
  const foot=el('div',null,helpPage,'row');el('span','Version '+HD.version+' · © 2026 Nifraz Navahz',foot,'m');el('button','Copy details',foot,'btn').onclick=()=>copy(details_(),'Copied the version, the browser and how things are.')}
HD.on('tools',()=>{if(helpBox.open&&helpAt==='about'&&!helpFind.value)paintHelp(true)});

/* ---- "Show me" ---- the window steps aside, the place in Oli is lit, and what Help says about it stays below */
/* how much of one box lies over the other */const overlap=(a,b)=>Math.max(0,Math.min(a.right,b.right)-Math.max(a.left,b.left))*Math.max(0,Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top));
let shown_=null;function showEnd(){if(!shown_)return;clearInterval(shown_.timer);shown_.ring?.remove();shown_.card.remove();shown_=null}
function showMe(x){const was={at:helpAt,topic,find:helpFind.value,y:helpPage.scrollTop,cur:UI.cur,had:keys(lay())};helpBox.close();showEnd();let e=null;try{e=x[2]()}catch(err){console.warn(err)}
  const now={cur:UI.cur,more:UI.cur===was.cur?keys(lay()).filter(k=>!was.had.includes(k)):[]},card=el('div',null,document.fullscreenElement||document.body,'pop');card.id='came';card.setAttribute('role','status');const t=el('p',null,card);el('b',x[0]+': ',t);keyText(t,x[1]);
  const again=el('button','Back to Help',card,'btn go');again.onclick=()=>{showEnd();
    /* the tab from before, and without the panel that was opened only to show it */
    if(UI.cur===now.cur){if(now.cur!==was.cur)HD.ui.use(was.cur);else for(const k of now.more)HD.ui.hide(k)}
    info('help',was.topic);helpFind.value=was.find;paintHelp();helpPage.scrollTop=was.y};action(card,'shut','x','Close',showEnd);shown_={card};
  requestAnimationFrame(()=>{if(shown_?.card!==card)return;again.focus({preventScroll:true});if(!visible_(e))return;e.scrollIntoView({block:'nearest'});const ring=shown_.ring=el('div',null,card.parentNode);ring.id='ring';
    const place=()=>{ring.hidden=!visible_(e);if(ring.hidden)return;const r=e.getBoundingClientRect(),c=card.getBoundingClientRect(),l=Math.max(2,r.left-3),t=Math.max(2,r.top-3);Object.assign(ring.style,{left:l+'px',top:t+'px',width:Math.min(innerWidth-2,r.right+3)-l+'px',height:Math.min(innerHeight-2,r.bottom+3)-t+'px'});
      /* a small thing is not to be covered by the words about it */
      const lit=ring.getBoundingClientRect();if(r.height<innerHeight/2&&overlap(lit,c))card.className='pop '+['','high','at-l','at-r','high at-l','high at-r'].map(k=>{card.className='pop '+k;return[overlap(lit,card.getBoundingClientRect()),k]}).reduce((x,y)=>y[0]<x[0]?y:x)[1]};place();shown_.timer=setInterval(place,200)})}
/* whoever tries it out sees it without the ring. The words stay until they are closed */
addEventListener('pointerdown',e=>{if(shown_?.ring&&!shown_.card.contains(e.target)){clearInterval(shown_.timer);shown_.ring.remove();shown_.ring=null}},true);
addEventListener('keydown',e=>{if(shown_&&e.key==='Escape'&&!document.querySelector('dialog[open]')&&!$('menu')){showEnd();e.stopPropagation()}},true);
