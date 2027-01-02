/* ---- playing, on the player bar ---- */
HD.on('song',()=>look());
/* two tabs of Oli should not sound together: the one that starts tells the others, and they pause */
const ME=Math.random();let told=false;const tellTabs=()=>{const on=sounding();if(on&&!told)try{localStorage.setItem('hdplayer:playing',JSON.stringify([ME,Date.now()]))}catch(e){}told=on};
addEventListener('storage',e=>{if(e.key!=='hdplayer:playing'||!e.newValue||!sounding())return;HD.toggle();HD.say('Paused, because Oli now plays in another tab.')});
function paintState(){document.body.classList.toggle('sounding',sounding());tellTabs();put($('pp'),sounding()?'pause':'play',sounding()?'Pause':'Play');mark();tell('state')}
/* until the file is open, a song that goes on where it was left (at) is shown there */
let mSeek=null,mWave=null,mT0=null,mT1=null,mSleep=null,mDown=null,mNext=null,mEq=null,mDrag=false;
/* the minutes that are left stand on the button */
const paintMsleep=()=>{const b=mSleep,text=sleepText();if(!b||b.tip===text)return;put(b,'timer',text).setAttribute('aria-pressed',!!sleepAt);if(sleepAt>0)el('sup',String(Math.max(1,Math.ceil((sleepAt-Date.now())/60000))),b)};
/* the song that comes next. The button opens the queue */
function paintMnext(){const b=mNext;if(!b)return;const s=queue[upNext(1)[0]]?.s,t=el('span',null,null,'cut');b.replaceChildren(ic('queue'),t);
  if(s){el('span','Next: ',t,'m');t.append(s.t);if(s.a.length)el('span',' · '+list(s.a),t,'m')}else el('span','Playing '+count(pos+1)+' of '+count(queue.length),t,'m')}
const paintMeq=()=>{if(!mEq)return;const on=eq.on&&snd.on;put(mEq,'eq','Equaliser'+(on?': on, '+eqName():'')).classList.toggle('dot',on)};HD.on('eq',paintMeq);
/* the album on this device: not there, on its way with a ring that fills, or there */
const jobOf=al=>dlJob&&al.s.some(s=>dlJob.ids.has(s.i))?dlJob:null;
function paintMdown(){const b=mDown,al=cur?.al;if(!b||!al)return;const job=jobOf(al),there=!job&&al.s.every(s=>s.gone||HD.offline.has(s.i));put(b,there?'check':'download',job?job.cancel?'Cancelling the download':'Downloading: '+job.done+' of '+job.total:there?'Downloaded':'Download album');
  b.setAttribute('aria-pressed',there);b.classList.toggle('going',!!job);b.style.setProperty('--done',job?job.done/job.total*100:0)}
const paintMwave=again=>{if(mWave)mWave.parentNode.classList.toggle('on',waveInto(mWave,mWave.parentNode,mSeek.value/1000,again))};
const paintMsheetTime=(t,d)=>{if(!$('msheet')?.open||!mSeek||mDrag)return;paintMsleep();mSeek.value=d?t/d*1000:0;fill(mSeek);paintMwave();if(mT0)mT0.textContent=fmt(Math.floor(t));if(mT1)mT1.textContent=bar_.right==='left'&&cur?'−'+fmt(Math.max(0,Math.floor(d)-Math.floor(t))):fmt(d)};
function paintTime(){const a=A[live],d=a.duration||cur?.d||0,t=!cur?0:a.readyState?a.currentTime:a.at||0;if(dragging)return paintWave();paintRight(t,d);$('t0').textContent=fmt(Math.floor(t));$('seek').value=d?t/d*1000:0;fill($('seek'));paintWave();mini?.time();paintMsheetTime(t,d)}
$('seek').oninput=()=>{dragging=true;const d=A[live].duration||0,at=$('seek').value/1000*d;$('t0').textContent=fmt(at);paintRight(at,d);fill($('seek'));paintWave()};$('seek').onchange=()=>{dragging=false;const a=A[live];if(cur&&a.duration)a.currentTime=$('seek').value/1000*a.duration};
for(const t of['pointerup','pointercancel','blur'])$('seek').addEventListener(t,()=>setTimeout(()=>dragging=false));
put($('prev'),'prev','Previous (P)').onclick=()=>HD.step(-1);put($('next'),'next','Next (N)').onclick=()=>HD.step(1);$('pp').onclick=()=>HD.toggle();
$('shuf').onclick=()=>{HD.setShuffle({'':'songs',songs:'albums',albums:''}[shuffle]);HD.say($('shuf').tip);paintMsheet()};$('rep').onclick=()=>{HD.setRepeat({'':'all',all:'one',one:''}[repeat]);HD.say($('rep').tip);paintMsheet()};
$('vol').value=volume_;fill($('vol'));$('vol').oninput=()=>{volume_=+$('vol').value;fill($('vol'));muted=false;paintMute();volume()};$('vol').onchange=()=>setSetting('volume',volume_);
$('level').value=level;$('level').onchange=()=>{level=$('level').value;setSetting('level',level);volume()};
const fadeText=()=>$('fadetext').textContent=fadeFor?many(fadeFor,'second'):'off';$('fade').value=fadeFor;fill($('fade'));fadeText();$('fade').oninput=()=>{fadeFor=+$('fade').value;fadeText();setSetting('fade',fadeFor)};
const paintMute=()=>put($('volb'),muted?'mute':'vol',muted?'Unmute':'Mute');paintMute();$('volb').onclick=()=>{muted=!muted;paintMute();volume()};

const media=navigator.mediaSession;if(media){HD.on('song',s=>{const about={title:s.t,artist:s.a.join(', '),album:s.al?.t||''};const setMeta=src=>{const art=src?[{src}]:[];try{media.metadata=new MediaMetadata({...about,artwork:art})}catch(e){media.metadata=new MediaMetadata(about)}};
    const raw=s.al?.c&&!s.al.noCover?coverAddress(s.al):'';
    if(typeof raw==='string'){if(raw&&HD.source.directStream)setMeta('');afterStart(()=>{if(cur===s)setMeta(raw?new URL(raw,location.href).href:'')})}
    else if(raw?.then){setMeta('');raw.then(u=>{if(cur===s&&u)setMeta(u)},()=>{})}else setMeta('')});
  HD.on('state',()=>media.playbackState=sounding()?'playing':'paused');for(const[k,f]of[['play',()=>sounding()||HD.toggle()],['pause',()=>sounding()&&HD.toggle()],['nexttrack',()=>HD.step(1)],['previoustrack',()=>HD.step(-1)],['seekto',d=>A[live].currentTime=d.seekTime]])try{media.setActionHandler(k,f)}catch(e){}}

for(const[i,k]of[['be','eq'],['bf','spectrum'],['bl','lyrics'],['bd','details'],['bq','queue']]){const f=()=>$(i).setAttribute('aria-pressed',HD.ui.shown(k));$(i).onclick=()=>HD.ui.toggle(k);HD.on('layout',f)}
/* a dot on the button while the equaliser changes the sound */
const paintEq=()=>{const on=eq.on&&snd.on;$('be').classList.toggle('dot',on);$('be').tip='Equaliser (E)'+(on?': on, '+eqName():'')};for(const k of['eq','tools'])HD.on(k,paintEq);paintEq();

/* ---- keys ---- */
/* after a mouse click the keys belong to the player again, not to the button or slider that was clicked */
addEventListener('click',e=>{const b=e.target.closest?.('button');if(e.detail&&b&&b===document.activeElement&&!b.closest('dialog'))b.blur()});
for(const i of['seek','vol','fade']){const b=$(i);b.addEventListener('click',e=>e.detail&&b.blur());b.addEventListener('pointerup',()=>setTimeout(()=>b.blur()))} /* the timer is for a drag let go beside the slider */
const jump=s=>{const a=A[live];if(cur&&a.duration)a.currentTime=Math.max(0,Math.min(a.duration-.05,a.currentTime+s))},louder=n=>{const v=$('vol');v.value=+v.value+n;v.oninput();v.onchange()};
/* the mouse wheel over a bar: up is forward or louder. A notch is a step, and a touchpad's small movements add up to one */
const counter=()=>{let sum=0;return e=>{const d=-e.deltaY*(e.deltaMode?33:1);if(d*sum<0)sum=0;if(Math.abs(d)>=50){sum=0;return Math.sign(d)*Math.max(1,Math.round(Math.abs(d)/100))}sum+=d;const n=Math.trunc(sum/100);sum-=n*100;return n}};
const notches=(on,step)=>{const count=counter();on.addEventListener('wheel',e=>{if(e.ctrlKey||!e.deltaY)return;e.preventDefault();const n=count(e);if(n)step(n)},{passive:false})};
for(const i of['seek','t0','t1'])notches($(i),n=>dragging||jump(n*5));for(const i of['vol','volb'])notches($(i),n=>louder(n*5));
/* every other slider: 20 notches from end to end, or what the slider asks for. Scrolling that began beside it goes on past it */
{let count=counter(),last,beside=-1e9;document.addEventListener('wheel',e=>{if(e.defaultPrevented||e.ctrlKey||!e.deltaY)return;const r=e.target.closest?.('#bands label')?.querySelector('input')||e.target.closest?.('input[type=range]');
  if(!r||r.disabled||e.timeStamp-beside<250){beside=e.timeStamp;return}e.preventDefault();const step=+r.step||1,one=Math.max(step,Math.round((+r.dataset.notch||(r.max-r.min)/20)/step)*step);if(last!==r){last=r;count=counter()}
  const n=count(e);if(!n)return;const was=r.value;r.value=+r.value+n*one;if(r.value!==was)for(const t of['input','change'])r.dispatchEvent(new Event(t,{bubbles:true}))},{passive:false})}
/* what a key can do: its name, its key at first, and the work */
const ACTIONS={play:['Play or pause',' ',()=>HD.toggle()],next:['Next','n',()=>HD.step(1)],prev:['Previous','p',()=>HD.step(-1)],back:['Back 10 seconds','arrowleft',()=>jump(-10)],forward:['Forward 10 seconds','arrowright',()=>jump(10)],louder:['Louder','arrowup',()=>louder(5)],quieter:['Quieter','arrowdown',()=>louder(-5)],
  favourite:['Favourite','f',()=>cur&&!cur.gone&&HD.favourite(cur)],search:['Search','/',()=>{$('q').focus();$('q').select()}],lyrics:['Lyrics','l',()=>HD.ui.toggle('lyrics')],sing:['Sing along','k',()=>HD.sing()],details:['Details','i',()=>HD.ui.toggle('details')],queue:['Queue','q',()=>HD.ui.toggle('queue')],mini:['Mini player','m',()=>HD.mini()],mark:['Bookmark this moment','t',()=>HD.markNow()],practise:['Practise a part','r',()=>HD.practise()],full:['Full screen','b',()=>HD.full()],middle:['Only the middle column','o',()=>HD.ui.middle()],picture:['Full-screen picture','v',()=>HD.picture()],freeze:['Freeze the live view','z',()=>view.shown&&view.freeze()],hold:['Hold the average in the live view','a',()=>view.shown&&view.hold()],eq:['Equaliser','e',()=>HD.ui.toggle('eq')],spectrum:['Spectrum','s',()=>HD.ui.toggle('spectrum')],help:['Help','?',()=>info('help')],spot:['Show the song that plays','j',()=>HD.spot()],stage:['What plays, in large','g',()=>HD.stage()]};
Object.defineProperty(HD,'KEYS',{get:()=>({...Object.fromEntries(Object.entries(ACTIONS).map(([a,x])=>[a,x[1]])),...setting('keys',{})})});
const KEYNAMES={' ':'Space','':'–',arrowleft:'←',arrowright:'→',arrowup:'↑',arrowdown:'↓'},keyName=k=>KEYNAMES[k]??(k.length===1?k.toUpperCase():k[0].toUpperCase()+k.slice(1));
function onKey(e){if(stripKey(e))return;const t=e.target,k=e.key.toLowerCase(),now=HD.KEYS,f=ACTIONS[Object.keys(ACTIONS).find(a=>now[a]===k)]?.[2];if(!f||e.defaultPrevented||e.ctrlKey||e.metaKey||e.altKey||document.querySelector('dialog[open]')||$('menu')||/^(SELECT|TEXTAREA)$/.test(t.tagName)||(t.tagName==='INPUT'&&!(t.type==='range'&&(k===' '||t.id==='seek'||!k.startsWith('arrow')))&&!(t.type==='checkbox'&&k!==' '))||(e.repeat&&!k.startsWith('arrow'))||(k===' '&&/^(BUTTON|SUMMARY)$/.test(t.tagName)))return;e.preventDefault();f()}
addEventListener('keydown',onKey);
HD.on('played',s=>HD.store.change('plays',p=>({...p,[s.i]:[(p[s.i]?.[0]||0)+1,Math.floor(Date.now()/1000)]}),{}));

/* ---- windows ---- */
for(const d of document.querySelectorAll('.sheet')){put(d.querySelector('.shut'),'x','Close').onclick=()=>d.close();if(d.id!=='rule')d.onclick=e=>{if(e.target===d)d.close()}}
put($('person').querySelector('.prior'),'left','Back');put($('bh'),'help','Help (?)').onclick=()=>info('help');$('app').onclick=()=>info('about');

/* ---- settings ---- */
/* a window beside which Oli stays in sight, so that every change is seen at once */
const SECTIONS={look:'Look',panels:'Panels',bar:'Player bar',menus:'Menus',library:'Library',sound:'Sound',data:'Your data',app:'App'};let section='look';
const setNav=$('set').querySelector('nav');for(const k in SECTIONS){const b=el('button',SECTIONS[k],setNav);b.dataset.s=k;b.onclick=()=>HD.settings(k)}
/* it is no window, so it would be behind one */
HD.settings=(k=section)=>{setFound(false);$('msheet').close();section=SECTIONS[k]?k:'look';paintMood();dressTitle();paintStays();for(const b of setNav.querySelectorAll('button'))b.setAttribute('aria-pressed',b.dataset.s===section);for(const x of $('set').querySelectorAll('section'))x.hidden=x.dataset.s!==section;$('sett').textContent=SECTIONS[section];const was=$('set').hidden;$('set').hidden=false;$('set').querySelector('.pg').scrollTop=0;paintPics();if(was)setNav.querySelector('[aria-pressed=true]').focus({preventScroll:true})};
/* ---- finding one ---- what has the words stays, of every part, with the name of the part over it. What is folded opens for that */
const SETWORDS={simple:'easy less minimal fewer',skins:'theme style',theme:'night mode dark light',black:'oled',accents:'color tint',lights:'glow background',density:'compact spacing size',fsz:'font bigger smaller letters',rowh:'spacing',corners:'round square',letters_:'font typeface',contrast:'accessibility',barticks:'buttons icons',menuticks:'right-click',srcpick:'server folder library',quality:'bitrate opus aac data',start:'home first page',hid:'underscore duplicates hidden',reset:'columns tabs default',tools:'permission folder access',sink:'output device headphones bluetooth',level:'loudness replaygain normalise normalize volume',fade:'gapless overlap',join:'gapless',remoteon:'remote control phone',quiet:'private incognito guest history',lrcb:'lyrics online',brainzb:'scrobble last.fm',wiki:'online photos',export:'backup save restore',auto:'backup',offfmt:'download',keysb:'keyboard shortcuts',install:'app window',verlook:'update upgrade',whob:'profile account user pin'};
const setBits=s=>[...s.children].flatMap(e=>e.matches('details')?[...e.children].filter(x=>!x.matches('summary')):[e]);let setWas=null;
function setFound(text){const box=$('set'),q=$('setfind'),all=[...box.querySelectorAll('section')],want=text?wordsIn(text):[];for(const e of box.querySelectorAll('.unfound'))e.classList.remove('unfound');for(const e of box.querySelectorAll('.inpart_,.nofind'))e.remove();if(text===false)q.value='';
  if(!want.length){if(setWas){for(const[d,open]of setWas)d.open=open;setWas=null}return false}setWas??=[...box.querySelectorAll('details')].map(d=>[d,d.open]);let n=0;
  for(const s of all){const bits=setBits(s),hits=bits.filter(e=>!e.hidden&&e.matches('.ln,label.c,.styles,.order')&&(x=>want.every(w=>x.includes(' '+w)))(index([e.textContent,...Object.keys(SETWORDS).filter(i=>e.id===i||e.querySelector('#'+i)).map(i=>SETWORDS[i])])));n+=hits.length;s.hidden=!hits.length;for(const e of bits)e.classList.toggle('unfound',!hits.includes(e));
    for(const d of s.querySelectorAll('details')){const has=hits.some(e=>d.contains(e));d.classList.toggle('unfound',!has);d.open=has}if(hits.length)s.prepend(el('h3',SECTIONS[s.dataset.s],null,'inpart_'))}
  $('sett').textContent='Settings with “'+text.trim()+'”';for(const b of setNav.querySelectorAll('button'))b.setAttribute('aria-pressed',false);box.querySelector('.pg').scrollTop=0;if(!n)el('p','No setting has that. Ctrl+K finds what else Oli can do.',box.querySelector('.pg'),'m nofind').setAttribute('role','status');return true}
$('setfind').oninput=e=>{if(!setFound(e.target.value)){const q=e.target;HD.settings();q.focus()}};$('setfind').onkeydown=e=>{if(e.key==='Escape'&&e.target.value){e.preventDefault();e.stopPropagation();HD.settings();e.target.focus()}};
put($('bs'),'gear','Settings').onclick=()=>$('set').hidden?HD.settings():$('set').hidden=true;put($('set').querySelector('.shut'),'x','Close (Esc)').onclick=()=>$('set').hidden=true;
{let watch;new MutationObserver(()=>{watch?.destroy();watch=$('set').hidden?null:backShuts(()=>$('set').hidden=true)}).observe($('set'),{attributes:true,attributeFilter:['hidden']})}
addEventListener('pointerdown',e=>{if(!$('set').hidden&&!e.target.closest('#set,#bs,#dlg,#msg,#menu,#submenu,#came'))$('set').hidden=true},true);
tickList('menuticks',Object.entries(MENUPARTS),k=>!menuOff().includes(k),(k,yes)=>{const off=menuOff().filter(x=>x!==k);if(!yes)off.push(k);setSetting('menuoff',off.length?off:undefined)});
matchMedia('(prefers-color-scheme:dark)').addEventListener('change',()=>look());
const theme=()=>document.documentElement.dataset.theme=$('theme').value=setting('theme','');$('theme').onchange=()=>{setSetting('theme',$('theme').value);theme();look()};theme();
const ACCENTS=[['From the cover'],['Peacock','#0a6170','#56c4d2',205],['Marigold','#735200','#efb93f',84],['Leaf','#27662f','#82cc7e',146],['Indigo','#3e4fae','#a0b0ff',276],['Lotus','#9f2a63','#f492c0',352],['Vermilion','#a03418','#ff9474',35]]; // for light and dark, and the hue for the skins
const OWN=ACCENTS.push(['Your own'])-1,CORNERS={square:1,round:8,rounder:15},DENSITY={compact:[24,12],normal:[28,13],roomy:[38,14]};
/* "oli" is sound and light: the page takes its colour from the cover of the song that plays */
let lastShape='';
function look(){const k=skinNow(),oli=k==='oli',had=setting('acc',0),n=had==='cover'?0:had||(byCover(k)?0:SKINS_OWN),own=n===OWN,a=n&&!own&&ACCENTS[n]||ACCENTS[1],root=document.documentElement,r=root.style,h=own?setting('hue',200):!n?cur?.al?.h:!oli&&ACCENTS[n]?.[3],light=lightKind(),corner=CORNERS[setting('corner')];
  document.body.classList.toggle('lit',oli&&!!h&&light!=='off');document.body.classList.toggle('whole',light==='whole'&&!!cur?.al);root.classList.toggle('black',oli&&!!setting('black',false));
  /* each skin has its own light and dark, so there a colour is only a hue */
  wear(root,k,{acc:oli?(h||own?'light-dark(oklch(.44 .1 '+(h||0)+'),oklch(.8 .1 '+(h||0)+'))':'light-dark('+a[1]+','+a[2]+')'):h||own?'light-dark(oklch('+(SKINS[k].low||.42)+' .1 '+(h||0)+'),oklch(.82 .1 '+(h||0)+'))':'',pattern:setting('skinpattern','soft'),letters:setting('skinletters','all'),more:setting('contrast')==='more'});
  r.setProperty('--h',h||0);r.setProperty('--fs',setting('fs',13)+'px');if(corner||oli)r.setProperty('--rad',(corner||8)+'px');paintSkins();
  for(const[i,v]of[['rowh',rowH()],['fsz',setting('fs',13)],['hue',setting('hue',200)]]){$(i).value=v;fill($(i))}$('hueline').hidden=!own;[...$('accents').children].forEach((b,i)=>b.setAttribute('aria-pressed',i===n));for(const i of['black','lights','density','corners','patterns','letters_','contrast'])$(i).paint?.();paintLight();dressBar();paintWave();mini?.look();dressPanes();
  paintTitle();
  const sh=skinShape();if(sh!==lastShape){const was=lastShape;lastShape=sh;if(was)HD.refresh('details')}}
/* the cover behind everything. It is blurred while it is small and then enlarged, which costs the graphics chip next to nothing */
let lightOf=null;const lightSize=()=>$('light').style.setProperty('--k',Math.max(innerWidth,innerHeight)/120);addEventListener('resize',lightSize);lightSize();
const lightKind=()=>skinNow()==='oli'?setting('light','soft'):skinShape()==='glass'?'whole':'off';
function paintLight(){const al=lightKind()==='whole'?cur?.al||null:null,box=$('light');if(al===lightOf)return;lightOf=al;const old=[...box.children];if(al)HD.cover(al,160,box);setTimeout(()=>old.forEach(e=>e.remove()),al?600:0)}
ACCENTS.forEach(([name,light,dark],i)=>{const b=el('button',null,$('accents'));if(light)b.style.backgroundColor='light-dark('+light+','+dark+')';else b.className=i?'own':'any';b.tip=name;b.setAttribute('aria-label',name);b.onclick=()=>{setSetting('acc',i||(byCover(skinNow())?undefined:'cover'));look()}});
/* the last in the list and the first on the page: the colour the skin itself has */
const SKINS_OWN=ACCENTS.length;{const b=el('button',null,$('accents'),'its');b.tip='The skin’s own';b.setAttribute('aria-label',b.tip);b.onclick=()=>{setSetting('acc',undefined);look()}}
const pickLook=(id,key,start,all)=>options(id,all,()=>setting(key,start),v=>{setSetting(key,v===start?undefined:v);look()});
pickLook('black','black',false,[[false,'Dark'],[true,'Black']]);pickLook('lights','light','soft',[['off','Off'],['soft','Soft'],['whole','Whole page']]);options('corners',[['','The skin’s own'],['square','Square'],['round','Round'],['rounder','Very round']],()=>{const c=setting('corner');return Object.hasOwn(CORNERS,c)?c:skinNow()==='oli'?'round':''},v=>{setSetting('corner',!v||v==='round'&&skinNow()==='oli'?undefined:v);look()});
pickLook('patterns','skinpattern','soft',[['none','None'],['soft','Soft'],['strong','Strong']]);pickLook('letters_','skinletters','all',[['all','The skin’s own'],['titles','Titles only'],['none','As in Oli']]);pickLook('contrast','contrast','normal',[['normal','Normal'],['more','More']]);
options('density',[['compact','Compact'],['normal','Normal'],['roomy','Roomy']],()=>Object.keys(DENSITY).find(k=>DENSITY[k][0]===rowH()&&DENSITY[k][1]===setting('fs',13)),v=>{const[row,fs]=DENSITY[v];HD.store.change('settings',s=>({...s,row,fs}),{});look();HD.refresh();paintPaneSet()});look();
for(const[i,k]of[['rowh','row'],['fsz','fs']])$(i).oninput=()=>{setSetting(k,+$(i).value);look();HD.refresh();paintPaneSet()};$('hue').oninput=()=>{setSetting('hue',+$('hue').value);look()};
$('hid').checked=setting('hidden',false);$('hid').onchange=()=>{setSetting('hidden',$('hid').checked);sel.clear();choose();HD.refresh()};
$('letters').checked=setting('letterStrip',true);$('letters').onchange=()=>{setSetting('letterStrip',$('letters').checked?undefined:false);HD.refresh()};
/* all that shows the look, once another one is there: from a copy, or of another profile */
HD.relook=()=>{pane_=paneRead();bar_=barRead();tintOn=setting('tinted',true);view?.set(goodLooks(setting('live')));dressSimple();$('simple').checked=simple();$('letters').checked=setting('letterStrip',true);$('start').value=setting('start','home');for(const i of $('menuticks').querySelectorAll('input'))i.checked=!menuOff().includes(i.dataset.k);
  theme();look();dressBar(true);HD.ui.reload();lyricsOf=null;HD.refresh();paintPaneSet();paintBarSet();HD.paintStage?.();tell('look')};
$('quiet').onchange=()=>HD.setQuiet($('quiet').checked);
$('start').value=setting('start','home');$('start').onchange=()=>setSetting('start',$('start').value);
$('reset').onclick=()=>HD.ui.reset();

/* ---- online source settings, mobile nav & sheet ---- */
const paintSource=()=>{if(IS_FILE)return;$('srcset').hidden=false;$('offsec').hidden=false;
  $('srcinfo').textContent=HD.source.label+(HD.source.transcodes?' · transcoding ready':'');
  $('srcscan').hidden=!HD.source.canScan;$('qualrow').hidden=!HD.source.transcodes;
  $('quality').value=setting('quality','orig');$('offfmt').value=setting('offlineFmt','opus-160');HD.offline?.paint()};
$('quality').onchange=()=>{setSetting('quality',$('quality').value);HD.say('Streaming quality set to '+$('quality').selectedOptions[0].textContent+'.');if(cur&&!cur.gone&&HD.source.kind==='http'){const t=A[live].currentTime||0,go=sounding();load(pos,go,t)}};
$('offfmt').onchange=()=>setSetting('offlineFmt',$('offfmt').value);
$('srcpick').onclick=()=>{$('set').hidden=true;showConnect(true)};
$('srcscan').onclick=async()=>{try{$('srcscan').disabled=true;const r=await HD.source.rescan();HD.say(r.started?'The server looks for new songs. Oli tells you when there are some.':'A rescan is already running.');HD.watchLibrary(true)}catch(e){if(e.status===403)HD.askOwner();else HD.say('Could not start rescan: '+e.message)}finally{$('srcscan').disabled=false}};
$('dirfile').onchange=()=>{const fs=$('dirfile').files;$('dirfile').value='';if(fs?.length)tryOpen('Opening the folder…',()=>HD.connectFiles(fs))};
HD.onSourceChange=paintSource;

/* mobile bottom nav */
const mnav=$('mnav'),MNAV=[['home','Home','home'],['songs','Library','note'],['albums','Albums','albums'],['queue','Queue','queue'],['lists','Playlists','playlists']];
for(const[k,t,icon]of MNAV){const b=el('button',null,mnav);b.dataset.k=k;b.append(ic(icon),el('span',t));b.onclick=()=>{if(!LIB)return;if(k==='home'){const i=UI.layouts.findIndex(l=>keysAll(l).includes('home'));if(i>=0)HD.ui.use(i);else HD.ui.show('home')}else need(k);paintMnav()}}
const paintMnav=()=>{for(const b of mnav.children)b.setAttribute('aria-pressed',HD.ui.shown(b.dataset.k))};
HD.on('layout',paintMnav);

/* mobile expandable Now Playing sheet */
const msheet=$('msheet'),mpage=msheet.querySelector('.mpage');
/* the menu of the song, with what the bar offers on a big screen */
const mmore=put(el('button',null,null,'ic songmore'),'dots','More for this song');msheet.querySelector('.shut').before(mmore);mmore.onclick=()=>{if(mmore.shut){mmore.shut=false;return}const r=mmore.getBoundingClientRect();songMenu(r.left,r.bottom+3,[cur],mmore,()=>{A[live].currentTime=0;if(!sounding())HD.toggle()},[{t:'Show it in the list',i:'spot',f:HD.spot}],'Start over')};
/* ---- a tool inside it ---- lyrics, the equaliser, the spectrum or the queue in the place of the big cover, so that the song can be paused beside them. The back of the phone closes it first */
let mBack=null;
function mTool(k){mBack?.destroy();mBack=k&&backShuts(()=>{mBack=null;mTool(null)});lend(k);mpage.querySelector(k?'[aria-expanded=true]':'.macts button')?.focus({preventScroll:true})}
HD.on('layout',()=>{if(mpage.tool!==lent)paintMsheet()});msheet.addEventListener('close',()=>mTool(null));
function paintMsheet(){if(!msheet.open)return;if(!cur&&lent)return mTool(null);
  /* the tool stays where it is when the rest is drawn anew, or it would lose its place and the finger on it */
  const tool=lent&&P[lent].root;mpage.tool=lent;mpage.classList.toggle('with_',!!tool);for(const e of[...mpage.children])if(e!==tool)e.remove();
  mSeek=mWave=mT0=mT1=mSleep=mDown=mNext=mEq=null;mmore.hidden=!cur?.al;mDrag=false;if(!cur){el('p','Nothing is playing.',mpage,'m');return}
  if(tool){const row=el('div',null,null,'msmall'),b=el('button',null,row,'mcov');b.setAttribute('aria-label','Show the big cover');b.onclick=()=>mTool(null);HD.cover(cur.al,60,b);const d=el('div',null,row);el('b',cur.t,d,'cut');if(cur.a.length)el('div',list(cur.a),d,'m s cut');heart(cur,row);
    mpage.prepend(row);if(tool.parentNode!==mpage)mpage.append(tool)}
  const top=el('div',null,mpage,'mtop'),pic=HD.cover(cur.al,0,top);
  /* the small cover until the big one is there */if(cur.al?.v&&cur.al.c&&!cur.al.noCover){const g=el('img',null,pic),gone=()=>g.remove();g.alt='';g.onerror=gone;setCoverImg(g,cur.al,gone)}
  const meta=el('div',null,mpage,'mmeta');el('h3',cur.t,meta);if(cur.a.length)people(cur.a,'a',meta);
  if(cur.al){const d=el('div',null,meta);el('button',cur.al.t,d,'nm').onclick=()=>HD.only('al',cur.al.p);if(cur.al.y)el('span',' · '+cur.al.y.slice(0,4),d,'m')}
  if(cur.al&&cur.c?.length){const d=el('div',null,meta);el('span','Music: ',d,'m');people(cur.c,'c',d,'in_')}
  const rateRow=el('div',null,mpage,'row mrate');stars(cur,rateRow);heart(cur,rateRow);if(quiet)quietMark(rateRow,'Not counted');
  mNext=el('button',null,mpage,'mnext');mNext.onclick=()=>mTool(lent==='queue'?null:'queue');mNext.setAttribute('aria-expanded',lent==='queue');paintMnext();
  /* signs, so that all have room beside each other. What a word would tell, such as that the equaliser is on, is told by a dot, a figure or a colour */
  const acts=el('div',null,mpage,'macts'),act=(n,label,f)=>{const b=put(el('button',null,acts,'ic'),n,label);b.onclick=f;return b},al=cur.al,opens=(k,label)=>{const b=act(k,label,()=>mTool(lent===k?null:k));b.setAttribute('aria-expanded',lent===k);return b};
  opens('lyrics','Lyrics');mEq=opens('eq','Equaliser');paintMeq();opens('spectrum','Spectrum');act('details','Details',()=>{msheet.close();HD.about(cur);need('details')});
  mSleep=act('timer','',()=>menuUnder(mSleep,sleepItems().map(i=>i&&{...i,f:()=>{i.f();paintMsleep()}})));paintMsleep();
  if(al&&(!IS_FILE&&HD.source.kind!=='offline'&&al.s.every(s=>s.gone||HD.offline?.has(s.i))||HD.offline.can())){mDown=act('download','',()=>{const job=jobOf(al);if(job)menuUnder(mDown,[{t:'Cancel the download',i:'x',f:()=>{job.cancel=true;paintMdown()}}]);else HD.offline.download(al.s,al.t).then(paintMdown)});paintMdown()}
  /* the thumb is at the bottom, so play is there, and the progress above it */
  const prog=el('div',null,mpage,'mprog');
  const wave=el('div',null,prog,'prog');mWave=el('canvas',null,wave);mWave.setAttribute('aria-hidden','true');mSeek=el('input',null,wave);mSeek.type='range';mSeek.min=0;mSeek.max=1000;mSeek.value=0;mSeek.setAttribute('aria-label','Position');
  mSeek.oninput=()=>{mDrag=true;const d=A[live].duration||cur?.d||0,at=mSeek.value/1000*d;fill(mSeek);paintMwave();if(mT0)mT0.textContent=fmt(Math.floor(at));if(mT1)mT1.textContent=bar_.right==='left'?'−'+fmt(Math.max(0,Math.floor(d)-Math.floor(at))):fmt(d)};
  mSeek.onchange=()=>{mDrag=false;const a=A[live];if(cur&&a.duration)a.currentTime=mSeek.value/1000*a.duration};
  for(const ev of['pointerup','pointercancel','blur'])mSeek.addEventListener(ev,()=>setTimeout(()=>mDrag=false));
  const times=el('div',null,prog,'mtimes m s num');mT0=el('span','0:00',times);
  /* the same facts as on the player bar, in the room between the times */
  const facts=cur.al?fileFacts(cur):[];if(facts.length){const f=el('div',null,times,'mfile');for(const t of facts)el('span',t,f)}mT1=el('span','0:00',times);
  const a=A[live];paintMsheetTime(a.readyState?a.currentTime:a.at||0,a.duration||cur?.d||0);
  const ctl=el('div',null,mpage,'row mctl');
  const sh=put(el('button',null,ctl,'ic'),'shuf',$('shuf').tip||'Shuffle');sh.setAttribute('aria-pressed',!!shuffle);if(shuffle==='albums')el('sup','A',sh);sh.onclick=()=>$('shuf').click();
  put(el('button',null,ctl,'ic'),'prev','Previous').onclick=()=>HD.step(-1);
  const pp=put(el('button',null,ctl,'mpp'),sounding()?'pause':'play',sounding()?'Pause':'Play');pp.onclick=()=>HD.toggle();
  put(el('button',null,ctl,'ic'),'next','Next').onclick=()=>HD.step(1);
  const rp=put(el('button',null,ctl,'ic'),'rep',$('rep').tip||'Repeat');rp.setAttribute('aria-pressed',!!repeat);if(repeat==='one')el('sup','1',rp);rp.onclick=()=>$('rep').click();}
/* a finger that rests on a sign gets its name, since nothing can hover there. That touch does nothing else */
{let soon,named=false,x=0,y=0;const quit=()=>clearTimeout(soon),on=(t,f)=>msheet.addEventListener(t,f,true);
  on('pointerdown',e=>{quit();named=false;const b=e.pointerType==='touch'&&e.target.closest('.ic:not(.grip)');if(!b?.tip)return;x=e.clientX;y=e.clientY;soon=setTimeout(()=>{named=true;tipShow({at:b,name:b})},450)});
  on('pointermove',e=>{if(Math.hypot(e.clientX-x,e.clientY-y)>10)quit()});for(const t of['pointerup','pointercancel'])on(t,()=>{quit();if(named)setTimeout(()=>{named=false;tipLeave()},1200)});
  on('contextmenu',e=>{if(named)e.preventDefault()});on('click',e=>{if(named){named=false;e.preventDefault();e.stopPropagation()}})}
const openMsheet=()=>{msheet.showModal();paintMsheet();paintMwave(true);keepOn()};
$('now').addEventListener('click',e=>{if(narrow.matches&&cur&&!e.target.closest('button,.opens'))openMsheet()});
$('now').addEventListener('keydown',e=>{if(e.key!=='Enter'||e.target!==$('now')||!cur)return;e.preventDefault();e.stopPropagation();openMsheet()});
for(const ev of['song','state'])HD.on(ev,paintMsheet);

/* ---- a finger on the song that plays ---- to the side for the next one or the one before, and down to close the window or up to open it (pulls). parts() are what goes along with the finger.
   Far enough or fast enough counts, and anything less goes back to its place */
function swiped(on,parts,pulls){let busy=false;on.addEventListener('pointerdown',e=>{if(e.pointerType!=='touch'||!e.isPrimary||!finger.matches||!cur||busy||e.target.closest('input,.ic,.mpage>.pane'))return;
  const x=e.clientX,y=e.clientY,from=e.timeStamp,W=innerWidth,H=innerHeight;let way='',by=0;const what=()=>way==='down'?[msheet]:parts(),at=d=>way==='side'?d+'px 0':'0 '+(way==='up'?Math.max(-14,d/4):d)+'px';
  const place=d=>{for(const p of what()){p.style.translate=d?at(d):'';p.style.opacity=d&&way==='side'?1-Math.min(.7,Math.abs(d)/W):''}},glide=(frames,ms)=>Promise.all(what().map(p=>p.animate(frames,{duration:lessMotion.matches?0:ms,easing:'ease-out'}).finished.catch(()=>{})));
  const move=v=>{const a=v.clientX-x,b=v.clientY-y;if(!way){if(Math.hypot(a,b)<12)return;way=Math.abs(a)>Math.abs(b)?'side':(b>0?'down':'up')===pulls&&(b>0||narrow.matches)?pulls:'none'}if(way!=='none')place(by=way==='side'?a:way==='up'?Math.min(0,b):Math.max(0,b))};
  const end=async v=>{for(const[t,f]of all)removeEventListener(t,f,true);if(!way||way==='none')return;const far=Math.abs(by),fast=far/Math.max(1,v.timeStamp-from),yes=v.type==='pointerup'&&(way==='side'?far>W*.3||far>50&&fast>.5:way==='up'?far>60:far>H*.25||far>90&&fast>.6),off=way==='down'?H:Math.sign(by)*W*.6;busy=true;
    try{if(!yes){const was=by;place(0);return await glide([{translate:at(was)},{translate:at(0)}],160)}
      if(way==='up'){place(0);openMsheet();msheet.animate([{translate:'0 60%',opacity:0},{translate:'0 0',opacity:1}],{duration:lessMotion.matches?0:200,easing:'ease-out'});return}
      await glide([{translate:at(off),opacity:way==='down'?1:0}],140);place(0);if(way==='down')return msheet.close();
      HD.step(by<0?1:-1,false,true);await glide([{translate:at(-off/2),opacity:0},{translate:at(0),opacity:1}],160)}finally{busy=false}};
  const still=v=>{if(way&&way!=='none'&&v.cancelable)v.preventDefault()},all=[['pointermove',move],['pointerup',end],['pointercancel',end],['touchmove',still]];for(const[t,f]of all)addEventListener(t,f,{capture:true,passive:false})})}
swiped(msheet,()=>[...mpage.querySelectorAll('.mtop,.mmeta,.msmall')],'down');swiped($('now'),()=>[...$('now').children],'up');

/* ---- connect library screen (for hosted static web mode) ---- */
/* what happens is said on this screen, or in a message when it is not there. Only the last thing that was tried has a say */
let openTurn=0;
const connectSay=(t,bad=false)=>{const s=$('cstatus');if(s){s.textContent=t;s.classList.toggle('bad_',bad)}return!!s};
const tryOpen=async(word,f,name='')=>{const n=++openTurn;stopCall();connectSay(word);
  try{await f();return true}catch(e){if(n!==openTurn)return false;const why=e.name==='AbortError'?'':e.name==='NotFoundError'?(name?'“'+name+'”':'The folder')+' is not where it was. Is the drive connected?':e.message;if(!connectSay(why,!!why)&&why)HD.say(why);return false}};
const openFolder=(h,quiet)=>tryOpen('Opening “'+h.name+'”…',()=>HD.connectFolder(h,quiet),h.name);
const timeLeft=ms=>ms===null?'':ms<8000?'A few seconds left':ms<55000?'About '+Math.ceil(ms/5000)*5+' s left':'About '+Math.max(1,Math.round(ms/60000))+' min left';
const SCAN_STEPS={list:['Looking for songs in','song','found'],songs:['Reading the songs in','song'],covers:['Reading the covers in','cover']};
/* while a scan goes on it has the place of the buttons, so that nobody starts a second one */
function scanCard(main){const card=el('div',null,main,'cscan'),top=el('div',null,card,'chd'),what=el('b','',top),stop=el('button','Stop',top,'btn'),bar=el('div',null,card,'cbar'),fill_=el('i',null,bar),foot=el('div',null,card,'cfoot m s num'),count=el('span','',foot),left=el('span','',foot);
  card.hidden=true;what.setAttribute('role','status');bar.setAttribute('role','progressbar');bar.setAttribute('aria-label','Scan');
  stop.onclick=()=>{openTurn++;HD.stopScan();connectSay('Stopped. The songs that were read are kept, and the next scan goes on from there.')};
  return j=>{const was=!card.hidden,had=main.contains(document.activeElement);card.hidden=!j;main.classList.toggle('busy_',!!j);
    if(!j){if(was&&had)main.querySelector('.btn').focus();return}
    if(!was){connectSay('');if(had)stop.focus()}
    const[t,one,end]=SCAN_STEPS[j.step],title=t+' “'+j.name+'”',n=many(j.total||j.done,one);if(what.textContent!==title)what.textContent=title;
    bar.classList.toggle('open_',!j.total);fill_.style.width=j.total?100*j.done/j.total+'%':'';count.textContent=j.total?j.done.toLocaleString('en')+' of '+n:n+' '+end;left.textContent=timeLeft(j.left);
    if(j.total){bar.setAttribute('aria-valuemax',j.total);bar.setAttribute('aria-valuenow',j.done);bar.setAttribute('aria-valuetext',count.textContent)}else for(const k of['max','now','text'])bar.removeAttribute('aria-value'+k)}}
/* a folder that is dropped while only opened files play gets the screen too, once it has songs */
let paintScan=null;HD.onScan=j=>{if(j&&j.step!=='list'&&!$('cstatus')&&HD.source.passing)showConnect(true);paintScan?.(j)};
const dayAgo=at=>{const day=t=>new Date(t).setHours(0,0,0,0),n=Math.round((day(Date.now())-day(at))/864e5);return n<1?'today':n<2?'yesterday':n<30?n+' days ago':new Date(at).toLocaleDateString('en',{day:'numeric',month:'short',year:'numeric'})};
/* the browser asks again about a folder of last time, and it only does so after a click */
const openGranted=async h=>{if(await h.requestPermission({mode:'read'})!=='granted')throw Error('The browser may not read “'+h.name+'” now. Press the button again to allow it.');await HD.connectFolder(h)};
const openAgain=h=>tryOpen('Opening “'+h.name+'”…',()=>openGranted(h),h.name);
/* the other folders and servers that were opened. The folder of last time has the large button, so it is not here */
async function recentList(box,last){await recentSaved;const lastId=HD.store.get('lastdir',''),all=recentAll().filter(r=>!last||r.kind==='http'||r.id!==lastId||r.name!==last.name);
  box.replaceChildren();box.hidden=!all.length;if(!all.length)return;el('h2','Recent',box);const list=el('ul',null,box);
  for(const r of all){const row=el('li',null,list),name=r.kind==='http'?r.base.replace(/^https?:\/\//,''):r.name,b=el('button',null,row,'ropen'),text=el('span',null,b);b.prepend(ic(r.kind==='http'?'cloud':'folder'));
    el('b',name,text,'cut');el('span',(r.kind==='http'?'Server, ':'')+many(r.songs,'song')+', opened '+dayAgo(r.at),text,'m s cut');
    b.onclick=()=>r.kind==='http'?tryOpen('Connecting…',()=>HD.connectServer(r.base,r.token)):tryOpen('Opening “'+name+'”…',async()=>{const h=await handleStore('dir:'+r.id);if(!h)throw Error('The browser no longer has “'+name+'”. Choose the folder again.');dirIds.set(h,r.id);await openGranted(h)},name);
    put(el('button',null,row,'ic'),'x','Remove '+name+' from this list').onclick=async()=>{const at=[...list.children].indexOf(row);forgetSource(r);
      /* a server that is forgotten doesn't open by itself at the next start either, and its token goes too */
      const saved=sourceCfg();if(r.kind==='http'&&saved?.kind==='http'&&saved.base===r.base&&!(HD.source.kind==='http'&&LIB))saveSourceCfg(null);
      await recentList(box,last);(box.querySelectorAll('li>.ic')[Math.min(at,box.querySelectorAll('li').length-1)]||box.parentNode.querySelector('.btn')).focus()}}}

const CONNECT_HIDE=['tabs','q','ck','panels','sides','topmore','bar'];
function showConnect(canCancel=false){
  if(scan_&&document.querySelector('.connect'))return;
  const empty=!canCancel||!LIB;
  document.body.classList.toggle('connecting',empty);
  if(empty)for(const i of CONNECT_HIDE)$(i).hidden=true;
  const ws=$('ws');ws.replaceChildren();
  const box=el('div',null,ws,'connect');
  const hd=el('div',null,box,'chd');el('h1','Open your music in Oli',hd);
  if(canCancel&&LIB)el('button','Back to library',hd,'btn').onclick=()=>{document.body.classList.remove('connecting');for(const i of CONNECT_HIDE)$(i).hidden=false;layout(false);dressBar(true)};
  el('p','Choose the folder with your music, and Oli plays it from there.',box);
  el('p',PLAYS+'. Nothing is uploaded, no account is needed, and your playlists, ratings and plays stay in this browser.',box,'m s');

  /* one thing to do: choose the folder, or open the one of last time again. All else is below it */
  const main=el('section',null,box,'cmain'),row=el('div',null,main,'row'),pick=el('button','Choose your music folder',row,'btn go');
  paintScan=scanCard(main);
  const status=el('p','',main,'cstatus');status.id='cstatus';status.setAttribute('role','status');
  /* whoever leaves this screen goes on with the library that is there, so a scan may not change it later */
  new MutationObserver((_,o)=>{if(!box.isConnected){o.disconnect();HD.stopScan()}}).observe(ws,{childList:true});
  pick.onclick=()=>window.showDirectoryPicker?tryOpen('Opening the folder…',()=>HD.connectFolder(null)):$('dirfile').click();
  if(window.showDirectoryPicker)el('button','Folder window doesn’t open? Try the other one',main,'nm s other_').onclick=()=>$('dirfile').click();
  const recent=el('div',null,main,'crecent');recent.hidden=true;
  lastFolder().catch(()=>null).then(h=>{recentList(recent,h);if(!h)return;const b=el('button','Open “'+h.name+'” again',null,'btn go');pick.textContent='Choose another folder';pick.classList.remove('go');row.prepend(b);
    b.onclick=()=>openAgain(h)}).catch(()=>{});

  installCard(box);
  /* songs that were downloaded play without any of this */
  if(HD.offline?.count()>0){const c=el('section',null,box,'ccard');el('h2','Offline downloads',c);
    el('p',many(HD.offline.count(),'song')+' on this device ('+fmtBytes(HD.offline.totalBytes())+'). They play without a network or a server.',c,'m s');
    el('button','Open offline library',el('div',null,c,'row'),'btn').onclick=()=>tryOpen('Opening…',()=>HD.connectOffline())}

  const saved=sourceCfg(),srv=el('details',null,box,'ccard');el('summary','Play from a server instead',srv);srv.open=saved?.kind==='http'&&!!saved.base;
  el('p','For music on another computer, and for phones that can’t open a folder. It is serve.py, or any web server that allows other pages (CORS). With serve.py songs can also be made smaller on the way, and be downloaded.',srv,'m s');
  const form=el('form',null,srv,'cform');
  const urlIn=el('input',null,form);urlIn.type='url';urlIn.placeholder='https://music.example.com or http://192.168.1.10:8080';urlIn.value=saved?.base??'';urlIn.setAttribute('aria-label','Server URL');
  const tokIn=el('input',null,form);tokIn.type='password';tokIn.autocomplete='off';tokIn.placeholder='Access token (optional)';tokIn.value=saved?.token??'';tokIn.setAttribute('aria-label','Access token');
  const goBtn=el('button','Connect',el('div',null,form,'row'),'btn');goBtn.type='submit';
  form.onsubmit=async e=>{e.preventDefault();goBtn.disabled=true;await tryOpen('Connecting…',()=>HD.connectServer(urlIn.value,tokIn.value));goBtn.disabled=false}
}

HD.mountLibrary=(library,infoObj={})=>{
  endFade();for(const x of A){x.pause();x.u='';letGo(x);x.removeAttribute('src')}
  cur=null;queue=[];base=[];pos=-1;want=false;bad.clear();
  indexLibrary(library,infoObj);choose();
  document.body.classList.remove('connecting');
  for(const i of CONNECT_HIDE)$(i).hidden=false;
  HD.query.source={kind:'library'};HD.query.words='';HD.query.pick={};HD.query.not={};HD.query.sort=UI.sort;
  if(setting('start','home')==='home'){const i=UI.layouts.findIndex(l=>keysAll(l).includes('home'));if(i>=0)UI.cur=i}
  tabs();layout(false);resume();if(!cur)showNow();dressBar(true);if(typeof stepsBegin==='function')stepsBegin();paintSource();paintMnav();if(!HD.source.passing)HD.notice('passing');grant();if(waiting_)filesGo();offerLarger()};
/* a 4K screen at full resolution: at the size for others all is tiny there. Asked once */
function offerLarger(){if(innerWidth<2400||devicePixelRatio>=1.5||setting('largeasked')||setting('fs')!=null||setting('row')!=null||HD.source.passing)return;HD.notice('larger','This is a large screen. Show text, rows and covers larger?',['Larger',()=>{const was=setting('panels');HD.store.change('settings',s=>({...s,row:DENSITY.roomy[0]+4,fs:DENSITY.roomy[1]+2,largeasked:true}),{});setPanes({hsize:180});look();HD.refresh();paintPaneSet();HD.say('Larger now. Settings > Look has the sizes.',()=>{HD.store.change('settings',s=>{const o={...s,largeasked:true};delete o.row;delete o.fs;if(was)o.panels=was;else delete o.panels;return o},{});pane_=paneRead();dressPanes();look();HD.refresh();paintPaneSet()})}],['No',()=>setSetting('largeasked',true)])}

/* ---- the menu of the icon on the taskbar ---- its Previous, Play or pause and Next, which build_web.py puts in the manifest, open ./?do=...
   The browser hands that to the window that is open, or to a new one, where it waits for the library */
const WISHES={prev:()=>HD.step(-1),play:()=>HD.toggle(),next:()=>HD.step(1),shuffle:()=>HD.shuffleAll(),search:()=>{$('set').hidden=true;for(const d of document.querySelectorAll('dialog[open]'))d.close();$('q').focus();$('q').select()}};let wish='';
/* the song goes on after a restart for a new version */
try{if(sessionStorage.getItem('hdplayer:go')){sessionStorage.removeItem('hdplayer:go');wish='play'}}catch(e){}
const grant=()=>{const k=wish;if(!LIB||!k)return;wish='';WISHES[k]()};
if(!IS_FILE&&window.launchQueue){
  /* a page that is loaded again hears its last wish once more, as soon as it listens */
  let again=performance.getEntriesByType('navigation')[0]?.type==='reload';setTimeout(()=>again=false,2000);
  launchQueue.setConsumer(({targetURL,files})=>{
    /* "Open with Oli": 8y-files.js */
    if(files?.length){if(!again)Promise.all(files.map(h=>h.getFile())).then(filesCome).catch(e=>HD.say('The browser could not read that file. '+e.message));return}
    if(!targetURL)return;const to=new URL(targetURL),k=to.searchParams.get('do');
    /* a link to a server, or with its token, that comes to a window with another library */
    if(k===null&&['server','token'].some(p=>to.searchParams.has(p))&&to.href!==location.href){location.href=to.href;return}
    if(!again&&Object.hasOwn(WISHES,k)){wish=k;grant()}});
  const here=new URL(location.href);if(here.searchParams.has('do')){here.searchParams.delete('do');history.replaceState(history.state,'',here)}}

/* the songs of this device play because the server gave no answer. Oli asks it again now and then, and says when it is back */
function serverAway(base){const id='srvaway',src=HD.source,mine=()=>HD.source===src;HD.notice(id,'The server gives no answer. These are the songs on this device.',['Try again',()=>location.reload()],['Close']);
  const ask=async()=>{if(!mine())return clearInterval(again),HD.notice(id);if(document.hidden)return;try{await fetch((base?base+'/':'')+'_Player/library.js',{method:'HEAD',mode:'no-cors',cache:'no-store',signal:AbortSignal.timeout(8000)})}catch(e){return}
      if(!mine())return;clearInterval(again);HD.notice(id,'The server is back.',['Open the library',()=>location.reload()],['Later'])},again=setInterval(ask,30e3);addEventListener('online',ask,{once:true});HD.askServer=ask}

/* ---- start ---- */
choose();
if(LIB){HD.query.sort=UI.sort;if(setting('start','home')==='home'){const i=UI.layouts.findIndex(l=>keysAll(l).includes('home'));if(i>=0)UI.cur=i}tabs();layout(false);resume();if(!cur)showNow();stepsBegin();paintSource();paintMnav();offerLarger()}
else if(IS_FILE){document.body.classList.add('connecting');for(const i of CONNECT_HIDE)$(i).hidden=true;const m=el('div',null,$('ws'),'gone_');el('h1','The song list is missing',m);el('p','Run this in the folder where Oli is, then reload the page:',m);el('pre','python build_player.py',m)}
else{(async()=>{
  if('serviceWorker'in navigator)navigator.serviceWorker.register('sw.js').catch(()=>{});
  const qp=new URLSearchParams(location.search),srvParam=qp.get('server'),tokParam=qp.get('token')||'',saved=sourceCfg();
  /* a server may take long to answer, or say nothing. After a moment the first screen is there, and what is opened on it counts, not the server that answers later */
  const turn=openTurn,taken=()=>LIB||openTurn!==turn;let there=false,word='',why='',gone=false;
  const screen=()=>{if(there||taken())return;there=true;showConnect(false);paintSource();connectSay(word)},soon=setTimeout(screen,1500);
  const meet=async(base,tok)=>{if(taken())return true;word='Connecting to '+(base||'this server')+'…';if(there)connectSay(word);
    try{await HD.connectServer(base,tok,true);return true}catch(e){why=e.message;gone=!!e.away;word='';return taken()}};
  if(srvParam&&await meet(srvParam,tokParam))return clearTimeout(soon),filesGo();
  /* if hosted directly by serve.py --web-dir dist, auto-connect to same-origin library, with the token of the link or the one of last time.
     HEAD is never answered from the cache of the service worker, so a server that is off is seen as off. Whoever has songs on this device doesn't wait long for it */
  const home_=saved?.kind==='http'&&!saved.base;
  for(const tok of new Set([tokParam,home_&&saved.token||'']))
    try{const ctl=new AbortController(),far=setTimeout(()=>ctl.abort(),HD.patience),soon_=setTimeout(()=>HD.offline?.count()>0&&ctl.abort(),Math.min(4e3,HD.patience));let r;try{r=await fetch(withToken('_Player/library.js',tok),{method:'HEAD',headers:fetchHeaders(tok),signal:ctl.signal})}catch(e){if(home_){gone=true;why='No answer from the server of this page. Is it on, and is this device in the same network?'}break}finally{clearTimeout(far);clearTimeout(soon_)}if(r.ok&&await meet('',tok))return clearTimeout(soon),filesGo()}catch(e){}
  if(saved?.kind==='http'&&saved.base&&await meet(saved.base,saved.token||''))return clearTimeout(soon),filesGo();
  /* without a network, or without an answer from the server, the songs on this device open by themselves */
  await HD.offline?.readyPromise?.catch(()=>{});
  if(!taken()&&(!navigator.onLine||gone)&&HD.offline?.count()>0){try{await HD.connectOffline(gone);clearTimeout(soon);if(gone)serverAway(saved.base);return filesGo()}catch(e){}}
  clearTimeout(soon);screen();if(!taken()&&connectSay(why,!!why)&&gone)el('button','Try again',$('cstatus'),'btn').onclick=()=>location.reload();
  /* the folder of last time opens by itself when the browser still allows it. An installed Oli has that for good, and a page after "Allow on every visit" */
  if(!taken()&&saved?.kind==='folder')try{const h=await lastFolder();if(h&&!taken()&&await h.queryPermission({mode:'read'})==='granted'&&await openFolder(h,true))return}catch(e){}
  filesGo()})()}
