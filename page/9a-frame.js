
/* ---- what Oli looked like ---- for the next start: page.html shows it until the songs are read. Only what will be the same then, so no songs in the panels and nothing that plays.
   The panels are those of the tab Oli will open on. While another one is on screen, what was remembered of it stays, as long as nothing about it changed (of) */
const opensOn=()=>{const i=setting('start','home')==='home'?UI.layouts.findIndex(l=>keysAll(l).includes('home')):-1;return UI.layouts[i]||lay()};
const copyOf=(e,f)=>{const c=e.cloneNode(true);f?.(c);return c.outerHTML};
/* the line of the song: a copy of a canvas would be empty */
const line=()=>{if(!$('line').classList.contains('on'))return[];const c=el('canvas'),i=el('img');waveInto(c,$('line'),$('seek').value/1000,true);i.id='wave';i.alt='';i.src=c.toDataURL();return[i]};
/* the shapes of what is in a panel, as grey places for it: a bar for each line of text and a box for each picture, where they are now. No words and no pictures, since they may be others then.
   Two lines of an SVG are all of it: many thin lines with round ends, and boxes */
const MOSTBONES=500;
function bones(pb){const b=pb.getBoundingClientRect(),W=Math.round(b.width),H=Math.round(b.height);if(!W||!H)return'';let text='',big='',boxes='',n=0;const o=[b.left+pb.clientLeft,b.top+pb.clientTop];
  /* a list shows only a part of its rows */
  const lists=new Map(),frame_=e=>{const l=e.closest('.vs')||pb;if(!lists.has(l))lists.set(l,l.getBoundingClientRect());return lists.get(l)};
  const seen=(e,r)=>{const v=frame_(e),y=r.top+Math.min(8,r.height/2);return r.width>3&&r.height>3&&r.bottom-4>v.top&&y<v.bottom&&r.right>v.left&&r.left<v.right&&e.checkVisibility({visibilityProperty:true,opacityProperty:true})},at=(r,k)=>Math.round(r[k]-o[k==='left'?0:1]);
  const w=document.createTreeWalker(pb,NodeFilter.SHOW_ELEMENT|NodeFilter.SHOW_TEXT,e=>e.nodeType===3?e.data.trim()?1:2:e.matches('svg,.abc,input,.st,.bars,.cov *,option')?2:1),range=document.createRange();
  while(n<MOSTBONES&&w.nextNode()){const e=w.currentNode,up=e.parentElement;
    if(e.nodeType===1){if(!e.matches('.cov,img,canvas,select'))continue;const r=e.getBoundingClientRect(),wide=Math.round(r.width-6);if(!seen(e,r)||wide<1)continue;n++;if(e.matches('select')){text+='M'+(at(r,'left')+12)+' '+Math.round(at(r,'top')+r.height/2)+'h'+Math.min(64,wide);continue}boxes+='M'+(at(r,'left')+3)+' '+(at(r,'top')+3)+'h'+wide+'v'+Math.round(r.height-6)+'h-'+wide+'z';continue}
    if(up.matches('.cov'))continue;range.selectNodeContents(e);const box=up.getBoundingClientRect();
    for(const r of range.getClientRects()){const long=Math.round(Math.min(r.right,box.right,b.right)-r.left-8);if(n>=MOSTBONES||long<2||!seen(up,r))continue;n++;const d='M'+(at(r,'left')+4)+' '+Math.round(at(r,'top')+r.height/2)+'h'+long;if(r.height>26)big+=d;else text+=d}}
  if(!n)return'';const line=(d,wide)=>d&&"<path d='"+d+"' stroke-width='"+wide+"'/>",svg="<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 "+W+' '+H+"' preserveAspectRatio='none' fill='none' stroke='#000' stroke-linecap='round' stroke-linejoin='round'>"+line(text,8)+line(big,14)+(boxes&&"<g opacity='.6'><path d='"+boxes+"' stroke-width='6' fill='#000'/></g>")+'</svg>';
  return'url("data:image/svg+xml,'+encodeURIComponent(svg)+'")'}
let forgotten=false;HD.forgetFrame=()=>{forgotten=true;try{localStorage.removeItem('hdplayer:frame')}catch(e){}};
function remember(){if(forgotten||!LIB||narrow.matches||tablet.matches)return;const r=document.documentElement,b=document.body,to=opensOn(),of=JSON.stringify([to,UI.layouts.filter(visible).map(l=>l.name),pane_,setting('skin')]),had=HD.store.get('frame'),here=lay()===to&&!large;
  const top=copyOf($('top'),c=>{c.querySelector('#savesearch').hidden=true;const at=UI.layouts.filter(visible).indexOf(to);c.querySelectorAll('.tab').forEach((t,i)=>t.setAttribute('aria-selected',i===at))});
  const now=[...$('ws').querySelectorAll('.pb')],ws=here?copyOf($('ws'),c=>{c.querySelectorAll('.tools').forEach(p=>p.replaceChildren());c.querySelectorAll('.pb').forEach((p,i)=>{p.replaceChildren();const m=bones(now[i]);if(m)el('div',null,p,'bones').style.maskImage=m})}):had?.of===of&&typeof had.ws==='string'?had.ws:'<main id="ws"></main>';
  const bar=copyOf($('bar'),c=>{c.querySelectorAll('.bars,.quiet_').forEach(x=>x.remove());c.querySelector('#wave').replaceWith(...line());c.querySelector('#line').classList.remove('wind');c.querySelector('#pp').replaceChildren(ic('play'))});
  try{localStorage.setItem('hdplayer:frame',JSON.stringify({v:1,at:location.pathname,w:innerWidth,css:r.style.cssText,cls:r.className,theme:r.dataset.theme,shape:r.dataset.shape,prog:r.dataset.prog,
    body:[...b.classList].filter(c=>!/^(sounding|moving)$/.test(c)).join(' '),bodycss:b.style.cssText,top,ws,bar,light:$('light').children.length?copyOf($('light')):'',of}))}catch(e){}}
let rememberSoon;const rememberIt=()=>{clearTimeout(rememberSoon);rememberSoon=setTimeout(()=>requestIdleCallback(remember,{timeout:1000}),500)};HD.on('layout',rememberIt);HD.on('song',rememberIt);rememberIt();
/* a page that is left or closed is hidden first */
document.addEventListener('visibilitychange',()=>{if(document.hidden)remember()});
BOOTED();
if(window.UNSAVED)HD.say('This browser does not give Oli what it saved, and what you change now will be lost.',()=>location.reload(),'Open again');
