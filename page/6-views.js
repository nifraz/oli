let cur=null;
/* a line of names that filter when clicked */
const people=(names,kind,par,cls)=>{const d=el('div',null,par,cls);names.forEach((n,i)=>{if(i)d.append(' ');const w=el('span',null,d,'one');el('button',n,w,'nm').onclick=()=>HD.only(kind,n);if(i<names.length-1)w.append(',')});return d};
const count=n=>n.toLocaleString('en'),rowH=()=>setting('row',28);

/* ---- filter ---- */
const openedFolders=new Set();
HD.panel('filter','Filter',(body,tools)=>{let parts=[];const add=action(tools,'right addfilter','plus','Add another filter list');
  add.onclick=()=>menuUnder(add,Object.keys(FILTERS).filter(k=>known(k)&&!UI.facets.includes(k)).map(k=>({t:FILTERS[k].name,f:()=>change(()=>UI.facets.push(k))})));
  const change=f=>{f();saveUI();build();requery()};
  const line=(k,o)=>{const now=HD.query.pick[k],on=o.key==null?!now:now?.has(o.key),r=el('div',null,null,'fr'+(on?' on':'')+(o.key==null?' all':''));
    if(k==='folder'&&o.key!=null){r.style.paddingLeft=6+o.depth*14+'px';if(o.kids){const open=openedFolders.has(o.key);put(el('button',null,r,'ic tog'),open?'down':'right',(open?'Close ':'Open ')+o.name).onclick=e=>{e.stopPropagation();open?openedFolders.delete(o.key):openedFolders.add(o.key);paint()}}else el('span',null,r,'nil')}
    const b=el('button',o.name,r,'cut');b.setAttribute('aria-pressed',!!on);b.title=o.name+(o.key==null?'':'\nCtrl+click to choose several');el('span',count(o.n),r,'m num');r.onclick=e=>HD.setPick(k,o.key,e.ctrlKey);if(k==='folder'&&o.key!=null)r.oncontextmenu=e=>{e.preventDefault();const q=r.getBoundingClientRect();HD.menu(e.clientX||q.left+20,e.clientY||q.bottom,folderItems(o.key).slice(1),b)};return r};
  const build=()=>{body.replaceChildren();parts=UI.facets.map((k,i)=>{const d=el('div',null,body,'sec'),bar=el('div',null,d),s=el('select',null,bar);s.setAttribute('aria-label','Filter by');for(const x in FILTERS)if(known(x)&&(x===k||!UI.facets.includes(x)))el('option',FILTERS[x].name,s).value=x;s.value=k;
      s.onchange=()=>change(()=>{delete HD.query.pick[k];UI.facets[i]=s.value});if(UI.facets.length>1)put(el('button',null,bar,'ic rm'),'x','Remove this list').onclick=()=>change(()=>{delete HD.query.pick[k];UI.facets.splice(i,1)});
      return{k,L:HD.rows(d,rowH,o=>line(k,o))}})};
  const tree=all=>{const has=new Set(all.map(o=>o.key.split('/').slice(0,-1).join('/')));return all.flatMap(o=>{const up=o.key.split('/').slice(0,-1);if(!up.every((_,i)=>openedFolders.has(up.slice(0,i+1).join('/'))))return[];return[{...o,depth:up.length,kids:o.key!==''&&has.has(o.key)}]})};
  const paint=()=>{for(const{k,L}of parts){const all=HD.counts(k),n=all.all;L.set(n||all.length?[{key:null,name:'All',n},...k==='folder'?tree(all):all]:[],true)}};
  UI.facets=UI.facets.filter(known);UI.facets.length||(UI.facets=['c','dec']);build();return{paint}});

/* rows moved with the mouse, inside one list. drop(from, to) is called when a row is let go somewhere else */
function dragRow(e,sc,L,i,drop){if(e.button||e.target.closest('button'))return;const y=e.clientY;let on=false,to=i,timer;const clear=()=>L.each(r=>r.classList.remove('over','under'));
  const look=v=>{clear();to=i;const r=document.elementFromPoint(v.clientX,v.clientY)?.closest('.vl>*');if(!r||!sc.contains(r))return;const b=r.getBoundingClientRect(),below=v.clientY>b.top+b.height/2,place=r.at+(below?1:0);r.classList.add(below?'under':'over');to=place>i?place-1:place};
  const move=v=>{if(!on){if(Math.abs(v.clientY-y)<6)return;on=true;sc.setPointerCapture(e.pointerId);document.body.classList.add('moving')}clearInterval(timer);const b=sc.getBoundingClientRect(),by=v.clientY<b.top+24?-14:v.clientY>b.bottom-24?14:0;if(by)timer=setInterval(()=>{sc.scrollTop+=by;look(v)},30);look(v)};
  const end=v=>{for(const[t,f]of all)removeEventListener(t,f,true);clearInterval(timer);clear();document.body.classList.remove('moving');if(on&&v.type==='pointerup'&&to!==i)drop(i,to)},key=v=>{if(v.key==='Escape')end(v)},all=[['pointermove',move],['pointerup',end],['pointercancel',end],['keydown',key]];for(const[t,f]of all)addEventListener(t,f,true)}

/* ---- menus for songs ---- */
const others=(ss,from,x,y)=>HD.menu(x,y,[{t:'New playlist…',f:()=>newList(ss)},...HD.store.get('lists',[]).map(l=>({t:l.name,f:()=>{HD.addToList(l.name,ss);HD.say('Added to '+l.name+': '+what(ss))}}))],from);
const what=ss=>ss.length===1?ss[0].t:many(ss.length,'song');
/* "more" goes between the playing part and the names */
/* a page can't start the computer's file manager. It can show the folder in a new tab, or copy its path to paste there */
const folderURL=p=>new URL((p?enc(p):'.')+'/',location.href).href,folderPath=p=>{const u=decodeURIComponent(folderURL(p)).slice(0,-1).replace(/^file:/,'');return/^\/\/\/[A-Za-z]:/.test(u)?u.slice(3).replaceAll('/','\\'):u.startsWith('///')?u.slice(2):u.replaceAll('/','\\')};
const copy=async(text,done)=>{try{await navigator.clipboard.writeText(text);HD.say(done)}catch(e){HD.ask('The browser would not copy this. Press Ctrl+C.',text)}};
const folderItems=p=>p==null?[]:[null,{t:'Open folder',f:()=>open(folderURL(p),'_blank','noopener')},{t:'Copy folder path',f:()=>copy(folderPath(p),'Copied: '+folderPath(p))}];
const filePath=s=>{const f=folderPath(s.al.p);return f+(f.includes('\\')?'\\':'/')+s.f},fileItem=ss=>{const paths=ss.map(filePath);return{t:ss.length>1?'Copy '+ss.length+' file paths':'Copy file path',f:()=>copy(paths.join('\r\n'),paths.length>1?'Copied '+many(paths.length,'file path'):'Copied: '+paths[0])}};
function songMenu(x,y,all,from,play,more=[]){const ss=all.filter(s=>!s.gone),s=ss[0];if(!s){if(more.length)HD.menu(x,y,more,from);return}const loved=ss.every(s=>fav.has(s.i)),one=(k,label,names,n)=>[...new Set(names)].slice(0,n).map(v=>({t:label+': '+(k==='al'?s.al.t:v),f:()=>HD.only(k,v)}));
  HD.menu(x,y,[{t:ss.length>1?'Play '+many(ss.length,'song'):'Play',f:play||(()=>HD.play(ss,0))},{t:'Play next',f:()=>{HD.playNext(ss);HD.say('Plays next: '+what(ss))}},{t:'Add to the queue',f:()=>{HD.addToQueue(ss);HD.say('Added to the queue: '+what(ss))}},{t:'Add to a playlist…',f:()=>others(ss,from,x,y)},...ss.length===1?[{t:'Start a mix',f:()=>HD.startMix(s)},{t:'Journey from here…',f:()=>HD.openJourney(s)},{t:'Hand over to a DJ…',f:()=>HD.openDJs(s)},...s===cur?[{t:'Bookmark this moment',f:HD.markNow}]:[]]:[],...more,null,
    ...[5,4,3,2,1].map(n=>({t:'★'.repeat(n),f:()=>HD.rate(ss,n)})),{t:'Clear rating',f:()=>HD.rate(ss,0)},{t:loved?'Remove from favourites':'Add to favourites',f:()=>HD.love(ss,!loved)},null,
    ...one('al','Album',[s.al.p],1),...one('c','Composer',s.c,2),...one('a','Singer',s.a,4),...ss.every(q=>q.al===s.al)?folderItems(s.al.p):[null],fileItem(ss)],from)}
/* for a button that adds songs */
HD.addMenu=(b,ss)=>menuUnder(b,[{t:'Play next',f:()=>{HD.playNext(ss);HD.say('Plays next: '+what(ss))}},{t:'Add to the queue',f:()=>{HD.addToQueue(ss);HD.say('Added to the queue: '+what(ss))}},{t:'Add to a playlist…',f:()=>{const r=b.getBoundingClientRect();others(ss,b,r.left,r.bottom+3)}}]);
const present=()=>HD.view.map(r=>r.s).filter(s=>!s.gone);

/* ---- songs ---- */
const sel=new Set();let anchor=-1,at=-1,songList=null; // sel holds places in the source, so a song that is there twice is two rows
HD.selected=()=>HD.view.filter(r=>sel.has(r.n));
const playRows=i=>{const v=HD.view,s=v[i]?.s,ss=v.map(r=>r.s);if(!s)return;s===cur&&!sounding()&&!s.gone&&resumes(ss)?HD.toggle():HD.play(ss,i)};
function playChosen(){const v=HD.view,i=v.findIndex(r=>sel.has(r.n)&&!r.s.gone);if(v.length)HD.play(v.map(r=>r.s),i<0?v.findIndex(r=>!r.s.gone):i)}
const cols=()=>{const few=narrow.matches?UI.cols.filter(c=>['t','a','d','r'].includes(c[0])):[];return few.length?few:UI.cols};
const goodCols=()=>{const had=new Set();UI.cols=UI.cols.filter(([k])=>COLUMNS[k]&&!had.has(k)&&had.add(k));if(!UI.cols.length)UI.cols=[['t',25],['a',24]];if(!COLUMNS[UI.sort[0]])UI.sort=['al',1]};goodCols();
HD.panel('songs','Songs',(body,tools)=>{goodCols();const info=el('span','',tools,'m cut info'),act=(n,label,c,f)=>{const b=action(tools,c,n,label,()=>f(b,present()))};
  act('play','Play these songs','play',(b,ss)=>{setMode('');if(ss.length)HD.play(ss,0)});act('shuf','Shuffle these songs','shuffle',(b,ss)=>{setMode('songs');if(ss.length)HD.play(ss,Math.floor(Math.random()*ss.length))});act('plus','Add these songs','add',(b,ss)=>ss.length&&HD.addMenu(b,ss));
  el('span',null,tools,'split');const cb=action(tools,'columns','cols','Choose the columns'),chips=el('div',null,body),hd=el('div',null,body,'hd');chips.id='chips';
  const grid=()=>cols().map(c=>'minmax(28px,'+c[1]+'fr)').join(' '),known=k=>(k!=='dir'&&k!=='act')||hasFilms;
  const redo=()=>{saveUI();head();L.redraw()},toggles=()=>Object.keys(COLUMNS).filter(known).map(k=>({t:COLUMNS[k].name,on:UI.cols.some(c=>c[0]===k),f:()=>{const i=UI.cols.findIndex(c=>c[0]===k);if(i<0)UI.cols.push([k,10]);else if(UI.cols.length>1)UI.cols.splice(i,1);else HD.say('The last column has to stay.');redo()}}));
  cb.onclick=()=>menuUnder(cb,toggles());
  const moveCol=(i,to)=>{if(to<0||to>=UI.cols.length||to===i)return;UI.cols.splice(to,0,...UI.cols.splice(i,1));redo()},wider=(i,by)=>{UI.cols[i][1]*=by;redo()};
  const head=()=>{const sort=HD.query.sort;hd.replaceChildren();hd.style.gridTemplateColumns=grid();cols().forEach((c,i)=>{const d=el('div',null,hd),by=sort?.[0]===c[0],b=el('button',COLUMNS[c[0]].name+(by?sort[1]>0?' ▴':' ▾':''),d,'cut'+(by?' by':''));b.title='Click to sort, drag to move, right-click for more';
      let dragged=false;b.onclick=e=>{if(!dragged)HD.sortBy(c[0]);dragged=false;if(!e.detail)hd.children[i]?.querySelector('button').focus()};
      b.oncontextmenu=e=>{e.preventDefault();e.stopPropagation();const r=b.getBoundingClientRect(),n=UI.cols.indexOf(c);HD.menu(e.clientX||r.left,e.clientY||r.bottom,[{t:'Move left',f:()=>moveCol(n,n-1)},{t:'Move right',f:()=>moveCol(n,n+1)},{t:'Wider',f:()=>wider(n,1.3)},{t:'Narrower',f:()=>wider(n,1/1.3)},null,...toggles()],b)};
      if(narrow.matches)return;
      b.onpointerdown=e=>{if(e.button)return;dragged=false;const x=e.clientX;let to=-1;b.setPointerCapture(e.pointerId);const clear=()=>{for(const o of hd.children)o.classList.remove('over','after')};
        b.onpointermove=v=>{if(!dragged&&Math.abs(v.clientX-x)<6)return;dragged=true;clear();const k=[...hd.children].findLastIndex(o=>o.getBoundingClientRect().left<=v.clientX),o=hd.children[Math.max(0,k)],r=o.getBoundingClientRect(),after=v.clientX>r.left+r.width/2;to=Math.max(0,k)+(after?1:0);o.classList.add(after?'after':'over')};
        b.onpointerup=b.onpointercancel=v=>{b.onpointermove=b.onpointerup=b.onpointercancel=null;clear();if(dragged){setTimeout(()=>dragged=false);if(v.type==='pointerup'&&to>=0)moveCol(i,to>i?to-1:to)}}};
      if(i<cols().length-1){const g=el('i',null,d);g.onpointerdown=e=>{if(e.button)return;e.preventDefault();e.stopPropagation();g.setPointerCapture(e.pointerId);const n=UI.cols[i+1],a=c[1],z=n[1],px=d.offsetWidth+d.nextSibling.offsetWidth,o=e.clientX;
        g.onpointermove=v=>{const w=Math.max(.08*(a+z),Math.min(.92*(a+z),a+(v.clientX-o)/px*(a+z)));c[1]=w;n[1]=a+z-w;const t=hd.style.gridTemplateColumns=grid();L.each(r=>r.style.gridTemplateColumns=t)};g.onpointerup=g.onpointercancel=()=>{g.onpointermove=null;saveUI()}}}})};
  const paintRow=(e,r,i)=>{e.classList.toggle('sel',sel.has(r.n));e.setAttribute('aria-selected',sel.has(r.n));e.classList.toggle('now',r.s===cur);e.classList.toggle('bad',bad.has(r.s.i))};
  const L=HD.rows(body,rowH,(r,i)=>{const s=r.s,e=el('div',null,null,'tr'+(i%2?' odd':'')+(s.gone?' gone':''));e.style.gridTemplateColumns=grid();e.setAttribute('role','option');e.at=i;
    for(const[k]of cols()){const d=el('div',null,e);d.dataset.c=k;if(k==='r'||k==='h'){if(!s.gone)k==='r'?stars(s,d):heart(s,d);continue}const v=String(COLUMNS[k].of(r));if(k==='al'){d.className='ta';HD.cover(s.al,Math.min(34,rowH()-4),d);el('span',v,d,'cut').title=v}else{d.textContent=v;d.className='cut'+(COLUMNS[k].right?' r num':'');d.title=k==='t'&&s.gone?v+' (no longer in the library)':v}}
    e.onpointerdown=v=>{if(v.target.closest('button'))return;if(!(v.button===2&&sel.has(r.n)))pick(i,v.shiftKey,v.ctrlKey||v.metaKey,true);if(HD.query.source.kind==='list')dragRow(v,L.sc,L,i,(a,b)=>{if(ownOrder())moveTo(a,b)})};e.ondblclick=v=>v.target.closest('button')||playRows(i);e.oncontextmenu=v=>{v.preventDefault();rowMenu(v.clientX,v.clientY)};paintRow(e,r);return e});
  L.sc.tabIndex=0;L.sc.setAttribute('role','listbox');L.sc.setAttribute('aria-label','Songs');L.sc.setAttribute('aria-multiselectable',true);
  const marks=()=>L.each(paintRow);
  const pick=(i,shift,ctrl,mouse)=>{const v=HD.view,r=v[i];if(!r)return;if(shift&&anchor>=0){sel.clear();for(let j=Math.min(anchor,i);j<=Math.max(anchor,i);j++)if(v[j])sel.add(v[j].n)}else{if(ctrl)sel.has(r.n)?sel.delete(r.n):sel.add(r.n);else{sel.clear();sel.add(r.n)}anchor=i}at=i;if(!mouse)L.show(i);marks();HD.about(r.s)};
  const rowMenu=(x,y)=>{const rs=HD.selected();if(rs.length)songMenu(x,y,rs.map(r=>r.s),L.sc,rs.length===1?()=>playRows(HD.view.indexOf(rs[0])):null,listItems(rs))};
  L.sc.onkeydown=e=>{const n=HD.view.length,page=Math.max(1,Math.floor(L.sc.clientHeight/rowH())-1),to={ArrowDown:at+1,ArrowUp:at-1,PageDown:at+page,PageUp:at-page,Home:0,End:n-1}[e.key];if(!n||e.metaKey)return;
    if(e.altKey){if(!moveRow(e.key))return}else if(to!=null)pick(Math.max(0,Math.min(n-1,to)),e.shiftKey);else if(e.key==='Enter')playRows(at);else if(e.key.toLowerCase()==='a'&&e.ctrlKey){for(const r of HD.view)sel.add(r.n);marks()}
    else if(/^[0-5]$/.test(e.key)&&!e.ctrlKey&&sel.size)HD.rate(HD.selected().map(r=>r.s).filter(s=>!s.gone),+e.key);else if(e.key==='Delete'&&sel.size)dropRows(HD.selected());else if(e.key==='ContextMenu'||e.key==='F10'&&e.shiftKey){const r=(L.row(at)||L.sc).getBoundingClientRect();rowMenu(r.left+60,r.top+20)}else return;e.preventDefault();e.stopPropagation()};
  const none=el('div',null,body,'none');let was;
  const paint=()=>{const v=HD.view,q=HD.query,key=JSON.stringify([q.source,q.words,q.sort,Object.entries(q.pick).map(([k,x])=>[k,...x])]),same=key===was;was=key;
    if(!same){const here=new Set(v.map(r=>r.n));for(const n of sel)if(!here.has(n))sel.delete(n);anchor=at=v.findIndex(r=>sel.has(r.n))}
    head();none.hidden=!!v.length;L.sc.hidden=!v.length;none.textContent=emptyText();L.set(v,same);info.textContent=many(v.length,'song')+' · '+long(sum(v.map(r=>r.s)));
    chips.replaceChildren();sourceChip(chips);for(const k in q.pick)for(const key of q.pick[k]){const b=el('button',FILTERS[k].name+': '+nameOf(k,key),chips,'chip');b.append(ic('x'));b.title='Remove this filter';b.onclick=()=>HD.setPick(k,key,true)}};
  songList={L,marks};return{paint}});
/* what a playlist adds to the Songs panel */
const inList=()=>HD.query.source.kind==='list';
const ownOrder=()=>{if(inList()&&!HD.query.sort&&!found&&!Object.keys(HD.query.pick).length)return true;if(inList())HD.say("To move songs, go back to the playlist's own order: click the sorted column until its arrow is gone, and remove any filter or search.");return false};
function moveTo(from,to){if(to<0||to>=HD.view.length)return;sel.clear();sel.add(to);anchor=at=to;HD.moveInList(HD.query.source.name,from,to);songList.L.show(to)}
function moveRow(key){const d={ArrowUp:-1,ArrowDown:1}[key];if(!d||!inList())return false;if(at>=0&&ownOrder())moveTo(at,at+d);return true}
function dropRows(rs){if(!inList()||!rs.length)return;const{name}=HD.query.source,old=HD.store.get('lists',[]).find(l=>l.name===name).songs;sel.clear();HD.removeFromList(name,rs.map(r=>r.n));HD.say('Removed '+what(rs.map(r=>r.s))+' from '+name+'.',()=>editList(name,l=>({...l,songs:old})))}
const listItems=rs=>!inList()?[]:[...rs.length===1?[{t:'Move up',f:()=>moveRow('ArrowUp')},{t:'Move down',f:()=>moveRow('ArrowDown')}]:[],{t:'Remove from this playlist',f:()=>dropRows(rs)}];
function sourceChip(par){const{kind,name}=HD.query.source;if(kind==='library')return;const b=el('button',({smart:'Smart list: ',rule:'Rules: '}[kind]||'Playlist: ')+name,par,'chip src');b.append(ic('x'));b.title='Back to all songs';b.onclick=()=>HD.setSource({kind:'library'})}
const emptyText=()=>rows().length||HD.query.source.kind==='library'?'Nothing matches. Remove a filter or try fewer words.':HD.query.source.kind==='rule'?noMatch(HD.query.source.name):inList()?'This playlist is empty. Right-click songs to add them.':HD.query.source.name==='Favourites'?'Press the heart on a song to keep it here.':HD.query.source.name===MARKED?'Press T while a song plays to bookmark that moment. Such songs are kept here.':'Songs appear here after you play them.';

/* ---- albums ---- */
const byName=(p,q)=>compare(p.t,q.t)||compare(p.p,q.p),ALBUMSORTS={'A to Z':byName,'Newest first':(p,q)=>(q.y||0)-(p.y||0)||byName(p,q),'Oldest first':(p,q)=>(p.y||9999)-(q.y||9999)||byName(p,q),'Recently added':(p,q)=>(q.m||0)-(p.m||0)||byName(p,q)};
/* a cover with two lines. What a click does is up to the panel */
const albumTile=(a,par,second,name=a.t)=>{const b=el('button',null,par,'al');b.title='Click for its songs, double-click to play';HD.cover(a,0,b);el('div',name,b,'t cut').title=name===a.t?name:name+', on the album '+a.t;el('div',second,b,'m cut');
  b.oncontextmenu=e=>{e.preventDefault();const q=b.getBoundingClientRect();songMenu(e.clientX||q.left+20,e.clientY||q.top+20,a.s,b)};return b};
HD.panel('albums','Albums',(body,tools)=>{const info=el('span','',tools,'m info'),order=el('select',null,tools,'right'),size=el('input',null,tools);order.setAttribute('aria-label','Order of the albums');for(const k in ALBUMSORTS)el('option',k,order).value=k;if(!ALBUMSORTS[UI.albums])UI.albums='A to Z';order.value=UI.albums;order.onchange=()=>{UI.albums=order.value;saveUI();paint()};
  size.type='range';size.min=90;size.max=230;size.value=UI.tile;fill(size);size.setAttribute('aria-label','Cover size');let all=[],w=130,across=1,ranks={};
  const L=HD.rows(body,()=>w+2*Math.round(setting('fs',13)*1.4)+14,row=>{const r=el('div',null,null,'gr');r.style.gridTemplateColumns='repeat('+across+',minmax(0,1fr))';for(const i of row){const a=all[i],b=albumTile(a,r,[a.y,list(a.by)].filter(Boolean).join(' · '));b.classList.toggle('on',!!HD.query.pick.al?.has(a.p));b.at=i;
      b.onclick=e=>{if(e.detail===2){HD.query.pick.al=new Set([a.p]);requery();HD.play(a.s,0)}else HD.setPick('al',a.p,e.ctrlKey);focus(i,!e.detail)}}return r});
  const focus=(i,really=true)=>{if(!really)return;L.show(Math.floor(i/across));[...L.sc.querySelectorAll('.al')].find(b=>b.at===i)?.focus({preventScroll:true})};
  L.sc.onkeydown=e=>{const i=document.activeElement?.at,to=i==null||e.altKey||e.ctrlKey?null:{ArrowLeft:i-1,ArrowRight:i+1,ArrowUp:i-across,ArrowDown:i+across}[e.key];if(to==null)return;e.preventDefault();e.stopPropagation();if(all[to])focus(to)};
  const flow=()=>{const W=L.sc.clientWidth-20;if(W<50)return;across=Math.max(1,Math.floor((W+12)/(+size.value+12)));w=(W-12*(across-1))/across;const rs=[];for(let i=0;i<all.length;i+=across)rs.push(Array.from({length:Math.min(across,all.length-i)},(_,k)=>i+k));L.set(rs,true)};
  new ResizeObserver(flow).observe(body);size.oninput=()=>{UI.tile=+size.value;saveUI();flow()};
  const none=el('div',"No albums match. Remove a filter or try fewer words.",body,'none');
  const paint=()=>{HD.view;const found=new Set();for(const{s}of rows())if(s.al&&passes(s,'al'))found.add(s.al);const by=groupCache['albums'+UI.albums]??=new Map([...HD.albums].sort(ALBUMSORTS[UI.albums]).map((a,i)=>[a,i]));all=[...found].sort((p,q)=>by.get(p)-by.get(q));info.textContent=many(all.length,'album');none.hidden=!!all.length;L.sc.hidden=!all.length;all.length?flow():L.set([])};
  return{paint}});

/* ---- details ---- */
let shownSong=null;HD.about=s=>{shownSong=s;HD.refresh('details')};
HD.panel('details','Details',body=>{const d=el('div',null,body);d.id='det';d.tabIndex=0;
  return{paint(){const s=shownSong;d.replaceChildren();if(!s){el('p','Click a song to see its details.',d,'m');return}const w=el('div',null,d,'w'),a=s.al;
    if(a?.c&&!a.noCover){const g=el('img',null,w,'big');g.alt='Cover of '+a.t;g.decoding='async';g.onerror=()=>{a.noCover=true;g.replaceWith(big(a))};g.src=enc(within(a,a.c))}else if(a)w.append(big(a));
    const t=el('div',null,w,'head');el('h3',s.t,t);if(s.gone){people(s.a,'a',t);el('p','This song is no longer in the library.',t,'m');return}
    el('button',a.t+(a.y?' ('+a.y+')':''),t,'nm').onclick=()=>HD.only('al',a.p);const r=el('div',null,t,'marks');stars(s,r);heart(s,r);
    const dl=el('dl',null,w),row=(n,v,k)=>{if(!v?.length)return;const c=(k?list(v):v).length>22?'wide':null;el('dt',n,dl,c);if(k)people(v,k,el('dd',null,dl,c));else el('dd',v,dl,c)},p=plays[s.i];
    row('Singers',s.a,'a');row('Music',s.c,'c');row('Lyrics',s.l,'l');const f=s.film;if(f){if(!s.sure||HD.fold(f.t||'')!==HD.fold(a.t))row('Film',(f.t||'')+(f.y?' ('+f.y+')':''));row('Director',f.d,'dir');row('Cast',f.k,'act');row('Producer',list(f.p||[]))}row('Genre',s.g,'g');row('Sound',[quality(a.q),s.d?fmt(s.d):''].filter(Boolean).join(' · '));row('Levelling',s.ra||s.rt?(s.ra||0)+' dB album, '+(s.rt||0)+' dB song':'');for(const[n,v]of whole.rows(s))row(n,v);row('Label',a.o?[a.o]:[],'lab');
    row('Played',p?many(p[0],'time')+', last on '+day(p[1]):'Never');if(HEARD[s.i])row('In MusicBee','Last on '+day(HEARD[s.i].at(-1)));row('Added',day(s.m));row('Folder',a.p);row('File',s.f);markRows(s,w);if(f?.n)el('p',f.n,w,'about');if(f&&!s.sure)el('p','The film details are a best guess: only the album name was matched.',w,'m')}}});
const big=a=>{const c=HD.cover({t:a.t});c.classList.add('big');return c};
HD.on('song',HD.about);watchers.push(k=>{if(k==='plays')HD.refresh('details')});

/* ---- playlists ---- */
const songsIn=o=>o.kind==='smart'?SMART[o.name]():o.kind==='rule'?ruleSongs(o.name):HD.store.get('lists',[]).find(l=>l.name===o.name)?.songs.map(back)||[];
function deleteFrom(key,name){let old,i;HD.store.change(key,ls=>{i=ls.findIndex(l=>l.name===name);old=ls[i];return ls.filter(l=>l.name!==name)},[]);HD.say('Deleted '+name+'.',()=>HD.store.change(key,ls=>{ls=[...ls];ls.splice(i,0,{...old,name:free(old.name,ls)});return ls},[]))}
async function renameList(name){const n=await askName('New name',name);if(!n||n===name)return;const to=free(n,HD.store.get('lists',[])),src=HD.query.source;if(src.kind==='list'&&src.name===name)src.name=to;editList(name,l=>({...l,name:to}))}
HD.panel('lists','Playlists',(body,tools)=>{action(tools,'right rules','rules','New playlist that fills itself from rules',()=>editRule());action(tools,'new','plus','New playlist',()=>newList([]));
  const open=o=>o.kind==='search'?HD.openSearch(o.l):HD.setSource({kind:o.kind,name:o.name});
  const menu=(o,x,y,b)=>{const ss=o.kind==='search'?null:songsIn(o).filter(s=>!s.gone),play=ss?.length?[{t:'Play',f:()=>HD.play(ss,0)},{t:'Play next',f:()=>HD.playNext(ss)},{t:'Add to the queue',f:()=>HD.addToQueue(ss)}]:[];
    HD.menu(x,y,[{t:'Open',f:()=>open(o)},...play,...o.kind==='list'?[null,{t:'Rename…',f:()=>renameList(o.name)},{t:'Export as .m3u8',f:()=>HD.save(o.name.replace(/[\\/:*?"<>|]/g,'_')+'.m3u8',HD.m3u8(o.name))},{t:'Delete',f:()=>deleteFrom('lists',o.name)}]:o.kind==='rule'?[null,{t:'Edit rules…',f:()=>editRule(rules().find(r=>r.name===o.name))},{t:'Delete',f:()=>deleteFrom('rules',o.name)}]:o.kind==='search'?[null,{t:'Delete',f:()=>deleteFrom('smart',o.name)}]:[]],b)};
  const L=HD.rows(body,rowH,o=>{if(!o.kind)return el('div',o.name,null,'lh'+(o.note?' note':''));const src=HD.query.source,r=el('div',null,null,'li'+(src.kind===o.kind&&src.name===o.name?' on':'')),b=el('button',o.name,r,'cut');b.title=o.kind==='search'?'Saved search':o.name;if(o.n!=null)el('span',count(o.n),r,'m num');
    r.onclick=e=>{open(o);if(e.detail===2){const ss=present();if(ss.length)HD.play(ss,0)}};r.oncontextmenu=e=>{e.preventDefault();const q=r.getBoundingClientRect();menu(o,e.clientX||q.left+20,e.clientY||q.bottom,b)};return r});
  return{paint(){const ls=HD.store.get('lists',[]),ss=HD.store.get('smart',[]);L.set([{name:'Smart lists'},...Object.keys(SMART).map(name=>({kind:'smart',name})),{name:'Playlists'},...ls.length?ls.map(l=>({kind:'list',name:l.name,n:l.songs.length})):[{name:'None yet. Press +, or right-click a song.',note:true}],...rules().length?[{name:'From rules'},...rules().map(r=>({kind:'rule',name:r.name}))]:[],...ss.length?[{name:'Saved searches'},...ss.map(l=>({kind:'search',name:l.name,l}))]:[]],true)}}});

/* ---- the queue ---- */
let qat=-1,queueList=null;
HD.panel('queue','Playing',(body,tools,title)=>{action(tools,'right queues','queues','Other queues',()=>HD.openQueues());const more=action(tools,'endless','endless','Endless: adds similar songs when the queue runs low'),c=action(tools,'clear','bin','Clear the queue, except for this song');more.onclick=()=>{HD.endless(!endless);HD.say(!endless?'Endless is off.':repeat?'Endless is on. It starts when Repeat is off.':'Endless is on: similar songs follow when the queue runs low.')};c.onclick=()=>{const undo=HD.clearQueue();HD.say('Cleared the queue.',undo)};let was=-1;const on=el('div',null,body,'dj'),who=el('span',null,on,'cut');el('button','Send home',on,'btn').onclick=()=>{const{name}=dj;sendHome();changed();HD.say(name+' went home. The songs lined up stay.')};
  const go=i=>{failed=0;load(i,true)},marks=()=>L.each((r,e,i)=>r.classList.toggle('sel',i===qat)),pick=(i,mouse)=>{if(!queue.length)return;qat=Math.max(0,Math.min(queue.length-1,i));if(!mouse)L.show(qat);marks()},moveQ=(a,b)=>{if(b<0||b>=queue.length)return;qat=b;HD.move(a,b);L.show(b)},drop=i=>{if(i<queue.length)HD.remove(i)};
  const menu=(i,x,y)=>{const s=queue[i].s,mine=[{t:'Move up',f:()=>moveQ(i,i-1)},{t:'Move down',f:()=>moveQ(i,i+1)},{t:'Remove from the queue',f:()=>drop(i)}];songMenu(x,y,[s],L.sc,()=>go(i),mine)};
  const L=HD.rows(body,()=>Math.max(42,rowH()+12)+(queue.some(e=>e.why)?Math.round(setting('fs',13)*1.35):0),(e,i)=>{const s=e.s,r=el('div',null,null,'qi'+(i===pos?' now':i<pos?' old':'')+(s.gone?' gone':'')+(bad.has(s.i)?' bad':'')+(i===qat?' sel':''));r.at=i;HD.cover(s.al,34,r);const d=el('div',null,r);el('div',s.t,d,'t cut').title=s.t;el('div',s.gone?'No longer in the library':list(s.a)||s.al.t,d,'m s cut');if(whyOf(i))el('div',whyOf(i),d,'why s cut').title=whyOf(i);el('span',s.d?fmt(s.d):'',r,'m num');put(el('button',null,r,'ic rm'),'x','Remove '+s.t).onclick=()=>drop(i);
    r.onpointerdown=v=>{if(v.target.closest('button'))return;pick(i,true);dragRow(v,L.sc,L,i,moveQ)};r.ondblclick=v=>v.target.closest('button')||go(i);r.oncontextmenu=v=>{v.preventDefault();menu(i,v.clientX,v.clientY)};return r});
  L.sc.tabIndex=0;L.sc.setAttribute('aria-label','Queue');
  L.sc.onkeydown=e=>{const d={ArrowUp:-1,ArrowDown:1}[e.key];if(!queue.length||e.ctrlKey||e.metaKey)return;if(d)e.altKey?moveQ(qat,qat+d):pick(qat+d);else if(e.key==='Enter'&&queue[qat])go(qat);else if(e.key==='Delete'&&qat>=0)drop(qat);else if((e.key==='ContextMenu'||e.key==='F10'&&e.shiftKey)&&queue[qat]){const r=(L.row(qat)||L.sc).getBoundingClientRect();menu(qat,r.left+60,r.top+20)}else return;e.preventDefault();e.stopPropagation()};
  const none=el('div','Double-click a song to play it. The rest of that list lines up here.',body,'none');
  const paint=()=>{on.hidden=!dj;who.textContent=dj?dj.name+' is on':'';who.title=dj?.about||'';more.setAttribute('aria-pressed',endless);title.textContent=queue.length?'Playing '+count(pos+1)+' of '+count(queue.length):'Playing';none.hidden=!!queue.length;c.hidden=queue.length<2;L.sc.hidden=!queue.length;if(qat>=queue.length)qat=queue.length-1;L.set([...queue],true);if(pos!==was&&pos>=0)L.show(pos,true);was=pos};
  queueList={L,paint};return{paint}});
function panel(){HD.refresh('queue','lyrics')}
function mark(){songList?.marks();queueList?.L.each((r,e)=>r.classList.toggle('bad',bad.has(e.s.i)))}

/* ---- lyrics ---- a big file, so it is loaded the first time it is asked for */
let lines=[],lit=null,lyricsOf=null,lyricsBox=null,lyricsAll=[];
HD.panel('lyrics','Lyrics',(body,tools)=>{const pick=letterChoice(tools),clock=(action(tools,'right sing','mic','Sing along (K)',()=>HD.sing()),action(tools,'clock','clock','Time the lines',()=>clockMenu(clock)));pick.classList.add('letters');
  const b=lyricsBox=el('div',null,body);b.id='lyr';b.tabIndex=0;lyricsOf=null;
  const paint=()=>{pick.paint();clock.hidden=!cur?.ly||!window.LYRICS?.[cur.i]||!!timing;if(cur&&cur===lyricsOf)return paintLine();lyricsOf=null;b.replaceChildren();b.scrollTop=0;lines=lyricsAll=[];lit=null;const tell=t=>{el('p',t,b,'m')};
    if(!cur)return tell('Play a song to see its lyrics.');if(!cur.ly)return tell('This song has no lyrics.');
    if(!window.LYRICS){withLyrics(()=>HD.refresh('lyrics'));return tell('Loading lyrics…')}
    const t=window.LYRICS[cur.i];if(!t)return tell('The lyrics are missing. Run build_player.py again.');lyricsOf=cur;const l=linesOf(cur);if(timing)timingBar(b);
    if(timing||l.some(x=>x.at!=null)){lyricsAll=l;for(const x of l){x.e=words(el('div',null,b,'line'+(sung(x)||!x.t.trim()?'':' head')),x.t||(x.at!=null?'♪':'\u00a0'));if(x.at!=null&&!timing)x.e.onclick=()=>A[live].currentTime=x.at}if(timing)paintNext();else{lines=inTime(l);paintLine()}}
    else if(TAMIL.test(t)&&letters()==='both')for(const x of l)x.t.trim()?words(el('div',null,b,'pair'),x.t):el('br',null,b);else b.append(TAMIL.test(t)&&letters()==='latin'?spelled(t):t);if(cur.ly===2)tell('From the catalogue')};
  return{paint}});
function paintLine(){if(!lines.length||!HD.ui.shown('lyrics'))return;const now=A[live].currentTime+.05,x=lines.findLast(x=>x.at<=now)||null;if(x===lit)return;lit?.e.classList.remove('on');lit=x;if(x){x.e.classList.add('on');lyricsBox.scrollTo({top:x.e.offsetTop-lyricsBox.clientHeight/2,behavior:'smooth'})}}
