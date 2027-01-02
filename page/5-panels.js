/* the Back of a phone first closes what lies over the page. Windows do that by themselves; for the rest Chrome asks a CloseWatcher. Without one, 8v-ways.js sees to it */
const backShuts=shut=>{if(!finger.matches||!window.CloseWatcher)return null;const w=new CloseWatcher();w.onclose=shut;return w};
/* ---- menus ---- items are {t: text, f: what it does, on: ticked, i: icon, key: the key that does the same, sub: more items, or a function that gives them, pic: makes a small picture}, or null for a line.
   {head: text} is a title, {strip: [[icon, word, whole name, what it does]]} a row of big buttons, and {stars: songs} a row with their rating and the heart */
HD.menu=(x,y,items,from)=>{closeMenu();const m=fillMenu('menu',items);m.from=from;m.watch=backShuts(closeMenu);from?.setAttribute('aria-expanded',true);
  m.style.left=Math.max(4,Math.min(x,innerWidth-m.offsetWidth-6))+'px';m.style.top=Math.max(4,Math.min(y,innerHeight-m.offsetHeight-6))+'px';m.querySelector('button')?.focus({preventScroll:true})};
let subSoon;
/* in the window of the song that plays (msheet) a menu is part of it, or it would be behind it */
function fillMenu(id,items){const m=el('div',null,$('msheet').open?$('msheet'):document.body,'pop');m.id=id;m.setAttribute('role','menu');const done=f=>()=>{closeMenu();f()};
  const button=(par,label)=>{const b=el('button',null,par);b.setAttribute('role','menuitem');b.tabIndex=-1;if(label)b.setAttribute('aria-label',label);b.onpointerenter=e=>{if(e.pointerType==='touch')return;b.focus({preventScroll:true});clearTimeout(subSoon);const open=$('submenu');
      if(id==='menu'){if(b.sub){if(open?.from!==b)subSoon=setTimeout(()=>openSub(b),open?200:120)}else if(open)subSoon=setTimeout(closeSub,250)}};return b};
  for(const i of items){if(!i){if(m.lastChild&&m.lastChild.tagName!=='HR')el('hr',null,m);continue}
    if(i.head){el('div',i.head,m,'mh m cut');continue}
    if(i.strip){const r=el('div',null,m,'strip');for(const[n,word,name,f]of i.strip){const b=button(r,name);b.append(ic(n));el('span',word,b);b.onclick=done(f)}continue}
    if(i.stars){starRow(m,i.stars,button);continue}
    const b=button(m);if('on'in i)el('span',i.on?'✓':'',b,'k');if(i.i)b.append(ic(i.i));if(i.pic)b.append(i.pic());el('span',i.t,b,'cut');if(i.key)b.dataset.key=i.key;
    if(i.sub){b.sub=i.sub;b.setAttribute('aria-haspopup','menu');b.setAttribute('aria-expanded',false);b.append(ic('right'));b.lastChild.classList.add('leads_');b.onclick=e=>openSub(b,!e.detail)}else b.onclick=done(i.f)}
  if(m.lastChild?.tagName==='HR')m.lastChild.remove();m.onpointerleave=()=>{if(!$('submenu'))clearTimeout(subSoon)};return m}
/* the menu stays open, so that a song can get both stars and the heart */
function starRow(m,ss,button){const r=el('div',null,m,'starsr'),same=()=>ss.every(s=>(rate[s.i]||0)===(rate[ss[0].i]||0))?rate[ss[0].i]||0:0,all=[];
  const show=n=>all.forEach((b,k)=>{b.textContent=k<n?'★':'☆';b.classList.toggle('y',k<n)}),paint=()=>{const n=same(),loved=ss.every(s=>fav.has(s.i));show(n);clear.style.visibility=ss.some(s=>rate[s.i])?'':'hidden';h.setAttribute('aria-pressed',loved);h.setAttribute('aria-label',loved?'Remove from favourites':'Add to favourites')};
  for(let n=1;n<6;n++){const b=button(r,many(n,'star')),enter=b.onpointerenter;b.onpointerenter=e=>{enter(e);show(n)};b.onclick=()=>{HD.rate(ss,same()===n?0:n);paint()};all.push(b)}
  const clear=button(r,'Clear rating');clear.className='cl';clear.append(ic('x'));clear.onclick=()=>{HD.rate(ss,0);paint();all[0].focus()};const h=button(r,'');h.className='hrt';h.append(ic('heart'));h.onclick=()=>{HD.love(ss,!ss.every(s=>fav.has(s.i)));paint()};
  r.onpointerleave=()=>show(same());paint()}
function openSub(b,focus){closeSub();const m=fillMenu('submenu',typeof b.sub==='function'?b.sub():b.sub),r=b.getBoundingClientRect(),w=m.offsetWidth;m.from=b;b.setAttribute('aria-expanded',true);
  m.style.left=(r.right+w+8<=innerWidth?r.right+3:r.left-w-3>=4?r.left-w-3:Math.max(4,innerWidth-w-6))+'px';m.style.top=Math.max(4,Math.min(r.top-5,innerHeight-m.offsetHeight-6))+'px';m.addEventListener('pointerenter',()=>clearTimeout(subSoon));if(focus)m.querySelector('button')?.focus({preventScroll:true})}
function closeSub(focus){clearTimeout(subSoon);const m=$('submenu');if(!m)return;m.remove();m.from.setAttribute('aria-expanded',false);if(focus===true)m.from.focus({preventScroll:true})}
function closeMenu(){const m=$('menu');closeSub();if(!m)return;m.remove();m.watch?.destroy();m.from?.setAttribute('aria-expanded',false);m.from?.focus?.({preventScroll:true})}
/* under a button. A second click on the button closes it */
const menuUnder=(b,items)=>{if(b.shut){b.shut=false;return}const r=b.getBoundingClientRect(),h=innerHeight-r.bottom;HD.menu(r.left,r.bottom+3,items,b);const m=$('menu');if(m.offsetHeight+8>h&&r.top>h)m.style.top=Math.max(4,r.top-m.offsetHeight-3)+'px'};
addEventListener('pointerdown',e=>{const m=$('menu');if(m&&!m.contains(e.target)&&!$('submenu')?.contains(e.target)){const b=m.from;closeMenu();if(b?.contains(e.target)){b.shut=true;setTimeout(()=>b.shut=false,500)}}},true);
/* up and down go from row to row, left and right inside a row, and into a submenu and out of it */
addEventListener('keydown',e=>{const m=$('menu');if(!m){if(e.key!=='Escape'||document.querySelector('dialog[open]'))return;
      /* first what lies over the panels, then the panel that is enlarged */
      if(!$('set').hidden)$('set').hidden=true;else if(atop&&!fly&&!/^(INPUT|SELECT)$/.test(e.target.tagName)){filterShut();e.preventDefault()}else if(large&&!fly&&!$('looks')&&!$('plook')&&!document.fullscreenElement&&e.target.tagName!=='INPUT'){HD.ui.big(null);e.preventDefault()}return}
  const on=document.activeElement,s=$('submenu'),box=s?.contains(on)?s:m,stops=[...box.children].filter(x=>x.querySelector('button')||x.tagName==='BUTTON'),at=stops.findIndex(x=>x.contains(on)),row=on&&box.contains(on)&&on.parentNode!==box?[...on.parentNode.querySelectorAll('button')].filter(b=>b.style.visibility!=='hidden'):null;
  const go={ArrowDown:at+1,ArrowUp:at<0?-1:at-1,Home:0,End:-1}[e.key];
  if(go!=null){const to=stops.at(go%stops.length);(to?.tagName==='BUTTON'?to:to?.querySelector('button'))?.focus()}
  else if(e.key==='ArrowRight'){if(row)row[(row.indexOf(on)+1)%row.length].focus();else if(on?.sub)openSub(on,true)}
  else if(e.key==='ArrowLeft'){if(row)row.at(row.indexOf(on)-1).focus();else if(box===s)closeSub(true)}
  else if(e.key==='Escape'||e.key==='Tab')closeMenu();else return;e.preventDefault();e.stopPropagation()},true);

/* ---- a list that only holds the rows on screen ---- */
/* with "same", which names the thing in a row, rows that get another place glide there, and new ones fade in */
HD.rows=(box,height,draw,same)=>{const sc=el('div',null,box,'vs'),inner=el('div',null,sc,'vl'),drawn=new Map();let items=[],h=height();
  const paint=()=>{const from=Math.max(0,Math.floor(sc.scrollTop/h)-8),to=Math.min(items.length,Math.ceil((sc.scrollTop+sc.clientHeight)/h)+8);
    for(const[i,e]of drawn)if(i<from||i>=to){e.remove();drawn.delete(i)}
    let next=null;for(let i=to-1;i>=from;i--){let e=drawn.get(i);if(!e){e=draw(items[i],i);e.style.top=i*h+'px';e.style.height=h+'px';drawn.set(i,e)}if(e.parentNode!==inner)inner.insertBefore(e,next);next=e}};
  sc.onscroll=paint;new ResizeObserver(paint).observe(sc);
  return{sc,top:()=>Math.round(sc.scrollTop/h),go(i){sc.scrollTop=i*h;paint()},each(f){for(const[i,e]of drawn)f(e,items[i],i)},row:i=>drawn.get(i),redraw(){this.set(items,true)},
    /* a focused button stays focused, also when its row is drawn again */
    set(list,stay){const y=stay?sc.scrollTop:0,on=document.activeElement,had=stay&&inner.contains(on)&&[...drawn].find(([,e])=>e.contains(on)),nth=had?[...had[1].querySelectorAll('button')].indexOf(on):-1,old=items,were=stay&&same&&!lessMotion.matches&&old.length&&list.length&&same(list[0])!=null&&h===height();items=list;h=height();drawn.clear();inner.replaceChildren();inner.style.height=items.length*h+'px';sc.scrollTop=y;paint();if(were&&[...drawn].some(([i])=>!old[i]||same(old[i])!==same(list[i]))){const at=new Map(old.map((x,i)=>[same(x),i]));for(const[i,e]of drawn){const was=at.get(same(list[i])),by=was==null?null:(was-i)*h;if(by==null||Math.abs(by)>sc.clientHeight*1.2)fadeIn(e,200);else if(by)e.animate([{transform:'translateY('+by+'px)',offset:0}],{duration:200,easing:'ease-out'})}}if(nth>=0)drawn.get(had[0])?.querySelectorAll('button')[nth]?.focus({preventScroll:true})},
    show(i,middle){const y=i*h,H=sc.clientHeight;if(y<sc.scrollTop||y+h>sc.scrollTop+H)sc.scrollTop=middle?y-H/2:y<sc.scrollTop?y:y+h-H;paint()}}};

/* ---- what is remembered about the screen ---- */
const KINDS=['home','filter','songs','albums','lists','queue','details','lyrics','spectrum','meters','eq','stats'];
const col=(w,...p)=>({w,p:p.map(([k,h])=>({k,h}))});
const standard=()=>[{name:'Home',cols:[col(100,['home',1])]},{name:'Library',cols:[col(17,['filter',1]),col(55,['songs',1]),col(28,['queue',50],['details',50])]},
  {name:'Albums',cols:[col(16,['filter',1]),col(54,['albums',62],['songs',38]),col(30,['details',60],['queue',40])]},
  {name:'Now playing',cols:[col(34,['details',1]),col(38,['lyrics',60],['spectrum',40]),col(28,['queue',1])]},
  {name:'Sound',cols:[col(62,['spectrum',55],['eq',45]),col(38,['queue',50],['details',50])]}];
const some=(x,ok)=>Array.isArray(x)&&x.length>0&&x.every(ok),share=n=>Number.isFinite(n)&&n>0;
const goodLayout=l=>!!l&&typeof l.name==='string'&&some(l.cols,c=>!!c&&share(c.w)&&some(c.p,p=>!!p&&share(p.h)&&KINDS.includes(p.k)))&&(ks=>new Set(ks).size===ks.length)(l.cols.flatMap(c=>c.p.map(p=>p.k)));
const goodUI=u=>!!u&&typeof u==='object'&&some(u.layouts,goodLayout);
const strings=(x,start)=>some(x,k=>typeof k==='string')?[...new Set(x)]:start;
/* The preview page keeps its own layouts: the page in use may not know a new panel, and would then drop them all */
const UIKEY=/-preview\.html$/i.test(location.pathname)?'ui-preview':'ui';
let UI;function readUI(fresh){const u=fresh?null:HD.store.get(UIKEY)??HD.store.get('ui'),ok=goodUI(u);UI={homed:true,cur:setting('start','home')==='home'?0:1,layouts:standard(),facets:['c','dec'],cols:[['al',22],['t',25],['a',24],['c',16],['y',6],['d',6],['r',10],['h',4]],two:[['t',30],['al',20]],sort:['al',1],tile:130};
  if(ok){UI.layouts=u.layouts;UI.cur=u.cur;UI.facets=strings(u.facets,UI.facets);if(some(u.cols,c=>some(c,()=>true)&&typeof c[0]==='string'&&share(c[1])))UI.cols=u.cols;if(some(u.sort,()=>true)&&typeof u.sort[0]==='string')UI.sort=[u.sort[0],u.sort[1]<0?-1:1];if(share(u.tile))UI.tile=u.tile;if(Array.isArray(u.two)&&u.two.length===2&&u.two.every((c,i)=>c?.[0]===UI.two[i][0]&&share(c[1])))UI.two=u.two;if(typeof u.facet==='string')UI.facet=u.facet;UI.albums=u.albums;
    /* layouts from before there was a Home get it once */
    if(!u.homed){UI.layouts=[{...standard()[0],name:free('Home',u.layouts)},...u.layouts];UI.cur=(u.layouts[u.cur]?u.cur:0)+1}}
  for(const k of['tall','wide','by'])UI[k]=ok&&u[k]&&typeof u[k]==='object'?u[k]:{}}
readUI();
let uiTimer;const flushUI=()=>{if(!uiTimer)return;clearTimeout(uiTimer);uiTimer=null;HD.store.put(UIKEY,UI);HD.lookChanged?.()},saveUI=()=>{clearTimeout(uiTimer);uiTimer=setTimeout(flushUI,150)};addEventListener('pagehide',flushUI);

/* ---- panels ---- build(body, tools, heading) gives {paint()}. It runs when the panel is first shown */
/* a phone is a small screen under a finger, upright or sideways (the same words are in style.css). It is narrow too, however wide it is sideways: one panel at a time.
   A tablet is a larger one: the songs and one panel beside them. "finger" is either */
const P={},phone=matchMedia('(pointer:coarse) and (max-width:680px),(pointer:coarse) and (max-height:500px)'),finger=matchMedia('(pointer:coarse) and (max-width:1400px),(pointer:coarse) and (max-height:500px)'),tablet={get matches(){return finger.matches&&!phone.matches}},
  narrow=matchMedia('(max-width:680px),(max-width:819.98px) and (pointer:fine),(max-width:819.98px) and (pointer:none),(pointer:coarse) and (max-height:500px)');let single=null;
HD.panel=(key,title,build)=>{P[key]={key,title,build}};
function made(k){const p=P[k];if(p.root)return p;const r=p.root=el('section',null,null,'pane'),h=p.head=el('header',null,r);r.dataset.k=k;r.setAttribute('aria-label',p.title);const name=p.name=el('h2',p.title,h),tools=p.tools=el('div',null,h,'tools');
  p.big=el('button',null,h,'ic grow');p.big.onclick=()=>HD.ui.big(k);const b=p.more=put(el('button',null,h,'ic more'),'dots',p.title+' panel: look, move or hide');b.onclick=()=>menuUnder(b,panelMenu(k));p.open=el('button',null,h,'ic open_');p.open.onclick=()=>HD.ui.fold(k,false);paneHandle(h,k);
  p.body=el('div',null,r,'pb');Object.assign(p,p.build(p.body,tools,name));return p}
/* what a panel is moved, folded and right-clicked by: its heading, or in Filter the first line of a list */
function paneHandle(h,k){h.handle=true;dragPane(h,k);const free=e=>!e.target.closest('button,input,select');h.oncontextmenu=e=>{if(!free(e))return;e.preventDefault();HD.menu(e.clientX,e.clientY,panelMenu(k),P[k].more)};
  /* a click on a folded one opens it, and the second click of a double one must not fold it again */
  h.onclick=e=>{if(P[k].root.classList.contains('fold')&&free(e)&&Date.now()-(h.moved||0)>400){HD.ui.fold(k,false);P[k].opened=Date.now()}};h.ondblclick=e=>{if(!free(e)||pane_.lock||narrow.matches||tablet.matches||large||Date.now()-(P[k].opened||0)<700)return;HD.ui.fold(k,!P[k].root.classList.contains('fold'))}}
const lay=()=>UI.layouts[UI.cur],keys=l=>l.cols.flatMap(c=>c.p.map(p=>p.k)).filter(k=>P[k]),visible=l=>!!P.eq||!keysAll(l).includes('eq'),keysAll=l=>l.cols.flatMap(c=>c.p.map(p=>p.k));
const spot=(k,cols=lay().cols)=>{for(let i=0;i<cols.length;i++){const j=cols[i].p.findIndex(p=>p.k===k);if(j>=0)return[i,j]}return null};
const pull=k=>{const c=lay().cols,[i,j]=spot(k);c[i].p.splice(j,1);if(!c[i].p.length)c.splice(i,1)},mean=(l,f)=>l.length?l.reduce((n,x)=>n+x[f],0)/l.length:1;
const inLayout=k=>keys(lay()).includes(k);
/* ---- what is on screen now ---- one panel can be enlarged over all for a while, only the middle column can be left (m), a panel can be folded to its heading (f), and the panels of a column can be tabs in one place (t, with the one in front in f).
   "drawn" are the panels that show what is in them, "folded" those with only a heading */
let large=null,drawn=new Set(),folded=new Set();
/* the panel that is inside Now playing on a phone (msheet). Its place on the page stays empty meanwhile */
let lent=null;
const sideBySide=()=>lay().cols.map(c=>({c,ps:c.p.filter(p=>P[p.k])})).filter(x=>x.ps.length),columnOf=k=>sideBySide().find(x=>x.ps.some(p=>p.k===k));
const middle=all=>all.reduce((p,q)=>q.c.w>p.c.w?q:p),inTabs=x=>!!x.c.t&&x.ps.length>1,inFront=x=>x.ps.find(p=>p.k===x.c.f)||x.ps[0];
/* the columns that are there, each with the panels it shows. One panel at least is open */
const inSight=()=>{let all=sideBySide();if(lay().m&&all.length>1)all=[middle(all)];for(const x of all)x.in=inTabs(x)?[inFront(x)]:x.ps;if(all.length&&!all.some(x=>x.in.some(p=>!p.f)))delete middle(all).in[0].f;return all};
/* unfolds it, brings it to the front of its tabs and its column back */
const reveal=k=>{if(large!==k)large=null;const x=columnOf(k);if(!x)return;if(lay().m&&sideBySide().length>1&&middle(sideBySide()).c!==x.c)delete lay().m;if(inTabs(x)){x.c.f=k;for(const p of x.ps)delete p.f}else delete x.ps.find(p=>p.k===k).f};
/* ---- a tablet ---- shows the widest column of the tab, and beside it one of the other panels with tabs to change it. Filter lies on top of them (atop). aside_ has the one that was chosen in each tab, or false when it was put away. None of this is saved, so the tab is as it was with a mouse */
const aside_=new WeakMap(),ASIDE=['queue','details','lyrics'];let atop=null;
const onTablet=()=>{const all=sideBySide(),but=x=>x.ps.filter(p=>p.k!=='filter'),has=all.filter(x=>but(x).length),x=middle(has.length?has:all),ps=has.length?but(x):x.ps,own=ps.map(p=>p.k),want=aside_.get(lay()),rest=has.flatMap(but).map(p=>p.k).filter(k=>!own.includes(k));
  const tabs=rest.length||want?[...new Set([...rest,...ASIDE,...want?[want]:[]])].filter(k=>P[k]&&!own.includes(k)):[];return{main:{c:x.c,ps},own,tabs,front:want===false?null:tabs.includes(want)?want:tabs[0]}};
const filterShut=()=>{if(!atop)return;atop.watch?.destroy();atop=null;layout(false)};
/* the panels that go well together as tabs at a side */
const TOOLPANELS=['spectrum','meters','eq'],SIDEPANELS=['queue','details','lyrics','spectrum','meters','eq','stats'],sideCols=()=>UI.layouts.flatMap(l=>l.cols).filter(c=>c.p.every(p=>SIDEPANELS.includes(p.k)));
HD.ui={
  grid:()=>lay().cols.map(c=>c.p.map(p=>p.k).filter(k=>P[k])).filter(c=>c.length),
  /* on screen now. In a narrow window that is one panel only */
  shown:k=>!!P[k]&&(k===lent||(tablet.matches||inLayout(k))&&drawn.has(k)),
  place(k,near,side){if(k===near||!P[k]||!spot(near))return;if(spot(k))pull(k);const c=lay().cols,[i,j]=spot(near);
    if(side==='left'||side==='right')c.splice(i+(side==='right'?1:0),0,{w:mean(c,'w')*.8,p:[{k,h:1}]});else{c[i].p.splice(j+(side==='down'?1:0),0,{k,h:mean(c[i].p,'h')});if(c[i].t)c[i].f=k}layout()},
  shift(k,dx,dy){const c=lay().cols,at=spot(k);if(!at)return;const[i,j]=at,here=c[i].p;
    if(dy){if(!here[j+dy])return;[here[j],here[j+dy]]=[here[j+dy],here[j]]}
    else{const to=c[i+dx];if(here.length===1){if(!to)return;[c[i],c[i+dx]]=[to,c[i]]}else{here.splice(j,1);if(to)to.p.push({k,h:mean(to.p,'h')});else c.splice(dx<0?0:c.length,0,{w:mean(c,'w')*.8,p:[{k,h:1}]})}}layout()},
  show(k){if(lent&&!$('msheet').open)lend(null);if(!P[k]||HD.ui.shown(k))return;if(tablet.matches){if(k==='filter')atop={watch:backShuts(filterShut)};else if(onTablet().own.includes(k)){reveal(k);saveUI()}else aside_.set(lay(),k);return layout(false)}single=k;if(!inLayout(k)){if(spot(k))pull(k);const c=lay().cols,l=c[c.length-1];l.p.push({k,h:mean(l.p,'h')})}reveal(k);layout();if(narrow.matches)step()},
  hide(k){if(tablet.matches){if(k==='filter')filterShut();else if(onTablet().front===k){aside_.set(lay(),false);layout(false)}return}if(!inLayout(k))return;if(keys(lay()).length===1)return HD.say('The last panel has to stay.');pull(k);if(single===k)single=null;if(large===k)large=null;layout()},
  /* only its heading stays. A column in which all are folded becomes a narrow strip */
  fold(k,yes){const x=columnOf(k);if(!x||narrow.matches||tablet.matches)return;if(yes&&!inSight().some(y=>y.in.some(p=>!p.f&&p.k!==k&&!(y.c===x.c&&inTabs(x)))))return HD.say('One panel has to stay open.');for(const p of inTabs(x)?x.ps:x.ps.filter(p=>p.k===k))if(yes)p.f=true;else delete p.f;if(yes&&large===k)large=null;layout()},
  big(k){if(narrow.matches||tablet.matches)return;large=large===k||!P[k]||!inLayout(k)?null:k;if(large)reveal(k);layout()},
  middle(){const l=lay();if(tablet.matches){const{tabs,front}=onTablet();if(!tabs.length)return HD.say('This tab has only one column.');aside_.set(l,front?false:tabs[0]);return layout(false)}if(narrow.matches||sideBySide().length<2)return HD.say('This tab has only one column.');large=null;if(l.m)delete l.m;else l.m=true;layout()},
  tabbed(k,yes){const x=columnOf(k);if(!x)return;if(yes){x.c.t=true;x.c.f=k}else{delete x.c.t;delete x.c.f}for(const p of x.ps)delete p.f;layout()},
  /* all columns at a side, in every tab */
  sides(yes){for(const c of sideCols())if(yes)c.t=true;else{delete c.t;delete c.f}layout()},
  ready(name){const r=READY().find(r=>r[0]===name);if(!r)return;UI.layouts.push({name:free(name,UI.layouts),cols:r[1]});HD.ui.use(UI.layouts.length-1)},
  toggle(k){if(!HD.ui.shown(k))HD.ui.show(k);else if(narrow.matches){single=null;layout(false);step()}else HD.ui.hide(k)},
  use(i){if(!UI.layouts[i])return;UI.cur=i;single=large=null;tabs();layout();flushUI();step()},
  add(name){UI.layouts.push({name,cols:structuredClone(lay().cols)});HD.ui.use(UI.layouts.length-1)},
  rename(i,name){UI.layouts[i].name=name;tabs();saveUI()},
  remove(i){const l=UI.layouts;if(!l[i])return;if(l.filter(visible).length<2)return HD.say('One layout has to stay.');const old=structuredClone(l),was=UI.cur;l.splice(i,1);if(UI.cur>i||UI.cur>=l.length)UI.cur--;tabs();layout();HD.say('Deleted the layout '+old[i].name+'.',()=>{UI.layouts=old;HD.ui.use(was)})},
  /* start again from what is saved */
  reload(){readUI();rebuild()},
  /* one layout by its number, or everything */
  reset(i){flushUI();const old=structuredClone(UI),s=standard();if(i==null){HD.store.put(UIKEY,null);readUI(true)}else{const l=s.find(l=>l.name===UI.layouts[i].name);if(!l)return;UI.layouts[i]=l}rebuild();saveUI();HD.say(i==null?'Layouts and columns are back as they were at first.':'The layout is back as it was at first.',()=>{UI=old;rebuild();saveUI()})}};
function rebuild(){lent=null;for(const k in P){P[k].root?.remove();delete P[k].root}large=null;if(HD.query.source.kind==='library')HD.query.sort=UI.sort;seen=null;tabs();layout(false)}
/* gives a panel to Now playing, which puts it in its place when it hears of it (9-start), or takes the last one back (null) */
function lend(k){const was=lent;if(k===was)return;if(was)P[was].root.remove();lent=k;if(k){shaped(k);drawn.delete(k)}
  if(was&&was===single&&narrow.matches)layout(false);else tell('layout');if(k){HD.refresh(k);if(k==='queue')queueList.L.show(pos,true);if(k==='lyrics'){lit?.e.classList.remove('on');lit=null;paintLine()}}}
/* the first layout with this panel, if it isn't on screen */
function need(k){lend(null);$('msheet').close();if(HD.ui.shown(k))return;if(inLayout(k)||tablet.matches&&(k==='filter'||SIDEPANELS.includes(k)))return HD.ui.show(k);const i=UI.layouts.findIndex(l=>visible(l)&&keys(l).includes(k));if(i>=0&&UI.layouts[i]!==lay()){HD.ui.use(i);HD.ui.show(k)}else HD.ui.show(k)}
function panelMenu(k){const hide={t:'Hide',i:'x',f:()=>HD.ui.hide(k)},look=[...P[k].extras?.()||[],...paneSheet.has(k)?[{t:'Look of this panel…',i:'gear',f:()=>paneSheet(k)}]:[]];if(finger.matches)return[...P[k].onPhone?.()||[],...look];if(narrow.matches)return[...look,hide];const c=lay().cols,[i]=spot(k),x=columnOf(k),shut=folded.has(k),go=(dx,dy)=>()=>{HD.ui.shift(k,dx,dy);P[k].root?.querySelector('.more').focus()};
  const join=c[i].p.length>1?[]:[c[i-1],c[i+1]].flatMap(to=>{const last=to?.p.findLast(p=>P[p.k]);return last?[{t:'Put below '+P[last.k].title,i:'panels',f:()=>HD.ui.place(k,last.k,'down')}]:[]});
  return[...look,...large===k?[]:[{t:shut?'Unfold':'Fold',i:shut?'down':'up',f:()=>HD.ui.fold(k,!shut)}],...large===k||keys(lay()).length>1?[{t:large===k?'Back to its size':'Enlarge for now',i:large===k?'shrink':'grow',f:()=>HD.ui.big(k)}]:[],...x.ps.length>1?[{t:inTabs(x)?'Under each other again':'Tabs in one place',i:'queues',f:()=>HD.ui.tabbed(k,!inTabs(x))}]:[],null,
    {t:'Move left',i:'left',f:go(-1,0)},{t:'Move right',i:'right',f:go(1,0)},{t:'Move up',i:'up',f:go(0,-1)},{t:'Move down',i:'down',f:go(0,1)},...join,null,hide]}
/* drag a panel by its title */
const sideOf=(e,r)=>{const b=r.getBoundingClientRect(),x=(e.clientX-b.left)/b.width,y=(e.clientY-b.top)/b.height;return x<.2?'left':x>.8?'right':y<.5?'up':'down'};
function zone(r,w){let d=$('drop');if(!r){d?.remove();return}const b=r.getBoundingClientRect(),side=w==='left'||w==='right';if(!d){d=el('div',null,document.body);d.id='drop'}Object.assign(d.style,{left:b.left+(w==='right'?b.width*.7:0)+'px',top:b.top+(w==='down'?b.height/2:0)+'px',width:b.width*(side?.3:1)+'px',height:b.height*(side?1:.5)+'px'})}
function dragPane(h,k){h.onpointerdown=e=>{if(e.button||narrow.matches||tablet.matches||pane_.lock||large||e.target.closest('button,input,select'))return;const x=e.clientX,y=e.clientY;let on=false,to=null;h.setPointerCapture(e.pointerId);
    const move=v=>{if(!on){if(Math.hypot(v.clientX-x,v.clientY-y)<6)return;on=true;document.body.classList.add('moving')}
        const r=document.elementFromPoint(v.clientX,v.clientY)?.closest('.pane');to=r&&r.dataset.k!==k?[r.dataset.k,sideOf(v,r)]:null;zone(to&&r,to?.[1])};
    const end=ok=>{h.onpointermove=h.onpointerup=h.onpointercancel=null;removeEventListener('keydown',esc,true);zone(null);document.body.classList.remove('moving');if(on)h.moved=Date.now();if(ok&&to)HD.ui.place(k,...to)},esc=v=>{if(v.key==='Escape')end(false)};
    addEventListener('keydown',esc,true);h.onpointermove=move;h.onpointerup=()=>end(true);h.onpointercancel=()=>end(false)}}
/* its share of the room. The shares may be small numbers, and then flex-grow alone would leave some of the room empty */
const wide=(e,n)=>e.style.flexGrow=n*100;
/* the gap between two panels or columns. ready() runs before a move, to say how big everything is now */
function gap(dir,a,b,f,before,after,ready=()=>{}){const s=el('div',null,null,'s'+dir),x=dir==='x';s.tabIndex=0;s.setAttribute('role','separator');s.setAttribute('aria-label','Resize');s.setAttribute('aria-orientation',x?'vertical':'horizontal');
  const now=()=>s.setAttribute('aria-valuenow',Math.round(a[f]/(a[f]+b[f])*100)),size=()=>{const k=x?'offsetWidth':'offsetHeight';return before[k]+after[k]};now();
  const go=(d,start,sum,px)=>{const n=Math.max(.06*sum,Math.min(.94*sum,start+d/px*sum));a[f]=n;b[f]=sum-n;wide(before,n);wide(after,sum-n);now();saveUI()};
  s.onpointerdown=e=>{if(e.button||pane_.lock)return;e.preventDefault();ready();s.setPointerCapture(e.pointerId);s.classList.add('drag');const from=x?e.clientX:e.clientY,start=a[f],sum=a[f]+b[f],px=size();s.onpointermove=v=>go((x?v.clientX:v.clientY)-from,start,sum,px);s.onpointerup=s.onpointercancel=()=>{s.onpointermove=null;s.classList.remove('drag')}};
  s.onkeydown=e=>{const d=(x?{ArrowLeft:-20,ArrowRight:20}:{ArrowUp:-20,ArrowDown:20})[e.key];if(d&&!e.altKey&&!e.ctrlKey&&!pane_.lock){e.preventDefault();e.stopPropagation();ready();go(d,a[f],a[f]+b[f],size())}};return s}
/* a panel that is taken off the page forgets how far it was scrolled */
const scrolled=f=>{for(const k in P){const r=P[k].root;if(r?.isConnected)for(const e of r.querySelectorAll('.vs,#det,.sgl,#lyr,#stats,#eq,#home'))f(e)}};
/* puts the things of one row or column on the page, with gaps between. A gap beside something folded resizes the nearest that are open */
const between=(par,all,dir,f)=>all.forEach((x,i)=>{if(i){const p=all.slice(0,i).findLast(y=>!y.shut),q=all.slice(i).find(y=>!y.shut);par.append(p&&q?gap(dir,p.o,q.o,f,p.e,q.e):el('div',null,null,'s'+dir+' still'))}par.append(x.e)});
/* the heading of a panel for where it is now. x is its column when that has tabs */
function shaped(k,{fold=false,rail=false,x=null,alone=false}={}){const p=made(k),r=p.root,h=p.head,small=narrow.matches||tablet.matches;r.classList.toggle('fold',fold);r.classList.remove('asks_','waits_');r.classList.toggle('sole_',alone||small&&k===single);r.style.flexGrow='';(fold?folded:drawn).add(k);
  r.classList.toggle('bare',k==='filter'&&merges()&&!fold&&!x&&!atop&&large!==k);r.classList.toggle('atop',k==='filter'&&!!atop);
  h.querySelector('.ptabs')?.remove();p.name.hidden=!!x;p.tools.hidden=fold;p.more.hidden=fold||finger.matches&&!panelMenu(k).length;p.open.hidden=!fold;p.big.hidden=fold||small||alone&&large!==k;
  if(fold)put(p.open,rail||'down','Unfold '+p.title);put(p.big,large===k?'shrink':'grow',large===k?'Back to its size (Esc)':'Enlarge '+p.title+' for now').setAttribute('aria-pressed',large===k);
  h.hint=small||large===k?'':fold?'Click to unfold':pane_.lock?'The panels are locked. “Panels” unlocks them':'Drag to move this panel, double-click to fold it';
  if(x){const t=el('div',null,null,'ptabs');h.prepend(t);for(const q of x.ps){const b=el('button',P[q.k].title,t);b.dataset.to=q.k;b.setAttribute('aria-pressed',q.k===k);b.onclick=()=>{if(tablet.matches)HD.ui.show(q.k);else{reveal(q.k);layout()}P[q.k].head.querySelector('.ptabs [data-to='+q.k+']')?.focus({preventScroll:true})}}}return r}
/* while the sound tools are off, the panels that need them have nothing to show. The first one asks for them, and is low when something else in its column can use the room. The others only say what they wait for */
const toolAsks=all=>{const m=new Map();if(snd.on)return m;const l=all.flatMap(x=>inTabs(x)?[]:x.in.filter(p=>!p.f).map(p=>[p.k,x]));let first=true;for(const[k,x]of l){if(!TOOLPANELS.includes(k))continue;if(!first)m.set(k,'waits_');else if(x.in.some(p=>!p.f&&!TOOLPANELS.includes(p.k)))m.set(k,'asks_');first=false}return m};
/* what comes onto the page fades in. On another tab (all) that is also what has another place there, but the rest stays as it is */
let tabWas=null;const places=()=>new Map([...drawn].map(k=>{const b=P[k].root?.getBoundingClientRect();return[k,b&&[b.left,b.top,b.width,b.height].map(Math.round).join()]}));
function layout(save=true){const was=places(),other=tabWas!==lay();tabWas=lay();const w=$('ws'),one=$('one'),ks=keys(lay()),small=narrow.matches,two=tablet.matches;if(!two&&atop){atop.watch?.destroy();atop=null}if(lent&&!small){P[lent].root.remove();lent=null}scrolled(e=>e.y_=e.scrollTop);w.replaceChildren();drawn=new Set();folded=new Set();one.hidden=!small;if(small)large=null;
  if(small){if(!ks.includes(single))single=ks.includes('songs')?'songs':ks[0];one.replaceChildren(...ks.map(k=>{const b=el('button',P[k].title);b.setAttribute('aria-pressed',k===single);b.onclick=()=>HD.ui.show(k);return b}));const r=single===lent?el('div'):shaped(single);wide(r,1);w.append(r)}
  else if(two){large=null;const{main,tabs,front}=onTablet(),tabbed=inTabs(main),d=el('div',null,w,'col');wide(d,64);(tabbed?[inFront(main)]:main.ps).forEach((p,i)=>{if(i)el('div',null,d,'sy still');const e=shaped(p.k,{x:tabbed?main:null});wide(e,p.h);d.append(e)});
    if(front){el('div',null,w,'sx still');const s=el('div',null,w,'col side_'),e=shaped(front,{x:{ps:tabs.map(k=>({k}))}});wide(s,36);wide(e,1);s.append(e)}
    if(atop){el('div',null,w,'behind_').onclick=filterShut;w.append(shaped('filter'))}}
  else if(large&&ks.includes(large)){const r=shaped(large);wide(r,1);w.append(r)}
  else{large=null;const all=inSight(),asks=toolAsks(all),/* a column with nothing else is narrow until then */waits=x=>!snd.on&&x.in.every(p=>p.f||TOOLPANELS.includes(p.k))&&x.in.some(p=>!p.f),alone=all.length===1&&all[0].in.length===1&&ks.length===1;between(w,all.map((x,i)=>{const d=el('div',null,null,'col'),rail=x.in.every(p=>p.f)&&(i&&all.slice(0,i).some(y=>y.in.some(p=>!p.f))?'left':'right');d.classList.toggle('rail',!!rail);const low=!rail&&waits(x)&&all.some(y=>!waits(y)&&y.in.some(p=>!p.f));if(low)d.classList.add('asks_');else if(!rail)wide(d,x.c.w);
      between(d,x.in.map(p=>{const e=shaped(p.k,{fold:!!p.f,rail,x:inTabs(x)?x:null,alone}),how=asks.get(p.k);if(how)e.classList.add(how);if(!p.f&&!how)wide(e,p.h);return{o:p,e,shut:!!p.f||!!how}}),'y','h');return{o:x.c,e:d,shut:!!rail||low}}),'x','w')}
  const mid=$('sides'),aside=two&&onTablet(),alone_=two?!aside.front:!!lay().m;mid.disabled=small||(two?!aside.tabs.length:sideBySide().length<2);put(mid,'sides',alone_?'Bring the other columns back':'Only the middle column').setAttribute('aria-pressed',alone_&&!mid.disabled);
  scrolled(e=>{if(e.y_)e.scrollTop=e.y_});if(save)saveUI();HD.refresh();if(!lessMotion.matches)for(const[k,at]of places())if(!was.has(k)||was.get(k)!==at&&(other||k===large))fadeIn(P[k].root);tell('layout')}
/* a scan is on a screen of its own, which a phone that is turned must not take away */
narrow.onchange=()=>{if(LIB&&!scan_)layout(false)};phone.onchange=finger.onchange=()=>{if(LIB&&!scan_)layout(false);dressBar(true)};
HD.refresh=(...only)=>{for(const k in P)if(P[k].root&&(drawn.has(k)||folded.has(k)||k===lent)&&(!only.length||only.includes(k)))P[k].paint?.()};
const askName=async(q,v)=>(await HD.ask(q,v))?.trim();
function layoutMenu(i){const l=UI.layouts[i];return[{t:'Rename…',f:async()=>{const n=await askName('Name of this layout',l.name);if(n)HD.ui.rename(UI.layouts.indexOf(l),n)}},...(standard().some(s=>s.name===l.name)?[{t:'Reset',f:()=>HD.ui.reset(UI.layouts.indexOf(l))}]:[]),{t:'Delete',f:()=>HD.ui.remove(UI.layouts.indexOf(l))}]}
const newLayout=async()=>{const n=await askName('Name of the new layout','My layout');if(n)HD.ui.add(n)};
function tabs(){const t=$('tabs');if(!UI.layouts[UI.cur]||!visible(UI.layouts[UI.cur]))UI.cur=Math.max(0,UI.layouts.findIndex(visible));t.replaceChildren();const all=el('div',null,t,'cell_');all.setAttribute('role','tablist');all.setAttribute('aria-label','Layouts');
  UI.layouts.forEach((l,i)=>{if(!visible(l))return;const b=el('button',l.name,all,'tab');b.setAttribute('role','tab');b.setAttribute('aria-selected',l===lay());b.hint='Right-click to rename, reset or delete';b.onclick=()=>HD.ui.use(i);b.oncontextmenu=e=>{e.preventDefault();const r=b.getBoundingClientRect();HD.menu(e.clientX||r.left,e.clientY||r.bottom,layoutMenu(i),b)}});
  const add=put(el('button',null,t,'ic'),'plus','New tab');add.onclick=()=>menuUnder(add,newItems())}
$('panels').append(ic('panels'),'Panels');$('panels').hint='Show or hide panels';put($('be'),'eq','Equaliser (E)');put($('bf'),'spectrum','Spectrum (S)');put($('bl'),'lyrics','Lyrics (L)');put($('bd'),'details','Details (I)');put($('bq'),'queue','Playing (Q)');
/* on a phone: what has no place at the top or at the bottom */
const ONPHONE={filter:'filter',details:'details',lyrics:'lyrics',eq:'eq',spectrum:'spectrum',meters:'bars',stats:'most'};
put($('topmore'),'dots','More').onclick=e=>menuUnder(e.currentTarget,[...$('savesearch').hidden?[]:[{t:'Save this search…',i:'mark',f:()=>$('savesearch').click()},null],...Object.keys(ONPHONE).filter(k=>P[k]).map(k=>({t:P[k].title,i:ONPHONE[k],f:()=>need(k)})),null,...offer?[{t:'Install Oli',i:'panels',f:HD.install}]:[],{t:'Help',i:'help',f:()=>$('bh').click()}]);
$('sides').onclick=()=>HD.ui.middle();$('panels').onclick=e=>menuUnder(e.currentTarget,[...Object.values(P).map(p=>narrow.matches||tablet.matches?{t:p.title,on:HD.ui.shown(p.key),f:()=>need(p.key)}:{t:p.title,on:inLayout(p.key),f:()=>inLayout(p.key)?HD.ui.hide(p.key):HD.ui.show(p.key)}),null,...(tablet.matches?onTablet().tabs.length:sideBySide().length>1&&!narrow.matches)?[{t:'Only the middle column',on:$('sides').getAttribute('aria-pressed')==='true',key:keyName(HD.KEYS.middle),f:()=>HD.ui.middle()}]:[],{t:'Lock the panels',on:pane_.lock,f:()=>setPanes({lock:!pane_.lock})},{t:'Look of the panels…',on:false,f:()=>HD.settings('panels')},null,{t:'New layout…',f:newLayout},...layoutMenu(UI.cur).map(m=>({...m,t:{'Rename…':'Rename this layout…',Reset:'Reset this layout',Delete:'Delete this layout'}[m.t]}))]);
