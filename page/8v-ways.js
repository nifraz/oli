/* ---- ways through Oli ---- back to where you were, the last searches, and a cover in large */

/* ---- back and forward ---- each search, filter, album and tab is a step in the browser's own history, so that Alt+Left, the button of the mouse and that of the browser all work.
   A step is the tab, the panel where only one is shown, the list with its words and filters, and how far the big lists were scrolled ("tops"). While words are typed there is one step for all of them */
const TYPING=2500,tops={};let begun_=false,going=false,stepSoon=false,topsSoon;
const listed=o=>Object.fromEntries(Object.entries(o).map(([k,x])=>[k,[...x]])),here_=()=>{const q=HD.query;return{oli:1,tab:lay().name,pane:narrow.matches&&single||undefined,src:{kind:q.source.kind,name:q.source.name},words:q.words,pick:listed(q.pick),not:listed(q.not),both:Object.keys(q.both),sort:q.sort}};
const lineOf=p=>JSON.stringify([p.tab,p.src,p.pick,p.not,p.both||[]]),setStep=(p,more)=>{try{history[more?'pushState':'replaceState'](p,'')}catch(e){}};
function step(){if(!begun_||going||stepSoon)return;stepSoon=true;const left={...tops};
  /* one click can change the list and the tab, and is one step */
  queueMicrotask(()=>{stepSoon=false;const p=here_(),had=history.state?.oli?history.state:null,now=Date.now();if(!had)return setStep(p);const same=lineOf(p)===lineOf(had)&&(!p.pane||!had.pane||p.pane===had.pane);if(p.words!==had.words)p.typed=now;
    if(same&&(p.words===had.words||had.typed&&p.words&&now-had.typed<TYPING))return setStep({...had,...p,tops:left});clearTimeout(topsSoon);setStep({...had,tops:left});setStep(p,true);const al=p.pick.al;if(!same&&al?.length===1)recentAdd('al',al[0])})}
const topOf=k=>P[k]?.root?.querySelector(k==='home'?'#home':'.vs');
$('ws').addEventListener('scroll',e=>{const k=e.target.closest?.('.pane')?.dataset.k;if(!['songs','albums','home'].includes(k)||e.target!==topOf(k))return;tops[k]=e.target.scrollTop;clearTimeout(topsSoon);topsSoon=setTimeout(()=>{if(history.state?.oli)setStep({...history.state,tops:{...tops}})},200)},true);
function goTo(p){const q=HD.query,sets=o=>Object.fromEntries(Object.entries(o||{}).filter(([k,x])=>FILTERS[k]&&x.length).map(([k,x])=>[k,new Set(x)])),{kind,name}=p.src,there=kind==='library'||kind==='smart'&&(SMART[name]||CHECKS[name])||HD.store.get(kind==='rule'?'rules':'lists',[]).some(l=>l.name===name);
  for(const d of document.querySelectorAll('dialog[open]'))if(!/^(rule|dlg)$/.test(d.id))d.close();closeMenu();recentShut();
  const i=UI.layouts.findIndex(l=>l.name===p.tab&&visible(l));if(i>=0&&UI.layouts[i]!==lay())HD.ui.use(i);if(p.pane&&narrow.matches)HD.ui.show(p.pane);
  q.source=there?{kind,name}:{kind:'library'};if(q.source.kind==='library')delete q.source.name;q.pick=sets(p.pick);q.not=sets(p.not);q.both=bothOf(p.both);typed(p.words);sel.clear();forget();q.sort=q.source.kind==='library'?UI.sort:p.sort;requery();for(const k in p.tops||{}){const e=topOf(k);if(e)e.scrollTop=tops[k]=p.tops[k]}}
/* without a CloseWatcher (see backShuts) the browser has gone back already, so the step is made again */
const shutOver=()=>{const over=[...document.querySelectorAll('dialog[open]')].at(-1);if(!finger.matches||!over&&!$('menu')&&$('set').hidden&&!atop)return false;if($('menu'))closeMenu();else if(over)over.close();else if(!$('set').hidden)$('set').hidden=true;else filterShut();return true};
addEventListener('popstate',e=>{if(!e.state?.oli||!begun_)return;clearTimeout(topsSoon);if(shutOver())return setStep({...here_(),tops:{...tops}},true);going=true;try{goTo(e.state)}finally{going=false}});
const stepsBegin=()=>{begun_=true;setStep(here_())};

/* ---- the last searches and albums ---- under the search box while it is empty. Only in this browser */
const RECENT={q:6,al:4},recentOf=()=>{const r=HD.store.get('recent',{}),ok=k=>(Array.isArray(r?.[k])?r[k]:[]).filter(x=>typeof x==='string');return{q:ok('q'),al:ok('al')}};
/* a word that was only half typed goes when the whole one comes */
function recentAdd(k,x){const r=recentOf(),low=x.toLowerCase();r[k]=[x,...r[k].filter((y,i)=>y.toLowerCase()!==low&&!(k==='q'&&!i&&low.startsWith(y.toLowerCase())))].slice(0,RECENT[k]);HD.store.put('recent',r)}
let recentBox=null,wordsSoon;const recentShut=()=>{/* taking it away moves the focus, which asks for this again */const b=recentBox;recentBox=null;b?.remove()};
const wordsDone=()=>{clearTimeout(wordsSoon);const t=$('q').value.trim();if(t.length>1&&HD.view.length)recentAdd('q',t)};
function recentOpen(){recentShut();const r=recentOf(),als=r.al.map(p=>HD.albums.find(a=>a.p===p)).filter(Boolean),q=$('q');if(q.value||!r.q.length&&!als.length)return;const b=recentBox=el('div',null,document.body,'pop'),at=q.getBoundingClientRect();b.id='recent';b.setAttribute('role','group');b.setAttribute('aria-label','Your last searches and albums');
  const row=(f)=>{const x=el('button',null,b);x.onclick=()=>{recentShut();f()};return x};if(r.q.length)el('h3','Searches',b);for(const t of r.q){const x=row(()=>{HD.setWords(t);recentAdd('q',t);q.focus()});x.append(ic('find'));el('span',t,x,'cut')}
  if(als.length)el('h3','Albums',b);for(const a of als){const x=row(()=>HD.only('al',a.p));HD.cover(a,28,x);el('span',a.t+(a.y?' · '+a.y.slice(0,4):''),x,'cut')}const c=row(()=>{HD.store.put('recent',{});q.focus()});c.className='m';el('span','Forget these',c);
  b.style.left=Math.max(6,Math.min(at.left,innerWidth-b.offsetWidth-6))+'px';b.style.top=at.bottom+6+'px';b.style.minWidth=at.width+'px';
  /* the box keeps the keys, so a click beside it closes both */
  b.onpointerdown=e=>e.preventDefault();b.onkeydown=e=>{const all=[...b.querySelectorAll('button')],i=all.indexOf(document.activeElement),to={ArrowDown:all[(i+1)%all.length],ArrowUp:i?all[i-1]:q}[e.key];e.stopPropagation();if(e.key==='Escape'){recentShut();q.focus()}else if(to){e.preventDefault();to.focus()}}}
{const q=$('q'),away=e=>{if(e.relatedTarget!==q&&!recentBox?.contains(e.relatedTarget))recentShut()};q.addEventListener('focus',()=>{if(!recentBox)recentOpen()});q.addEventListener('click',()=>{if(!recentBox)recentOpen()});q.addEventListener('input',()=>{clearTimeout(wordsSoon);if(q.value){recentShut();wordsSoon=setTimeout(wordsDone,2000)}else recentOpen()});q.addEventListener('change',wordsDone);
  q.addEventListener('keydown',e=>{if(!recentBox)return;if(e.key==='ArrowDown'){e.preventDefault();recentBox.querySelector('button').focus()}else if(e.key==='Escape')recentShut()});document.addEventListener('focusout',e=>{if(recentBox&&(e.target===q||recentBox.contains(e.target)))away(e)});addEventListener('resize',recentShut)}

/* ---- a cover in large ---- it grows out of the small one that was clicked and goes back into it */
const bigCover=$('bigcover');let bigFrom=null;
/* makes a cover one that can be opened */
const hasCover=a=>!!a&&(!!a.v||!!a.c&&!a.noCover);
function opens(e,a){if(!hasCover(a))return;e.classList.add('opens');e.removeAttribute('aria-hidden');e.setAttribute('role','button');e.setAttribute('aria-label','The cover of '+a.t+', in large');e.tabIndex=0;e.onclick=v=>{if(v.detail<2)HD.showCover(a,e)};e.onkeydown=v=>{if(v.key!=='Enter'&&v.key!==' ')return;v.preventDefault();v.stopPropagation();HD.showCover(a,e)}}
/* from the place of the small one to that of the large one, or back */
const grows=back=>{const img=bigCover.querySelector('img'),a=bigFrom?.isConnected&&bigFrom.getBoundingClientRect(),b=img.getBoundingClientRect(),time={duration:240,easing:'cubic-bezier(.2,.7,.2,1)',fill:back?'forwards':'none'};if(lessMotion.matches||!b.width)return null;const way=back?'reverse':'normal';
  bigCover.animate([{opacity:0},{opacity:1}],{...time,direction:way,pseudoElement:'::backdrop'});bigCover.querySelector('p').animate([{opacity:0},{opacity:1}],{...time,direction:way});
  return img.animate([a&&a.width?{transform:'translate('+(a.left-b.left)+'px,'+(a.top-b.top)+'px) scale('+a.width/b.width+')'}:{opacity:0},{}],{...time,direction:way})};
HD.showCover=(a,from)=>{if(!hasCover(a)||bigCover.open)return;cardLeave();tipHush();const img=el('img');img.alt='Cover of '+a.t;bigCover.querySelector('img').replaceWith(img);if(a.v)sheetOf(a,img.style);img.onload=()=>img.style.background='';/* without the file the small one stays */const fail=()=>{if(!a.v){a.noCover=true;return bigCover.close()}img.alt='';img.removeAttribute('src')};img.onerror=fail;if(a.c&&!a.noCover)setCoverImg(img,a,fail);
  bigCover.querySelector('b').textContent=a.t;bigCover.querySelector('span').textContent=[a.y?.slice(0,4),list(a.by)].filter(Boolean).join(' · ');bigFrom=from;bigCover.showModal();grows(false)};
const coverShut=()=>{if(!bigCover.open||bigCover.going)return;const g=grows(true),end=()=>{bigCover.going=false;for(const a of bigCover.getAnimations({subtree:true}))a.cancel();bigCover.close()};if(!g)return end();bigCover.going=true;g.finished.then(end,end)};
bigCover.onclick=coverShut;bigCover.oncancel=e=>{e.preventDefault();coverShut()};
