
/* ---- what Oli looked like ---- for the next start: page.html shows it until the songs are read. Only what will be the same then, so no songs in the panels and nothing that plays.
   The panels are those of the tab Oli will open on. While another one is on screen, what was remembered of it stays, as long as nothing about it changed (of) */
const opensOn=()=>{const i=setting('start','home')==='home'?UI.layouts.findIndex(l=>keysAll(l).includes('home')):-1;return UI.layouts[i]||lay()};
const copyOf=(e,f)=>{const c=e.cloneNode(true);f?.(c);return c.outerHTML};
/* the line of the song: a copy of a canvas would be empty */
const line=()=>{if(!$('line').classList.contains('on'))return[];const c=el('canvas'),i=el('img');waveInto(c,$('line'),$('seek').value/1000,true);i.id='wave';i.alt='';i.src=c.toDataURL();return[i]};
function remember(){if(!LIB||narrow.matches)return;const r=document.documentElement,b=document.body,to=opensOn(),of=JSON.stringify([to,UI.layouts.filter(visible).map(l=>l.name),pane_,setting('skin')]),had=HD.store.get('frame'),here=lay()===to&&!large;
  const top=copyOf($('top'),c=>{c.querySelector('#savesearch').hidden=true;const at=UI.layouts.filter(visible).indexOf(to);c.querySelectorAll('.tab').forEach((t,i)=>t.setAttribute('aria-selected',i===at))});
  const ws=here?copyOf($('ws'),c=>c.querySelectorAll('.pb,.tools').forEach(p=>p.replaceChildren())):had?.of===of&&typeof had.ws==='string'?had.ws:'<main id="ws"></main>';
  const bar=copyOf($('bar'),c=>{c.querySelectorAll('.bars').forEach(x=>x.remove());c.querySelector('#wave').replaceWith(...line());c.querySelector('#line').classList.remove('wind');c.querySelector('#pp').replaceChildren(ic('play'))});
  try{localStorage.setItem('hdplayer:frame',JSON.stringify({v:1,at:location.pathname,w:innerWidth,css:r.style.cssText,cls:r.className,theme:r.dataset.theme,shape:r.dataset.shape,prog:r.dataset.prog,
    body:[...b.classList].filter(c=>!/^(sounding|moving)$/.test(c)).join(' '),bodycss:b.style.cssText,top,ws,bar,light:$('light').children.length?copyOf($('light')):'',of}))}catch(e){}}
let rememberSoon;const rememberIt=()=>{clearTimeout(rememberSoon);rememberSoon=setTimeout(remember,500)};HD.on('layout',rememberIt);HD.on('song',rememberIt);rememberIt();
/* a page that is left or closed is hidden first */
document.addEventListener('visibilitychange',()=>{if(document.hidden)remember()});
BOOTED();
