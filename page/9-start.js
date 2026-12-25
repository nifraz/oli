/* ---- player bar ---- */
function showNow(){const n=$('now'),r=$('marks');n.replaceChildren();r.replaceChildren();document.title=cur?cur.t+' – Oli':'Oli';if(!cur){const c=el('div',null,n,'cov');c.style.width=c.style.height='70px';c.append(ic('note'));el('span','Pick a song to start.',n,'m');paintState();paintTime();return}
  HD.cover(cur.al,70,n);const d=el('div',null,n);el('b',cur.t,d,'cut').title=cur.t;people(cur.a,'a',d,'m s cut').title=list(cur.a);if(cur.al){const song=cur;const from=el('div',null,d,'m s cut');el('button',cur.al.t,from,'nm').onclick=()=>HD.only('al',song.al.p);if(cur.al.y)from.append(' · '+cur.al.y.slice(0,4));if(cur.c.length){const by=people(cur.c,'c',d,'m s cut by_');by.prepend('Music: ');by.title=list(cur.c)}stars(cur,r);heart(cur,r)}paintState();paintTime()}
HD.on('song',()=>look());
/* two tabs of Oli should not sound together: the one that starts tells the others, and they pause */
const ME=Math.random();let told=false;const tellTabs=()=>{const on=sounding();if(on&&!told)try{localStorage.setItem('hdplayer:playing',JSON.stringify([ME,Date.now()]))}catch(e){}told=on};
addEventListener('storage',e=>{if(e.key!=='hdplayer:playing'||!e.newValue||!sounding())return;HD.toggle();HD.say('Paused, because Oli now plays in another tab.')});
function paintState(){document.body.classList.toggle('sounding',sounding());tellTabs();put($('pp'),sounding()?'pause':'play',sounding()?'Pause':'Play');mark();tell('state')}
function paintTime(){const a=A[live],d=a.duration||cur?.d||0;$('t1').textContent=fmt(d);if(dragging)return paintWave();$('t0').textContent=fmt(cur?Math.floor(a.currentTime):0);$('seek').value=cur&&d?a.currentTime/d*1000:0;fill($('seek'));paintWave();mini?.time()}
$('seek').oninput=()=>{dragging=true;$('t0').textContent=fmt($('seek').value/1000*(A[live].duration||0));fill($('seek'));paintWave()};$('seek').onchange=()=>{dragging=false;const a=A[live];if(cur&&a.duration)a.currentTime=$('seek').value/1000*a.duration};
for(const t of['pointerup','pointercancel','blur'])$('seek').addEventListener(t,()=>setTimeout(()=>dragging=false));
put($('prev'),'prev','Previous (P)').onclick=()=>HD.step(-1);put($('next'),'next','Next (N)').onclick=()=>HD.step(1);$('pp').onclick=()=>HD.toggle();
$('shuf').onclick=()=>{HD.setShuffle({'':'songs',songs:'albums',albums:''}[shuffle]);HD.say($('shuf').title)};$('rep').onclick=()=>{HD.setRepeat({'':'all',all:'one',one:''}[repeat]);HD.say($('rep').title)};
$('vol').value=volume_;fill($('vol'));$('vol').oninput=()=>{volume_=+$('vol').value;fill($('vol'));muted=false;paintMute();volume()};$('vol').onchange=()=>setSetting('volume',volume_);
$('level').value=level;$('level').onchange=()=>{level=$('level').value;setSetting('level',level);volume()};
const fadeText=()=>$('fadetext').textContent=fadeFor?many(fadeFor,'second'):'off';$('fade').value=fadeFor;fill($('fade'));fadeText();$('fade').oninput=()=>{fadeFor=+$('fade').value;fadeText();setSetting('fade',fadeFor)};
const paintMute=()=>put($('volb'),muted?'mute':'vol',muted?'Unmute':'Mute');paintMute();$('volb').onclick=()=>{muted=!muted;paintMute();volume()};

const media=navigator.mediaSession;if(media){HD.on('song',s=>{const art=s.al?.c&&!s.al.noCover?[{src:new URL(enc(within(s.al,s.al.c)),location.href).href}]:[];const about={title:s.t,artist:s.a.join(', '),album:s.al?.t||''};try{media.metadata=new MediaMetadata({...about,artwork:art})}catch(e){media.metadata=new MediaMetadata(about)}});
  HD.on('state',()=>media.playbackState=sounding()?'playing':'paused');for(const[k,f]of[['play',()=>sounding()||HD.toggle()],['pause',()=>sounding()&&HD.toggle()],['nexttrack',()=>HD.step(1)],['previoustrack',()=>HD.step(-1)],['seekto',d=>A[live].currentTime=d.seekTime]])try{media.setActionHandler(k,f)}catch(e){}}

for(const[i,k]of[['be','eq'],['bf','spectrum'],['bl','lyrics'],['bd','details'],['bq','queue']]){const f=()=>$(i).setAttribute('aria-pressed',HD.ui.shown(k));$(i).onclick=()=>HD.ui.toggle(k);HD.on('layout',f)}
/* a dot on the button while the equaliser changes the sound */
const paintEq=()=>{const on=eq.on&&snd.on;$('be').classList.toggle('dot',on);$('be').title='Equaliser (E)'+(on?': on, '+eq.name:'')};for(const k of['eq','tools'])HD.on(k,paintEq);paintEq();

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
  favourite:['Favourite','f',()=>cur&&!cur.gone&&HD.favourite(cur)],search:['Search','/',()=>{$('q').focus();$('q').select()}],lyrics:['Lyrics','l',()=>HD.ui.toggle('lyrics')],sing:['Sing along','k',()=>HD.sing()],details:['Details','i',()=>HD.ui.toggle('details')],queue:['Queue','q',()=>HD.ui.toggle('queue')],mini:['Mini player','m',()=>HD.mini()],mark:['Bookmark this moment','t',()=>HD.markNow()],full:['Full screen','b',()=>HD.full()],picture:['Full-screen picture','v',()=>HD.picture()],freeze:['Freeze the live view','z',()=>view.shown&&view.freeze()],hold:['Hold the average in the live view','a',()=>view.shown&&view.hold()],eq:['Equaliser','e',()=>HD.ui.toggle('eq')],spectrum:['Spectrum','s',()=>HD.ui.toggle('spectrum')],help:['Help','?',()=>info('help')],spot:['Show the song that plays','j',()=>HD.spot()]};
Object.defineProperty(HD,'KEYS',{get:()=>({...Object.fromEntries(Object.entries(ACTIONS).map(([a,x])=>[a,x[1]])),...setting('keys',{})})});
const KEYNAMES={' ':'Space','':'–',arrowleft:'←',arrowright:'→',arrowup:'↑',arrowdown:'↓'},keyName=k=>KEYNAMES[k]??(k.length===1?k.toUpperCase():k[0].toUpperCase()+k.slice(1));
function onKey(e){if(stripKey(e))return;const t=e.target,k=e.key.toLowerCase(),now=HD.KEYS,f=ACTIONS[Object.keys(ACTIONS).find(a=>now[a]===k)]?.[2];if(!f||e.defaultPrevented||e.ctrlKey||e.metaKey||e.altKey||document.querySelector('dialog[open]')||$('menu')||/^(SELECT|TEXTAREA)$/.test(t.tagName)||(t.tagName==='INPUT'&&!(t.type==='range'&&(k===' '||t.id==='seek'||!k.startsWith('arrow')))&&!(t.type==='checkbox'&&k!==' '))||(e.repeat&&!k.startsWith('arrow'))||(k===' '&&/^(BUTTON|SUMMARY)$/.test(t.tagName)))return;e.preventDefault();f()}
addEventListener('keydown',onKey);
/* choosing the keys. Only what differs is saved. A key has one action */
let waiting=null;const paintKeys=()=>{const now=HD.KEYS,box=$('keylist'),help=$('helpkeys');box.replaceChildren();help.replaceChildren();for(const a in ACTIONS){const[name]=ACTIONS[a];el('dt',name,box);const b=el('button',waiting===a?'Press a key…':keyName(now[a]),el('dd',null,box),'btn key');b.dataset.a=a;b.setAttribute('aria-label',name+': '+b.textContent);b.onclick=()=>{waiting=a;paintKeys()};
    if(waiting===a)b.focus();if(now[a]){el('kbd',keyName(now[a]),el('dt',null,help));el('dd',name,help)}}};
const setKeys=keys=>{const own=Object.fromEntries(Object.entries(keys).filter(([a,k])=>ACTIONS[a]&&ACTIONS[a][1]!==k));setSetting('keys',Object.keys(own).length?own:undefined)};
$('keys').addEventListener('keydown',e=>{if(!waiting)return;e.preventDefault();e.stopPropagation();const k=e.key.toLowerCase(),a=waiting;if(k==='escape'){waiting=null;return paintKeys()}
  if(['tab','enter','shift','control','alt','altgraph','meta','capslock','dead','unidentified','process'].includes(k)||e.ctrlKey||e.metaKey||e.altKey)return;
  const keys=HD.KEYS,had=Object.keys(ACTIONS).find(x=>x!==a&&keys[x]===k);waiting=null;keys[a]=k;if(had){keys[had]='';HD.say(keyName(k)+' was for '+ACTIONS[had][0]+', which has no key now.')}setKeys(keys);paintKeys()},true);
$('keys').oncancel=e=>{if(waiting)e.preventDefault()};$('keys').onclose=()=>{waiting=null;paintKeys()};$('keys').querySelector('.reset').onclick=()=>{waiting=null;setKeys({});paintKeys()};$('keysb').onclick=()=>info('keys');paintKeys();
HD.on('played',s=>HD.store.change('plays',p=>({...p,[s.i]:[(p[s.i]?.[0]||0)+1,Math.floor(Date.now()/1000)]}),{}));

/* ---- help and about ---- */
function info(i){for(const d of document.querySelectorAll('.sheet'))d.close();$('set').hidden=true;
  if(i==='about'){const day=LIB&&new Date(LIB.built),b=[...$('about').querySelectorAll('.figures b')];[LIB&&HD.songs.length,LIB&&HD.albums.length,LIB&&Math.round(sum(HD.songs)/3600)].forEach((n,i)=>b[i].textContent=LIB?n.toLocaleString('en'):'–');
    b[3].textContent=LIB?day.toLocaleDateString([],{dateStyle:'medium'}):'–';b[3].title=LIB?day.toLocaleString([],{dateStyle:'full',timeStyle:'short'}):''}
  $(i).showModal();$(i).scrollTop=0}
for(const d of document.querySelectorAll('.sheet')){put(d.querySelector('.shut'),'x','Close').onclick=()=>d.close();if(d.id!=='rule')d.onclick=e=>{if(e.target===d)d.close()}}
put($('person').querySelector('.prior'),'left','Back');put($('bh'),'help','Help (?)').onclick=()=>info('help');$('app').onclick=()=>info('about');$('help').querySelector('.toabout').onclick=()=>info('about');$('about').querySelector('.tohelp').onclick=()=>info('help');$('about').querySelector('.tokeys').onclick=()=>info('keys');

/* ---- settings ---- */
/* a window beside which Oli stays in sight, so that every change is seen at once */
const SECTIONS={look:'Look',bar:'Player bar',menus:'Menus',library:'Library',sound:'Sound',data:'Your data'};let section='look';
const setNav=$('set').querySelector('nav');for(const k in SECTIONS){const b=el('button',SECTIONS[k],setNav);b.dataset.s=k;b.onclick=()=>HD.settings(k)}
HD.settings=(k=section)=>{section=SECTIONS[k]?k:'look';paintMood();for(const b of setNav.children)b.setAttribute('aria-pressed',b.dataset.s===section);for(const x of $('set').querySelectorAll('section'))x.hidden=x.dataset.s!==section;$('sett').textContent=SECTIONS[section];const was=$('set').hidden;$('set').hidden=false;$('set').querySelector('.pg').scrollTop=0;if(was)setNav.querySelector('[aria-pressed=true]').focus({preventScroll:true})};
put($('bs'),'gear','Settings').onclick=()=>$('set').hidden?HD.settings():$('set').hidden=true;put($('set').querySelector('.shut'),'x','Close (Esc)').onclick=()=>$('set').hidden=true;
addEventListener('pointerdown',e=>{if(!$('set').hidden&&!e.target.closest('#set,#bs,#dlg,#msg,#menu,#submenu'))$('set').hidden=true},true);
/* a row of choices: [[value, name]]. now() tells which one it is */
const options=(id,all,now,set)=>{const box=$(id);box.setAttribute('role','group');box.setAttribute('aria-label',box.previousElementSibling.textContent);for(const[v,t]of all){const b=el('button',t,box);b.onclick=()=>{set(v);box.paint()};b.v=v}box.paint=()=>{const n=now();for(const b of box.children)b.setAttribute('aria-pressed',b.v===n)};box.paint()};
const tickList=(id,all,has,set)=>{for(const[k,t]of all){const l=el('label',null,$(id)),i=el('input',null,l);i.type='checkbox';i.dataset.k=k;i.checked=has(k);el('span',t,l);i.onchange=()=>set(k,i.checked)}};
/* the buttons of the player bar */
const barButtons=()=>[['be','Equaliser','eq'],['bf','Spectrum','spectrum'],['bl','Lyrics','lyrics'],['bd','Details','details'],['bq','Playing','queue'],['sleep','Sleep timer'],['mini','Mini player'],['full','Full screen']].filter(([i,,k])=>(!k||P[k])&&(i!=='mini'||window.documentPictureInPicture)),barOff=()=>{const o=setting('baroff',[]);return Array.isArray(o)?o:[]};
/* a line between two groups goes when one of them is empty */
const paintButtons=()=>{const off=barOff(),can=new Set(barButtons().map(b=>b[0]));let seen=false,line=null;for(const e of $('end').children){if(e.className==='split'){e.hidden=true;if(seen)line=e;continue}e.hidden=!can.has(e.id)||off.includes(e.id);if(!e.hidden){if(line)line.hidden=false;line=null;seen=true}}for(const i of $('barticks').querySelectorAll('input'))i.checked=!off.includes(i.dataset.k)};
const showButton=(i,yes)=>{const off=barOff().filter(x=>x!==i);if(!yes)off.push(i);setSetting('baroff',off.length?off:undefined);paintButtons();paintWave()};
tickList('barticks',barButtons(),()=>true,showButton);paintButtons();
tickList('menuticks',Object.entries(MENUPARTS),k=>!menuOff().includes(k),(k,yes)=>{const off=menuOff().filter(x=>x!==k);if(!yes)off.push(k);setSetting('menuoff',off.length?off:undefined)});
const theme=()=>document.documentElement.dataset.theme=$('theme').value=setting('theme','');$('theme').onchange=()=>{setSetting('theme',$('theme').value);theme();look()};theme();
const ACCENTS=[['From the cover'],['Peacock','#0a6170','#56c4d2'],['Marigold','#735200','#efb93f'],['Leaf','#27662f','#82cc7e'],['Indigo','#3e4fae','#a0b0ff'],['Lotus','#9f2a63','#f492c0'],['Vermilion','#a03418','#ff9474']]; // for light and dark
const OWN=ACCENTS.push(['Your own'])-1,CORNERS={square:1,round:8,rounder:15},DENSITY={compact:[24,12],normal:[28,13],roomy:[38,14]};
/* "oli" is sound and light: the page takes its colour from the cover of the song that plays */
function look(){const n=setting('acc',0),own=n===OWN,a=n&&!own&&ACCENTS[n]||ACCENTS[1],root=document.documentElement,r=root.style,h=own?setting('hue',200):!n&&cur?.al?.h,light=setting('light','soft');
  document.body.classList.toggle('lit',!!h&&light!=='off');document.body.classList.toggle('whole',light==='whole'&&!!cur?.al);root.classList.toggle('black',!!setting('black',false));
  r.setProperty('--h',h||0);r.setProperty('--acc',h||own?'light-dark(oklch(.44 .1 '+(h||0)+'),oklch(.8 .1 '+(h||0)+'))':'light-dark('+a[1]+','+a[2]+')');r.setProperty('--fs',setting('fs',13)+'px');r.setProperty('--rad',(CORNERS[setting('corner','round')]||8)+'px');r.setProperty('--wh',setting('waveh',68)+'px');
  for(const[i,v]of[['rowh',rowH()],['fsz',setting('fs',13)],['hue',setting('hue',200)],['waveh',setting('waveh',68)]]){$(i).value=v;fill($(i))}$('hueline').hidden=!own;[...$('accents').children].forEach((b,i)=>b.setAttribute('aria-pressed',i===n));for(const i of['black','lights','density','corners'])$(i).paint?.();paintLight();paintWave();mini?.look()}
/* the cover behind everything. It is blurred while it is small and then enlarged, which costs the graphics chip next to nothing */
let lightOf=null;const lightSize=()=>$('light').style.setProperty('--k',Math.max(innerWidth,innerHeight)/120);addEventListener('resize',lightSize);lightSize();
function paintLight(){const al=setting('light','soft')==='whole'?cur?.al||null:null,box=$('light');if(al===lightOf)return;lightOf=al;const old=[...box.children];if(al)HD.cover(al,160,box);setTimeout(()=>old.forEach(e=>e.remove()),al?600:0)}
ACCENTS.forEach(([name,light,dark],i)=>{const b=el('button',null,$('accents'));if(light)b.style.backgroundColor='light-dark('+light+','+dark+')';else b.className=i?'own':'any';b.title=name;b.setAttribute('aria-label',name);b.onclick=()=>{setSetting('acc',i);look()}});
const pickLook=(id,key,start,all)=>options(id,all,()=>setting(key,start),v=>{setSetting(key,v===start?undefined:v);look()});
pickLook('black','black',false,[[false,'Dark'],[true,'Black']]);pickLook('lights','light','soft',[['off','Off'],['soft','Soft'],['whole','Whole page']]);pickLook('corners','corner','round',[['square','Square'],['round','Round'],['rounder','Very round']]);
options('density',[['compact','Compact'],['normal','Normal'],['roomy','Roomy']],()=>Object.keys(DENSITY).find(k=>DENSITY[k][0]===rowH()&&DENSITY[k][1]===setting('fs',13)),v=>{const[row,fs]=DENSITY[v];HD.store.change('settings',s=>({...s,row,fs}),{});look();HD.refresh()});look();
for(const[i,k]of[['rowh','row'],['fsz','fs']])$(i).oninput=()=>{setSetting(k,+$(i).value);look();HD.refresh()};for(const i of['hue','waveh'])$(i).oninput=()=>{setSetting(i,+$(i).value);look()};
$('hid').checked=setting('hidden',false);$('hid').onchange=()=>{setSetting('hidden',$('hid').checked);sel.clear();choose();HD.refresh()};
$('letters').checked=setting('letters',true);$('letters').onchange=()=>{setSetting('letters',$('letters').checked?undefined:false);HD.refresh()};
$('start').value=setting('start','home');$('start').onchange=()=>setSetting('start',$('start').value);
$('reset').onclick=()=>HD.ui.reset();

/* ---- start ---- */
choose();
if(!LIB){for(const i of['tabs','q','panels'])$(i).hidden=true;const m=el('div',null,$('ws'),'gone_');el('h1','The song list is missing',m);el('p','Run this in the folder where Oli is, then reload the page:',m);el('pre','python build_player.py',m)}
else{HD.query.sort=UI.sort;if(setting('start','home')==='home'){const i=UI.layouts.findIndex(l=>keysAll(l).includes('home'));if(i>=0)UI.cur=i}tabs();layout(false);resume();if(!cur)showNow()}
