/* ---- Oli as an app ---- what only an installed Oli has, how it is installed, and new versions */
const installed=()=>['standalone','window-controls-overlay','minimal-ui'].some(m=>matchMedia('(display-mode: '+m+')').matches);
/* before the title of an installed Oli, the browser writes “Oli - ” by itself */
const titleSong=()=>{document.title=!cur?'Oli':installed()?cur.t:cur.t+' – Oli'};matchMedia('(display-mode: browser)').addEventListener('change',titleSong);

/* ---- the title bar ---- After a click on the small arrow in it, the window keeps only its own buttons, and the top row of Oli stands beside them. --tl and --tr are what they take at the left and the right, and --th is how high they are */
const wco=IS_FILE?null:navigator.windowControlsOverlay;
function dressTitle(){const on=!!wco?.visible,s=document.documentElement.style;document.body.classList.toggle('titled',on);
  if(on){const r=wco.getTitlebarAreaRect();s.setProperty('--tl',r.left+'px');s.setProperty('--tr',Math.max(0,innerWidth-r.right)+'px');s.setProperty('--th',r.height+'px')}
  paintTitle();$('titleset').hidden=!wco||!on&&!installed();$('titleinfo').textContent=on?'It holds the top row of Oli. The small arrow beside the buttons of the window brings it back':'The small arrow in it, beside the buttons of the window, gives its place to the tabs and the search'}
wco?.addEventListener('geometrychange',()=>{dressTitle();if(wco.visible&&message.textContent.startsWith(TITLETIP))message.hidden=true});
/* the browser paints behind the buttons of the window with the theme colour, so that is the colour of the row: its own over that of the page */
const drop1=document.createElement('canvas');drop1.width=drop1.height=1;
function paintTitle(){const x=drop1.getContext('2d',{willReadFrequently:true});for(const e of[document.body,...document.body.classList.contains('titled')?[$('top')]:[]]){x.fillStyle=getComputedStyle(e).backgroundColor;x.fillRect(0,0,1,1)}
  const m=document.querySelector('meta[name=theme-color]');if(m)m.content='rgb('+[...x.getImageData(0,0,1,1).data].slice(0,3).join()+')'}
/* nobody finds that arrow, so it is told once */
const TITLETIP='The small arrow at the top of the window hides the title bar';
HD.onLibrary(()=>setTimeout(()=>{if(!wco||wco.visible||!installed()||setting('titletip'))return;setSetting('titletip',true);HD.say(TITLETIP+', and the tabs and the search move up there.',()=>{},'Good')},2000));

/* ---- what was made here stays ---- A browser may empty the storage of a page when the disk is full, unless it was asked not to. Some ask the user about it, so it waits until there is something to keep */
const MADE=['fav','rate','lists','smart','rules','marks','timed','presets'];let keptAsked=false;
const stays=async ask=>{try{return await navigator.storage.persisted()||!!ask&&await navigator.storage.persist()}catch(e){return null}};
const paintStays=async()=>{const s=IS_FILE||!navigator.storage?.persist?null:await stays();$('staysln').hidden=s===null;$('staysb').hidden=!!s;$('stays').textContent=s?'The browser keeps it until you delete it':'The browser may delete it when the disk is full'};
const askToKeep=async()=>{if(keptAsked||IS_FILE)return;keptAsked=true;await stays(true);paintStays()};
watchers.push(k=>{if(MADE.includes(k))askToKeep()});if(installed())askToKeep();
$('staysb').onclick=async()=>{if(!await stays(true))HD.say('The browser did not promise it. It does more often for an installed Oli. A copy in a file is always safe.');paintStays()};

/* ---- installing it ---- the browser says when it can. Its offer is good for one answer */
let offer=null;const paintInstall=()=>{$('instset').hidden=!offer;const c=$('instcard');if(c)c.hidden=!offer};
addEventListener('beforeinstallprompt',e=>{e.preventDefault();offer=e;paintInstall()});
addEventListener('appinstalled',()=>{offer=null;paintInstall();keptAsked=false;askToKeep()});
HD.install=async()=>{const o=offer;if(!o)return;offer=null;paintInstall();try{await o.prompt()}catch(e){HD.say('The browser did not open its window. '+e.message)}};
$('install').onclick=()=>HD.install();
const installCard=par=>{const c=el('section',null,par,'ccard');c.id='instcard';c.hidden=!offer;el('h2','Oli as an app',c);el('p','A window of its own, songs that open from the file manager, and Play and Next in the menu of its icon.',c,'m s');el('button','Install Oli',el('div',null,c,'row'),'btn').onclick=()=>HD.install()};

/* ---- new versions ---- HD.version is this one, and HD.build what it was built from, if it comes from an address. version.json beside the page tells what is there now. Nothing changes until the user says so.
   Player.html in a music folder needs no internet and never goes there by itself: only the button in Settings and in About asks the published Oli */
const SITE='https://nifraz.github.io/oli/',CODE='https://github.com/nifraz/oli/',metaOf=k=>document.querySelector('meta[name='+k+']')?.content||'';HD.version=metaOf('version');HD.build=metaOf('build');
const LOOKAGAIN=3600e3;let lookedAt=0,later='',ready_='',newer=false;
const versionAt=async base=>{const r=await fetch(base+'version.json',{cache:'no-store'});if(!r.ok)throw Error('HTTP '+r.status);const v=await r.json();if(!/^\d+(\.\d+){0,2}$/.test(v?.version))throw Error('Not a version');return v};
const isNewer=(a,b)=>{const p=a.split('.'),q=b.split('.');for(let i=0;i<3;i++){const d=(+p[i]||0)-(+q[i]||0);if(d)return d>0}return false};
/* the song goes on after it, where the browser allows sound without a click */
const restart=()=>{try{if(sounding())sessionStorage.setItem('hdplayer:go',1)}catch(e){}location.reload()};
/* by itself: at the start and every hour, unless the user turned it off */
const looksItself=()=>!!HD.build&&setting('verauto',true)!==false;
/* what the last look found, for the row in Settings and the one in About: '' is nothing yet. Their button looks, and opens the version that it found. It stays so after “Later” */
let found_='',outThere='';
const HOWNEW={looking:['Looking…','looking…'],ready:['A new version is ready. It opens where you are now','a new version is ready'],lost:['No connection to look with','no connection to look with'],newest:['This is the newest version','the newest']};
const paintVersion=()=>{const how=newer&&found_!=='looking'?'ready':found_,does=how==='ready'?'Restart':'Look for a new version',
    tell=(say,start,none,i)=>{say.textContent=start+(how==='out'?'Oli '+outThere+' is out: ':HOWNEW[how]?.[i]||none);if(how==='out'){const a=el('a','get it from GitHub',say);a.href=CODE+'releases';a.target='_blank';a.rel='noopener noreferrer'}},
    press=(b,t)=>{b.textContent=t;b.disabled=how==='looking';b.onclick=()=>newer?restart():lookNow()};
  tell($('verinfo'),'',HD.build?looksItself()?'It looks for a new version by itself, and tells you':'It looks only when you ask':'This page never goes online by itself. The button asks nifraz.github.io for the newest version',0);press($('verlook'),does);$('verauto').checked=looksItself();
  const d=$('verabout');if(!d)return;d.querySelector('.lamp')?.remove();if(['newest','ready','out'].includes(how)){const l=el('i',null,null,'lamp'+(how==='newest'?'':' no'));d.prepend(l)}
  tell(d.querySelector('span'),HD.version+(how?', ':''),'',1);press(d.querySelector('button'),how==='newest'?'Look again':does)};
/* the first line of About */
const versionLine=dl=>{el('dt','Version',dl);const d=el('dd',null,dl);d.id='verabout';el('span',null,d).setAttribute('role','status');el('button',null,d,'btn');paintVersion()};
/* gives the other version, null when this is the one that is there, and false without a connection */
HD.lookForVersion=async()=>{if(!HD.build)return null;lookedAt=Date.now();let v;try{v=await versionAt('')}catch(e){return false}
  newer=v.build!==HD.build;if(found_!=='looking')found_=!newer&&location.href.startsWith(SITE)?'newest':!newer&&found_==='out'?'out':'';paintVersion();if(!newer){ready_='';HD.notice('fresh');return null}
  if(v.build!==later&&v.build!==ready_){ready_=v.build;HD.notice('fresh',(v.version===HD.version?'A newer build of Oli ':'Oli '+v.version)+' is ready. It opens where you are now.',['Restart',restart],['Later',()=>{later=v.build;ready_=''}])}return v};
if(HD.build){const again=()=>{if(looksItself()&&!document.hidden&&Date.now()-lookedAt>LOOKAGAIN)HD.lookForVersion()};setTimeout(()=>looksItself()&&HD.lookForVersion(),3000);lookedAt=Date.now();document.addEventListener('visibilitychange',again);setInterval(again,LOOKAGAIN);
  $('verautoln').hidden=false;$('verauto').onchange=()=>{setSetting('verauto',$('verauto').checked);paintVersion();if(looksItself())HD.lookForVersion()}}
$('ver').textContent='Oli '+HD.version;paintVersion();
/* an Oli from another address than the published one may be the newest there, and still be old */
const lookNow=async()=>{found_='looking';later='';paintVersion();const here=await HD.lookForVersion();let now='newest';
  try{if(here===false)throw 0;if(!here&&!location.href.startsWith(SITE)){const v=await versionAt(SITE);if(isNewer(v.version,HD.version)){now='out';outThere=v.version}}}catch(e){now='lost'}
  found_=here?'':now;paintVersion()};
dressTitle();paintInstall();paintStays();
