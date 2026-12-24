/* ---- player bar ---- */
function showNow(){const n=$('now'),r=$('marks');n.replaceChildren();r.replaceChildren();document.title=cur?cur.t+' – Oli':'Oli';if(!cur){const c=el('div',null,n,'cov');c.style.width=c.style.height='70px';c.append(ic('note'));el('span','Pick a song to start.',n,'m');paintState();paintTime();return}
  HD.cover(cur.al,70,n);const d=el('div',null,n);el('b',cur.t,d,'cut').title=cur.t;people(cur.a,'a',d,'m s cut').title=list(cur.a);if(cur.al){const song=cur;const from=el('div',null,d,'m s cut');el('button',cur.al.t,from,'nm').onclick=()=>HD.only('al',song.al.p);if(cur.al.y)from.append(' · '+cur.al.y.slice(0,4));if(cur.c.length){const by=people(cur.c,'c',d,'m s cut by_');by.prepend('Music: ');by.title=list(cur.c)}stars(cur,r);heart(cur,r)}paintState();paintTime()}
HD.on('song',()=>look());
function paintState(){document.body.classList.toggle('sounding',sounding());put($('pp'),sounding()?'pause':'play',sounding()?'Pause':'Play');mark();tell('state')}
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

for(const[i,k]of[['be','eq'],['bf','spectrum'],['bl','lyrics'],['bd','details'],['bq','queue']]){$(i).hidden=!P[k];const f=()=>$(i).setAttribute('aria-pressed',HD.ui.shown(k));$(i).onclick=()=>HD.ui.toggle(k);HD.on('layout',f)}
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
  favourite:['Favourite','f',()=>cur&&!cur.gone&&HD.favourite(cur)],search:['Search','/',()=>{$('q').focus();$('q').select()}],lyrics:['Lyrics','l',()=>HD.ui.toggle('lyrics')],sing:['Sing along','k',()=>HD.sing()],details:['Details','i',()=>HD.ui.toggle('details')],queue:['Queue','q',()=>HD.ui.toggle('queue')],mini:['Mini player','m',()=>HD.mini()],mark:['Bookmark this moment','t',()=>HD.markNow()],full:['Full screen','b',()=>HD.full()],picture:['Full-screen picture','v',()=>HD.picture()],freeze:['Freeze the live view','z',()=>view.shown&&view.freeze()],hold:['Hold the average in the live view','a',()=>view.shown&&view.hold()],eq:['Equaliser','e',()=>HD.ui.toggle('eq')],spectrum:['Spectrum','s',()=>HD.ui.toggle('spectrum')],help:['Help','?',()=>info('help')]};
Object.defineProperty(HD,'KEYS',{get:()=>({...Object.fromEntries(Object.entries(ACTIONS).map(([a,x])=>[a,x[1]])),...setting('keys',{})})});
const KEYNAMES={' ':'Space','':'–',arrowleft:'←',arrowright:'→',arrowup:'↑',arrowdown:'↓'},keyName=k=>KEYNAMES[k]??(k.length===1?k.toUpperCase():k[0].toUpperCase()+k.slice(1));
function onKey(e){const t=e.target,k=e.key.toLowerCase(),now=HD.KEYS,f=ACTIONS[Object.keys(ACTIONS).find(a=>now[a]===k)]?.[2];if(!f||e.defaultPrevented||e.ctrlKey||e.metaKey||e.altKey||document.querySelector('dialog[open]')||$('menu')||/^(SELECT|TEXTAREA)$/.test(t.tagName)||(t.tagName==='INPUT'&&!(t.type==='range'&&(k===' '||t.id==='seek'||!k.startsWith('arrow')))&&!(t.type==='checkbox'&&k!==' '))||(e.repeat&&!k.startsWith('arrow'))||(k===' '&&/^(BUTTON|SUMMARY)$/.test(t.tagName)))return;e.preventDefault();f()}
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
put($('bh'),'help','Help (?)').onclick=()=>info('help');$('app').onclick=()=>info('about');$('help').querySelector('.toabout').onclick=()=>info('about');$('about').querySelector('.tohelp').onclick=()=>info('help');$('about').querySelector('.tokeys').onclick=()=>info('keys');

/* ---- settings ---- */
put($('bs'),'gear','Settings').onclick=()=>$('set').hidden=!$('set').hidden;
addEventListener('pointerdown',e=>{if(!$('set').hidden&&!e.target.closest('#set,#bs,#dlg'))$('set').hidden=true},true);
const theme=()=>document.documentElement.dataset.theme=$('theme').value=setting('theme','');$('theme').onchange=()=>{setSetting('theme',$('theme').value);theme();mini?.look()};theme();
const ACCENTS=[['From the cover'],['Peacock','#0a6170','#56c4d2'],['Marigold','#735200','#efb93f'],['Leaf','#27662f','#82cc7e'],['Indigo','#3e4fae','#a0b0ff'],['Lotus','#9f2a63','#f492c0'],['Vermilion','#a03418','#ff9474']]; // for light and dark
/* "oli" is sound and light: the page takes its colour from the cover of the song that plays */
function look(){const n=setting('acc',0),a=n&&ACCENTS[n]||ACCENTS[1],r=document.documentElement.style,h=!n&&cur?.al?.h;document.body.classList.toggle('lit',!!h);r.setProperty('--h',h||0);r.setProperty('--acc',h?'light-dark(oklch(.44 .1 '+h+'),oklch(.8 .1 '+h+'))':'light-dark('+a[1]+','+a[2]+')');r.setProperty('--fs',setting('fs',13)+'px');$('rowh').value=rowH();$('fsz').value=setting('fs',13);fill($('rowh'));fill($('fsz'));[...$('accents').children].forEach((b,i)=>b.setAttribute('aria-pressed',i===n));paintWave();mini?.look()}
ACCENTS.forEach(([name,light,dark],i)=>{const b=el('button',null,$('accents'));if(light)b.style.backgroundColor='light-dark('+light+','+dark+')';else b.className='any';b.title=name;b.setAttribute('aria-label',name);b.onclick=()=>{setSetting('acc',i);look()}});look();
for(const[i,k]of[['rowh','row'],['fsz','fs']])$(i).oninput=()=>{setSetting(k,+$(i).value);look();HD.refresh()};
$('hid').checked=setting('hidden',false);$('hid').onchange=()=>{setSetting('hidden',$('hid').checked);sel.clear();choose();HD.refresh()};
$('start').value=setting('start','home');$('start').onchange=()=>setSetting('start',$('start').value);
$('reset').onclick=()=>HD.ui.reset();

/* ---- start ---- */
choose();
if(!LIB){for(const i of['tabs','q','panels'])$(i).hidden=true;const m=el('div',null,$('ws'),'gone_');el('h1','The song list is missing',m);el('p','Run this in the folder where Oli is, then reload the page:',m);el('pre','python build_player.py',m)}
else{HD.query.sort=UI.sort;if(setting('start','home')==='home'){const i=UI.layouts.findIndex(l=>keysAll(l).includes('home'));if(i>=0)UI.cur=i}tabs();layout(false);resume();if(!cur)showNow()}
