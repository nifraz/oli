let cur=null;
/* a line of names that filter when clicked */
const people=(names,kind,par,cls)=>{const d=el('div',null,par,cls);names.forEach((n,i)=>{if(i)d.append(' ');const w=el('span',null,d,'one');const b=el('button',n,w,'nm');b.who=[kind,n];b.onclick=()=>HD.only(kind,n);b.oncontextmenu=e=>{e.preventDefault();e.stopPropagation();nameMenu(...where(e,b),kind,toKey(kind,n),b)};if(i<names.length-1)w.append(',')});return d};
const count=n=>n.toLocaleString('en'),rowH=()=>setting('row',28);

/* ---- filter ---- */
const openedFolders=new Set(),CTRL=/Mac/.test(navigator.platform)?'Cmd':'Ctrl';
/* only this value of the filter, beside what the other filters have, and its songs begin. Without a key, all of them */
HD.playPick=(k,key)=>{absorb(k);const{pick,not}=HD.query,now=pick[k];if(key==null?now||not[k]:now?.size!==1||!now.has(key)||not[k]?.has(key)){if(key==null){delete pick[k];delete not[k]}else{pick[k]=new Set([key]);if(not[k]?.delete(key)&&!not[k].size)delete not[k]}requery()}
  const ss=present();if(ss.length)HD.play(ss,shuffle?Math.floor(Math.random()*ss.length):0)};
HD.panel('filter','Filter',(body,tools)=>{let parts=[];const words={},add=action(tools,'right addfilter','plus','Add another filter list');
  add.onclick=()=>menuUnder(add,Object.keys(FILTERS).filter(k=>known(k)&&!UI.facets.includes(k)).map(k=>({t:FILTERS[k].name,f:()=>change(()=>{UI.facets.push(k);UI.facet=k})})));
  const change=f=>{f();saveUI();build();requery()};
  const unlist=i=>change(()=>{const[k]=UI.facets.splice(i,1);delete HD.query.pick[k];delete HD.query.not[k]});
  /* a click picks at once. Only letting go waits, for it may be the first half of a double click, which plays. "was" is the last click, and p.from where Shift counts from */
  const LETGO=400;let letGo,was={};
  const click=(p,key,e)=>{clearTimeout(letGo);const{k}=p,now=chosen(k),again=e.detail>1&&was.k===k&&was.key===key;was={k,key};p.on=key;
    if(e.shiftKey&&key!=null){const at=x=>p.items.findIndex(o=>o.key===x),a=at(p.from),b=at(key);if(p.from!=null&&a>=0){absorb(k);HD.query.pick[k]=new Set(p.items.slice(Math.min(a,b),Math.max(a,b)+1).map(o=>o.key).filter(x=>x!=null&&!HD.query.not[k]?.has(x)));return requery()}}
    p.from=key;if(e.ctrlKey||e.metaKey)HD.setPick(k,key,true);else if(again){if(e.detail===2)HD.playPick(k,key)}
    else if(e.detail&&now?.size===1&&now.has(key))letGo=setTimeout(()=>{const x=chosen(k);if(x?.size===1&&x.has(key))HD.setPick(k,key)},LETGO);else HD.setPick(k,key)};
  /* the keys. The list is one stop for Tab, and the arrows go from name to name. After a click the list has the keys and not the name, so that Space still belongs to the player */
  const goTo=(p,i)=>{const o=p.items[i];if(!o)return;p.on=o.key;p.L.show(i);p.L.row(i)?.querySelector('.cut').focus({preventScroll:true})};
  const place=p=>{const i=p.items.findIndex(o=>o.key===p.on);if(p.on!==undefined&&i>=0)return i;const now=chosen(p.k);return Math.max(0,p.items.findIndex(o=>now?.has(o.key)))};
  const fold_=(p,key,open)=>{open?openedFolders.add(key):openedFolders.delete(key);paint()};
  const onKeys=(p,e)=>{if(e.altKey||(e.ctrlKey||e.metaKey)&&e.key!==' ')return;const i=place(p),o=p.items[i],n=p.items.length,page=Math.max(1,Math.floor(p.L.sc.clientHeight/nameH())-1),onRow=e.target!==p.L.sc,to={ArrowDown:i+1,ArrowUp:i-1,PageDown:i+page,PageUp:i-page,Home:0,End:n-1}[e.key];if(!o)return;
    if(to!=null)goTo(p,Math.max(0,Math.min(n-1,to)));else if(e.key==='Enter'){if(!e.repeat)HD.playPick(p.k,o.key)}else if(e.key===' '&&onRow){if(!e.repeat)click(p,o.key,{ctrlKey:e.ctrlKey,metaKey:e.metaKey,shiftKey:e.shiftKey,detail:0})}
    else if(p.k==='folder'&&onRow&&e.key==='ArrowRight'){if(o.kids&&!openedFolders.has(o.key))fold_(p,o.key,true);else if(o.kids)goTo(p,i+1)}
    else if(p.k==='folder'&&onRow&&e.key==='ArrowLeft'){if(o.kids&&openedFolders.has(o.key))fold_(p,o.key,false);else if(o.depth)goTo(p,p.items.findLastIndex((x,j)=>j<i&&x.depth<o.depth))}
    else return;e.preventDefault();e.stopPropagation()};
  const keysFor=p=>{const{sc}=p.L;sc.tabIndex=0;sc.setAttribute('role','group');sc.setAttribute('aria-label',FILTERS[p.k].name);sc.onkeydown=e=>onKeys(p,e);sc.onkeyup=e=>{if(e.key===' '&&e.target!==sc)e.preventDefault()};
    sc.onfocus=()=>{if(sc.matches(':focus-visible'))goTo(p,place(p))};sc.addEventListener('focusin',e=>{if(e.target===sc)return;sc.tabIndex=-1;p.L.each((r,o)=>{if(r.contains(e.target))p.on=o.key})});sc.addEventListener('focusout',()=>sc.tabIndex=0)};
  const line=(p,o)=>{const{k}=p,now=chosen(k),no=HD.query.not[k],on=o.key==null?!now&&!no:now?.has(o.key),r=el('div',null,null,'fr'+(on?' on':'')+(o.key==null?' all':no?.has(o.key)?' out':''));
    if(k==='folder'&&o.key!=null){r.style.paddingLeft=6+o.depth*14+'px';if(o.kids){const open=openedFolders.has(o.key);const t=put(el('button',null,r,'ic tog'),open?'down':'right',(open?'Close ':'Open ')+o.name);t.tabIndex=-1;t.onclick=e=>{e.stopPropagation();fold_(p,o.key,!open)}}else el('span',null,r,'nil')}
    if(o.key!=null&&o.of&&pane_.fbar)r.style.setProperty('--n',+(o.n/o.of).toFixed(4));
    if(o.key!=null&&cur&&keysOf(cur,k).includes(o.key))r.classList.add('plays_');
    const b=el('button',o.name,r,'cut');b.setAttribute('aria-pressed',!!on);b.tabIndex=-1;b.hint=o.key==null?'Double-click to play them all':'Double-click to play. '+CTRL+'+click to choose several';if(pane_.fnum)el('span',count(o.n),r,'m num');
    /* a finger has no Ctrl key, and a phone may have no long press */
    if(finger.matches&&o.key!=null&&!no?.has(o.key)&&now?.size&&(now.size>1||!now.has(o.key))){const has=now.has(o.key),a=put(el('button',null,r,'ic also_'),has?'x':'plus',(has?'Unpick ':'Also ')+o.name);a.tabIndex=-1;a.onclick=e=>{e.stopPropagation();clearTimeout(letGo);was={};HD.setPick(k,o.key,true)}}
    r.onclick=e=>{click(p,o.key,e);if(e.detail)p.L.sc.focus({preventScroll:true})};r.oncontextmenu=e=>{e.preventDefault();nameMenu(...where(e,r),k,o.key,b,true)};return r};
  /* under each other, beside each other, or one at a time with tabs. Without a heading, its buttons are in the first line */
  let had='';const form=()=>pane_.fput,bare=()=>P.filter.root.classList.contains('bare'),kept=()=>form()==='beside'?UI.wide:UI.tall,whichForm=()=>form()+bare();
  const build=()=>{had=whichForm();const tabbed=form()==='tabs',beside=form()==='beside',head=P.filter.head;if(!UI.facets.includes(UI.facet))UI.facet=UI.facets[0];tools.append(add);head.insertBefore(P.filter.more,P.filter.open);body.replaceChildren();body.classList.toggle('beside',beside);parts=[];UI.facets.forEach((k,i)=>{if(tabbed&&k!==UI.facet)return;const d=el('div',null,null,'sec'),what=FILTERS[k].name.toLowerCase(),bar=el('div',null,d),s=el(tabbed?'div':'select',null,bar,tabbed?'ptabs':'');
      if(tabbed)for(const x of UI.facets){const b=el('button',FILTERS[x].name,s,uses(x)?'has':'');b.setAttribute('aria-pressed',x===k);b.onclick=()=>{UI.facet=x;saveUI();build();paint();body.querySelector('.ptabs [aria-pressed=true]').focus({preventScroll:true})}}
      else{s.setAttribute('aria-label','Filter by');s.onpointerdown=s.onkeydown=()=>{s.selectedOptions[0].textContent=FILTERS[k].name};s.onblur=()=>p.d.isConnected&&nameList(p);for(const x in FILTERS)if(known(x)&&(x===k||!UI.facets.includes(x)))el('option',FILTERS[x].name,s).value=x;s.value=k;s.onchange=()=>change(()=>{delete HD.query.pick[k];delete HD.query.not[k];UI.facets[i]=s.value})}
      const p={k,d,s,items:[],get w(){return share_(k)},set w(v){kept()[k]=v}},input=el('input',null,bar),search=on=>{input.hidden=!on;s.hidden=on;nameList(p);look.setAttribute('aria-pressed',on);if(on)input.focus();else{input.value=words[k]='';fillList(p);look.focus({preventScroll:true})}};input.type='text';input.placeholder='Find: '+what;input.setAttribute('aria-label',input.placeholder);
      p.clear=put(el('button',null,bar,'ic clear_'),'x','Take this filter off');p.clear.onclick=()=>{HD.setPick(k,null);look.focus({preventScroll:true})};p.both=put(el('button',null,bar,'ic both_'),'both','');p.both.onclick=()=>HD.setBoth(k,!together(k));
      if(k!=='folder'){const o=el('button',null,bar,'ic order');const own=k==='rate'?'Highest first':FILTERS[k].first?FILTERS[k].first+' first':FILTERS[k].order?'Newest first':'A to Z';p.look=()=>{const most=(UI.by[k]==='other')===!!FILTERS[k].order;put(o,most?'most':'az',most?'Most songs first. Click for: '+own:own+'. Click for: Most songs first')};o.onclick=()=>{UI.by[k]=UI.by[k]==='other'?null:'other';saveUI();p.look();fillList(p)};p.look()}
      const look=put(el('button',null,bar,'ic find'),'find','Find in this list');look.onclick=()=>search(input.hidden);
      input.oninput=()=>{words[k]=input.value;fillList(p);p.L.sc.scrollTop=0};input.onkeydown=e=>{if(e.key==='Escape')search(false);else if(e.key==='Enter'){const o=p.shown[0];if(o&&HD.fold(input.value))HD.setPick(k,o.key)}else if(e.key==='ArrowDown'&&p.shown.length)goTo(p,p.items.indexOf(p.shown[0]));else return;e.preventDefault();e.stopPropagation()};
      input.value=words[k]||'';input.hidden=!input.value;s.hidden=!input.hidden;look.setAttribute('aria-pressed',s.hidden);
      if(bare()){paneHandle(bar,'filter');bar.hint=pane_.lock?'':'Drag to move this panel, double-click to fold it';if(!parts.length||beside){bar.append(add,P.filter.more)}}
      p.L=HD.rows(el('div',null,d,'mid'),nameH,o=>line(p,o));keysFor(p);p.letters=HD.strip(p.L,{word:what,first:()=>Math.max(0,p.L.top()-1),row:i=>i&&i+1,land:i=>p.L.row(i+1)?.querySelector('button').focus({preventScroll:true})});p.none=el('p','No '+what+' matches.',d,'none');const up=parts.at(-1);if(up)body.append(gap(beside?'x':'y',up,p,'w',up.d,d,measure));body.append(d);wide(d,p.w);parts.push(p)})};
  /* each list may grow until it shows all it has. A new list starts as tall as the others are on average */
  const share_=k=>{const all=kept();return all[k]>0?all[k]:mean(UI.facets.filter(x=>all[x]>0).map(x=>({w:all[x]})),'w')};
  const measure=()=>{const now=parts.map(p=>form()==='beside'?p.d.offsetWidth:p.d.offsetHeight);parts.forEach((p,i)=>{p.w=now[i];wide(p.d,now[i])})};
  const names=new Map(),named=(o,want)=>{let x=names.get(o.name);if(!x)names.set(o.name,x=index([o.name])+initials([o.name]));return want.every(w=>x.includes(w))};
  const tree=all=>{const has=new Set(all.map(o=>o.key.split('/').slice(0,-1).join('/')));return all.flatMap(o=>{const up=o.key.split('/').slice(0,-1);if(!up.every((_,i)=>openedFolders.has(up.slice(0,i+1).join('/'))))return[];return[{...o,depth:up.length,kids:o.key!==''&&has.has(o.key)}]})};
  /* the heading says what is picked, also when that is out of sight in a long list. A narrow one has no room for the name of the list too, which comes back while its menu is open */
  const ROOMY=340;
  const nameList=p=>{const{k,s}=p,now=[...chosen(k)||[]],no=[...HD.query.not[k]||[]],what=now.length>1?now.length+(together(k)?' together':' picked'):now.length?nameOf(k,now[0]):no.length>1?no.length+' left out':no.length?'not '+nameOf(k,no[0]):'',name=FILTERS[k].name;p.clear.hidden=!what||s.hidden;p.both.hidden=s.hidden||now.length<2||!MANY.includes(k);{const on=together(k);put(p.both,'both',on?'Songs with all of them together. Click for: any of them':'Songs with any of them. Click for: all of them together');p.both.setAttribute('aria-pressed',on)}
    if(s.tagName!=='SELECT')return;const o=s.selectedOptions[0];o.textContent=!what?name:p.d.clientWidth>=ROOMY?name+': '+what:what[0].toUpperCase()+what.slice(1);s.classList.toggle('uses_',!!what)};
  const fillList=p=>{const{k,L}=p,all=withPicked(k,HD.counts(k)),g=groups(k),most=Math.max(1,...all.map(o=>o.n)),want=HD.fold(words[k]||'').split(' ').filter(Boolean);for(const o of all)o.of=most;
    let list=all;if(UI.by[k]==='other'&&k!=='folder'){const rank=o=>g.get(o.key)?.rank??1e9;list=[...all].sort(FILTERS[k].order?(p,q)=>q.n-p.n||rank(p)-rank(q):(p,q)=>rank(p)-rank(q))}
    if(want.length){list=all.filter(o=>named(o,want.map(w=>' '+w)));if(!list.length)list=all.filter(o=>named(o,want));list=list.map(o=>({...o,depth:0}))}else if(k==='folder')list=tree(list);
    p.shown=list;p.none.hidden=!want.length||!!list.length;L.sc.hidden=!p.none.hidden;p.items=want.length?list:g.size||all.length?[{key:null,name:'All',n:all.all},...list]:[];L.set(p.items,true);if(!L.sc.contains(document.activeElement))L.sc.tabIndex=0;nameList(p);
    /* names have letters when they stand from A to Z */
    p.letters.set(!want.length&&!FILTERS[k].order&&UI.by[k]==='other'?list.length:0,()=>HD.letterMarks(list.map(o=>o.name)));
    /* as many rows as it has without other filters, so that picking something moves nothing */
    const n=k==='folder'?tree([...g.keys()].map(key=>({key}))).length:g.size;p.d.style.maxHeight=form()==='under'?Math.max(3,n+1)*nameH()+40+'px':''};
  /* on a phone the songs are not beside it */
  const shows=el('button','',body.parentNode,'btn go shows_');shows.onclick=()=>{filterShut();need('songs')};put(el('button',null,P.filter.head,'ic shut'),'x','Close').onclick=filterShut;
  const paint=()=>{shows.hidden=!finger.matches;if(finger.matches)shows.textContent='Show '+many(HD.view.length,'song');if(had!==whichForm())build();for(const p of parts)fillList(p);if(form()==='tabs')[...body.querySelectorAll('.ptabs button')].forEach((b,i)=>b.classList.toggle('has',uses(UI.facets[i])))};
  /* the names of the song that plays have a mark */
  HD.on('song',()=>{for(const p of parts)p.L.each((r,o)=>r.classList.toggle('plays_',o.key!=null&&!!cur&&keysOf(cur,p.k).includes(o.key)))});
  UI.facets=UI.facets.filter(known);UI.facets.length||(UI.facets=['c','dec']);build();
  return{paint,extras:()=>UI.facets.length>1?[{t:'Remove a list',i:'x',sub:()=>UI.facets.map((k,i)=>({t:FILTERS[k].name,f:()=>unlist(i)}))}]:[]}});

/* where songs can be dropped: at a place in Playing, on its button in the player bar, or on a playlist. Gives what lights up there, what is said beside the pointer, and what a drop does */
const dropOn=(at,v,ss,from)=>{const pane=at?.closest('.pane'),k=pane?.dataset.k,li=at?.closest('.li')?.o,done=(where,undo)=>HD.say('Added to '+where+': '+what(ss),undo);
  if(k==='queue'&&from!==queueList?.L.sc||at?.closest('#bq')){const r=k==='queue'&&at.closest('.qi'),b=r&&r.getBoundingClientRect(),below=r&&v.clientY>b.top+b.height/2;return{e:r||pane||$('bq'),c:r?below?'under':'over':'into',say:'to Playing',box:pane?.querySelector('.vs'),f:()=>done('the queue',HD.insert(ss,r?r.at+(below?1:0):queue.length))}}
  if(li?.kind==='new')return{e:at.closest('.li'),c:'into',say:'to a new playlist',f:()=>newList(ss)};
  if(li?.kind==='list'&&!(from===songList?.L.sc&&HD.query.source.kind==='list'&&HD.query.source.name===li.name))return{e:at.closest('.li'),c:'into',say:'to '+li.name,box:pane.querySelector('.vs'),f:()=>{const old=HD.store.get('lists',[]).find(l=>l.name===li.name)?.songs;HD.addToList(li.name,ss);done(li.name,()=>editList(li.name,l=>({...l,songs:old})))}}};
/* a row dragged with the mouse. Inside its own list drop(from, to) is called when it is let go somewhere else, and songs() are what it takes along to Playing or a playlist. still() is called after a press that was no drag */
function dragRow(e,sc,L,i,drop,songs,still){const hit=e.target.closest('button'),self=e.currentTarget;if(e.button||hit&&hit!==self||!drop&&e.pointerType==='touch')return;const x=e.clientX,y=e.clientY;let on=false,to=i,timer,place=null,held=null,ss=[];const clear=()=>{L?.each(r=>r.classList.remove('over','under'));place?.e.classList.remove(place.c);place=null};
  const carry=v=>{if(!held)return;const at=document.elementFromPoint(v.clientX,v.clientY);if(!(drop&&sc.contains(at)))place=ss.length&&dropOn(at,v,ss,sc)||null;place?.e.classList.add(place.c);held.textContent=what(ss)+(place?' '+place.say:'');held.classList.toggle('here',!!place);held.hidden=!!drop&&sc.contains(at);held.style.left=Math.min(v.clientX+14,innerWidth-held.offsetWidth-6)+'px';held.style.top=Math.min(v.clientY+16,innerHeight-held.offsetHeight-6)+'px'};
  const look=v=>{clear();to=i;carry(v);if(!drop)return;const r=document.elementFromPoint(v.clientX,v.clientY)?.closest('.vl>*');if(!r||!sc.contains(r))return;const b=r.getBoundingClientRect(),below=v.clientY>b.top+b.height/2,place=r.at+(below?1:0);r.classList.add(below?'under':'over');to=place>i?place-1:place};
  const move=v=>{if(!on){if(Math.hypot(v.clientX-x,v.clientY-y)<6)return;ss=(songs?.()||[]).filter(s=>!s.gone);if(!drop&&!ss.length)return;on=true;(sc||self).setPointerCapture(e.pointerId);document.body.classList.add('moving');if(ss.length){held=el('div',null,document.body);held.id='held'}}clearInterval(timer);look(v);
    /* near the end of a list it scrolls: the one the songs are over, or their own */
    const box=place?place.box:drop&&sc,b=box&&box.getBoundingClientRect(),by=!b?0:v.clientY<b.top+24?-14:v.clientY>b.bottom-24?14:0;if(by)timer=setInterval(()=>{box.scrollTop+=by;look(v)},30)};
  const end=v=>{for(const[t,f]of all)removeEventListener(t,f,true);clearInterval(timer);const there=place;clear();held?.remove();document.body.classList.remove('moving');const up=v.type==='pointerup';if(!on){if(up)still?.();return}
    /* the click that comes after a drag is none */const no=c=>{c.stopPropagation();c.preventDefault()};addEventListener('click',no,{capture:true,once:true});setTimeout(()=>removeEventListener('click',no,true));if(up&&there)there.f();else if(up&&drop&&to!==i)drop(i,to)},key=v=>{if(v.key==='Escape')end(v)},all=[['pointermove',move],['pointerup',end],['pointercancel',end],['keydown',key]];for(const[t,f]of all)addEventListener(t,f,true)}

/* ---- menus for songs and names ---- */
/* where a menu opens: at the pointer, or under the thing when a key opened it */
const where=(e,b)=>{const r=b.getBoundingClientRect();return[e.clientX||r.left+20,e.clientY||r.bottom]};
const playlistItems=ss=>()=>[{t:'New playlist…',i:'plus',f:()=>newList(ss)},null,...HD.store.get('lists',[]).map(l=>({t:l.name,f:()=>{HD.addToList(l.name,ss);HD.say('Added to '+l.name+': '+what(ss))}}))];
const what=ss=>ss.length===1?ss[0].t:many(ss.length,'song');
/* a page can't start the computer's file manager. It can show the folder in a new tab, or copy its path to paste there */
const folderURL=p=>new URL((p?enc(p):'.')+'/',location.href).href,folderPath=p=>{const u=decodeURIComponent(folderURL(p)).slice(0,-1).replace(/^file:/,'');return/^\/\/\/[A-Za-z]:/.test(u)?u.slice(3).replaceAll('/','\\'):u.startsWith('///')?u.slice(2):u.replaceAll('/','\\')};
const copy=async(text,done)=>{try{await navigator.clipboard.writeText(text);HD.say(done)}catch(e){await HD.ask('The browser would not copy this. Press Ctrl+C.',text)}};
const folderItems=p=>p==null||!IS_FILE?[]:[null,{t:'Open folder',f:()=>open(folderURL(p),'_blank','noopener')},{t:'Copy folder path',f:()=>copy(folderPath(p),'Copied: '+folderPath(p))}];
const filePath=s=>{if(!IS_FILE)return HD.source.kind==='http'?HD.source.rawUrl(within(s.al,s.f)):within(s.al,s.f);const f=folderPath(s.al.p);return f+(f.includes('\\')?'\\':'/')+s.f},fileItem=ss=>{const paths=ss.map(filePath),lbl=IS_FILE?'file path':HD.source.kind==='http'?'stream URL':'path';return{t:ss.length>1?'Copy '+ss.length+' '+lbl+'s':'Copy '+lbl,f:()=>copy(paths.join('\r\n'),paths.length>1?'Copied '+many(paths.length,lbl):'Copied: '+paths[0])}};
const offlineItems=(ss,o)=>HD.offline?.items(ss,o)||[];
const isTouch=()=>matchMedia('(pointer:coarse)').matches;
/* what can be left out of the menu of a song, in Settings */
const menuOff=()=>{const o=setting('menuoff',[]);return Array.isArray(o)?o:[]};
const MENUPARTS={list:'Add to a playlist',mix:'Start a mix',journey:'Journey from here…',dj:'Hand over to a DJ…',mute:'Don’t suggest',go:'Go to',file:'File and folder'};
const queueUp=ss=>{HD.addToQueue(ss);HD.say('Added to the queue: '+what(ss))},playAfter=ss=>{HD.playNext(ss);HD.say('Plays next: '+what(ss))};
/* "more" goes between the playing part and the names. "play" is for a list that goes on after the song */
function songMenu(x,y,all,from,play,more=[],word='Play'){const ss=all.filter(s=>!s.gone),s=ss[0];if(!s){if(more.length)HD.menu(x,y,more,from);return}const n=ss.length,off=new Set(menuOff()),part=(k,i)=>off.has(k)?[]:[{t:MENUPARTS[k],...i}];
  const guest=ss.some(s=>guestAlbums.has(s.al.p)),names=()=>[...guest?[]:[['al','Album',[s.al.p],1]],['c','Composer',s.c,2],['a','Singer',s.a,4]].flatMap(([k,label,names,n])=>[...new Set(names)].slice(0,n).map(v=>({t:label+': '+(k==='al'?s.al.t:v),f:()=>HD.only(k,v)})));
  HD.menu(x,y,[...n>1?[{head:many(n,'song')}]:[],{strip:[['play',word,n>1?'Play '+many(n,'song'):word,play||(()=>HD.play(ss,0))],['after','Play next','Play next',()=>playAfter(ss)],['queue','Queue','Add to the queue',()=>queueUp(ss)]]},{stars:ss},null,
    ...part('list',{i:'tolist',sub:playlistItems(ss)}),...guest?[]:offlineItems(ss),...n===1?[...part('mix',{i:'shuf',f:()=>HD.startMix(s)}),...part('journey',{i:'goto',f:()=>HD.openJourney(s)}),...part('dj',{i:'mic',f:()=>HD.openDJs(s)}),...s===cur?[{t:'Bookmark this moment',i:'edit',key:keyName(HD.KEYS.mark),f:HD.markNow},{t:drill?'Stop practising':'Practise a part…',i:'rep',key:keyName(HD.KEYS.practise),f:()=>HD.practise()}]:[]]:[],...guest?[]:part('mute',muteItem(ss)),...more,null,
    ...part('go',{i:'find',sub:names}),...guest?[]:part('file',{i:'folder',sub:()=>[...ss.every(q=>q.al===s.al)?folderItems(s.al.p).slice(1):[],fileItem(ss)]}),null,{t:'Change this menu…',i:'gear',f:()=>HD.settings('menus')}],from)}
/* a composer, a year, a folder: anything the filters know. "here" counts only what the other filters leave, as the list does */
function nameMenu(x,y,k,key,from,here){const v=here&&HD.view,ss=(key==null?v.map(r=>r.s):here?ordered().map(r=>r.s).filter(s=>passes(s,k)&&keysOf(s,k).includes(key)):HD.songs.filter(s=>keysOf(s,k).includes(key)).sort(inOrder)).filter(s=>!s.gone),name=key==null?'All':nameOf(k,key),out=HD.query.not[k]?.has(key);
  HD.menu(x,y,[{head:name+' · '+many(ss.length,'song')},...ss.length?[{strip:[['play','Play','Play '+many(ss.length,'song'),()=>{setMode('');HD.play(ss,0)}],['shuf','Shuffle','Shuffle',()=>{setMode('songs');HD.play(ss,Math.floor(Math.random()*ss.length))}],['queue','Queue','Add to the queue',()=>queueUp(ss)]]},null,{t:'Add to a playlist',i:'tolist',sub:playlistItems(ss)}]:[],
    ...key==null?[]:[null,...ROLES[k]?[{t:'About '+name,i:'person',f:()=>HD.openPerson(key)}]:[],...here&&!out&&chosen(k)?chosen(k).has(key)?chosen(k).size>1?[{t:'Unpick '+name,i:'x',f:()=>HD.setPick(k,key,true)}]:[]:[{t:'Also '+name,i:'plus',f:()=>HD.setPick(k,key,true)}]:[],{t:'Only '+name,i:'only',f:()=>HD.setOnly(k,key)},{t:(out?'Bring back ':'Leave out ')+name,i:'out',f:()=>HD.leaveOut(k,key)},...muteNameItem(k,key,name),...k==='al'&&albumAt(key)?pinItem('al:'+key):ROLES[k]?pinItem('who:'+key):[],null,...k!=='al'&&k!=='rate'?[{t:'Playlist that fills itself…',i:'rules',f:()=>editRule(null,{f:k,op:'is',v:k==='folder'?key:name},name)}]:[],...k==='folder'?folderItems(key).slice(1):[],{t:'Copy the name',i:'copy',f:()=>copy(name,'Copied: '+name)}]],from)}
/* for a button that adds songs */
HD.addMenu=(b,ss)=>menuUnder(b,[{t:'Play next',i:'after',f:()=>playAfter(ss)},{t:'Add to the queue',i:'queue',f:()=>queueUp(ss)},{t:'Add to a playlist',i:'tolist',sub:playlistItems(ss)}]);
/* the whole library, with nothing searched and nothing picked */
const allOfThem=()=>HD.query.source.kind==='library'&&!filtered()&&!HD.fold(HD.query.words);
const present=()=>HD.view.map(r=>r.s).filter(s=>!s.gone);

/* ---- songs ---- */
const sel=new Set();let anchor=-1,at=-1,songList=null; // sel holds places in the source, so a song that is there twice is two rows
HD.selected=()=>HD.view.filter(r=>sel.has(r.n));
const playRows=i=>{const v=HD.view,s=v[i]?.s,ss=v.map(r=>r.s);if(!s)return;s===cur&&!sounding()&&!s.gone&&resumes(ss)?HD.toggle():HD.play(ss,i)};
function playChosen(){const v=HD.view,i=v.findIndex(r=>sel.has(r.n)&&!r.s.gone);if(v.length)HD.play(v.map(r=>r.s),i<0?v.findIndex(r=>!r.s.gone):i)}
/* columns that take what they need, in letters. The others share the rest */
const SNUG={y:3.2,d:3.3,r:5.5,h:1.9,pl:4,n:5,ad:6.6,last:7};
/* how the songs stand. By album only while they are sorted by it and nothing is searched, since otherwise an album would come up again and again */
const songForm=()=>{const v=pane_.sview;return v==='album'&&!(HD.query.sort?.[0]==='al'&&!HD.fold(understood().words))?'table':v};
/* the number stands first when the song has no album beside it, and is no column of the table */
const NUMBER=['n',1,2.4],fixed=c=>c===NUMBER||UI.two.includes(c);
const columnsOf=()=>{const few=narrow.matches?UI.cols.filter(c=>['t','a','d','r'].includes(c[0])):[],all=few.length?few:UI.cols,form=songForm(),but=ks=>all.filter(c=>!ks.includes(c[0]));
  if(form==='two')return[...UI.two,...but(['t','a','al','y','c'])];if(form!=='album')return all;const l=but(['al','y']);return l.some(c=>c[0]==='n')?l:[NUMBER,...l]};
/* with little room the title comes first: the lesser columns go, one by one, and come back when there is room. room_ is the width that the columns share. A title that was made narrow by hand (c[2]) stays so */
const LESSER=['ad','last','pl','p','f','lab','q','g','act','dir','l','y','c','r','al'];let room_=0;
const isTitle=c=>c[0]==='t',needs=(l,title,other)=>{const em=setting('fs',13);return l.reduce((n,c)=>n+em*(SNUG[c[0]]?c[2]>0?c[2]:SNUG[c[0]]:isTitle(c)?title:other)+10,-10)};
const cols=()=>{let l=columnsOf();if(room_&&!narrow.matches)for(const k of LESSER){if(needs(l,12.5,6)<=room_)break;l=l.filter(c=>c[0]!==k)}return l};
const titleLeast=l=>{const em=setting('fs',13),t=l.find(isTitle);return!room_||!t||t[2]||needs(columnsOf(),16,6.5)<=room_?28:Math.max(28,Math.round(Math.min(16*em,.7*(room_-needs(l.filter(c=>SNUG[c[0]]),0,0)-10*l.filter(c=>!SNUG[c[0]]).length))))};
/* under a finger each has its singers under the title, in every form */
const songRow=()=>finger.matches?Math.max(48,Math.round((setting('fs',13)*2+2)*1.35)+14):songForm()==='two'?Math.max(Math.round(setting('fs',13)*2.8)+5,songH()+14):songH();
const goodCols=()=>{const had=new Set();UI.cols=UI.cols.filter(([k])=>COLUMNS[k]&&!had.has(k)&&had.add(k));if(!UI.cols.length)UI.cols=[['t',25],['a',24]];if(!COLUMNS[UI.sort[0]])UI.sort=['al',1]};goodCols();
HD.panel('songs','Songs',(body,tools)=>{goodCols();const info=el('span','',tools,'m cut info'),off=[],act=(n,label,c,f)=>{const b=action(tools,c,n,label,()=>f(b,present()));off.push(b)};
  act('play','Play these songs','play',(b,ss)=>{setMode('');if(ss.length)HD.play(ss,0)});act('shuf','Shuffle these songs','shuffle',(b,ss)=>{if(allOfThem()){const left=ss.length-ss.filter(isSong).length;HD.shuffleAll();if(left&&left<ss.length)HD.say('Shuffling '+many(ss.length-left,'song')+', without karaoke, themes and what is shorter than 100 seconds.');return}setMode('songs');if(ss.length)HD.play(ss,Math.floor(Math.random()*ss.length))});act('plus','Add these songs','add',(b,ss)=>ss.length&&HD.addMenu(b,ss));action(tools,'spot','spot','Show the song that plays (J)',()=>HD.spot());const fb=action(tools,'filter_','filter','Filter',()=>need('filter'));
  el('span',null,tools,'split');const cb=action(tools,'columns','cols','Choose the columns'),chips=el('div',null,body),hd=el('div',null,body,'hd');chips.id='chips';
  const grid=()=>{const l=cols(),least=titleLeast(l);return l.map(c=>SNUG[c[0]]?'minmax(0,'+(c[2]>0?c[2]:SNUG[c[0]])+'em)':'minmax('+(isTitle(c)?least:28)+'px,'+c[1]+'fr)').join(' ')},known=k=>(k!=='dir'&&k!=='act')||hasFilms;
  const redo=()=>{saveUI();head();L.redraw()},toggles=()=>Object.keys(COLUMNS).filter(known).map(k=>({t:COLUMNS[k].name+(UI.cols.some(c=>c[0]===k)&&columnsOf().some(c=>c[0]===k)&&!cols().some(c=>c[0]===k)?' (no room now)':''),on:UI.cols.some(c=>c[0]===k),f:()=>{const i=UI.cols.findIndex(c=>c[0]===k);if(i<0){UI.cols.push([k,10]);if(!cols().some(c=>c[0]===k)&&columnsOf().some(c=>c[0]===k))HD.say(COLUMNS[k].name+' will show when the window is wider.')}else if(UI.cols.length>1)UI.cols.splice(i,1);else HD.say('The last column has to stay.');redo()}}));
  cb.onclick=()=>menuUnder(cb,[{head:'The songs'},...PANECHOICES.sview.map(([v,t])=>({t,on:pane_.sview===v,f:()=>setPanes({sview:v})})),{t:'One line for all versions of a song',on:pane_.sone,f:()=>{setPanes({sone:!pane_.sone});seen=null;requery()}},null,{head:'Columns'},...toggles()]);
  /* what the buttons and the heads of the columns do, for a phone, which has no room for them */
  const onPhone=()=>{const q=HD.query,own=q.source.kind!=='library';return[{t:'Sort by',i:'most',sub:()=>[...own?[{t:'Its own order',on:!q.sort,f:()=>{q.sort=null;requery()}},null]:[],...Object.keys(COLUMNS).filter(known).map(k=>{const by=q.sort?.[0]===k;return{t:COLUMNS[k].name+(by?q.sort[1]>0?' ▴':' ▾':''),on:by,f:()=>HD.sortBy(k)}})]},
    {t:'Add these songs',i:'plus',f:()=>{const ss=present();if(ss.length)HD.addMenu(P.songs.more,ss)}},{t:'Show the song that plays',i:'spot',f:()=>HD.spot()},null]};
  /* to is a place among the columns that are shown */
  const moveCol=(c,to)=>{const all=cols(),i=all.indexOf(c);if(fixed(c)||to<0||to>=all.length)return;while(fixed(all[to]))to++;if(!all[to]||to===i)return;const near=all[to],l=UI.cols;l.splice(l.indexOf(c),1);l.splice(l.indexOf(near)+(to>i?1:0),0,c);redo()},wider=(c,by)=>{if(SNUG[c[0]])c[2]=(c[2]>0?c[2]:SNUG[c[0]])*by;else{c[1]*=by;if(isTitle(c))c[2]=1}redo()};
  const head=()=>{const sort=HD.query.sort;hd.replaceChildren();hd.style.gridTemplateColumns=grid();cols().forEach((c,i)=>{const C=COLUMNS[c[0]],d=el('div',null,hd),first=c===NUMBER,sorts=first?'al':c[0],by=sort?.[0]===sorts,still=fixed(c),b=el('button',null,d,'cut'+(by?' by':'')+(C.right?' r':'')),arrow=by?sort[1]>0?' ▴':' ▾':'';if(c[0]==='h'){b.append(ic('heart'));el('span',C.name,b,'sr');b.setAttribute('aria-label',C.name);b.classList.add('icon')}else b.textContent=(first?'#':c===UI.two[0]?'Song':C.name)+arrow;if(first)b.setAttribute('aria-label','By album'+arrow);b.hint=first?'By album. Click to turn the order round':(c[0]==='h'?C.name+'. ':'')+'Click to sort, '+(still?'':'drag to move, ')+'right-click for more';
      let dragged=false;b.onclick=e=>{if(!dragged)HD.sortBy(sorts);dragged=false;if(!e.detail)hd.children[i]?.querySelector('button').focus()};
      b.oncontextmenu=e=>{e.preventDefault();e.stopPropagation();const r=b.getBoundingClientRect();HD.menu(e.clientX||r.left,e.clientY||r.bottom,[...still?[]:[{t:'Move left',f:()=>moveCol(c,i-1)},{t:'Move right',f:()=>moveCol(c,i+1)}],...first?[]:[{t:'Wider',f:()=>wider(c,1.3)},{t:'Narrower',f:()=>wider(c,1/1.3)}],null,...toggles()],b)};
      if(narrow.matches)return;
      if(!still)b.onpointerdown=e=>{if(e.button)return;dragged=false;const x=e.clientX;let to=-1;b.setPointerCapture(e.pointerId);const clear=()=>{for(const o of hd.children)o.classList.remove('over','after')};
        b.onpointermove=v=>{if(!dragged&&Math.abs(v.clientX-x)<6)return;dragged=true;clear();const k=[...hd.children].findLastIndex(o=>o.getBoundingClientRect().left<=v.clientX),o=hd.children[Math.max(0,k)],r=o.getBoundingClientRect(),after=v.clientX>r.left+r.width/2;to=Math.max(0,k)+(after?1:0);o.classList.add(after?'after':'over')};
        b.onpointerup=b.onpointercancel=v=>{b.onpointermove=b.onpointerup=b.onpointercancel=null;clear();if(dragged){setTimeout(()=>dragged=false);if(v.type==='pointerup'&&to>=0)moveCol(c,to>i?to-1:to)}}};
      const all=cols();if(i<all.length-1&&!first){const g=el('i',null,d);g.onpointerdown=e=>{if(e.button)return;e.preventDefault();e.stopPropagation();g.setPointerCapture(e.pointerId);const n=all[i+1],o=e.clientX,em=parseFloat(getComputedStyle(hd).fontSize),wide=[...hd.children].map(x=>x.getBoundingClientRect().width),px=wide[i]+wide[i+1];
        /* shares become the widths on screen, so that only these two columns change */
        const flex=all.map((c,j)=>[c,wide[j]]).filter(([c])=>!SNUG[c[0]]),k=flex.reduce((s,[c])=>s+c[1],0)/flex.reduce((s,[,w])=>s+w,0);for(const[c,w]of flex)c[1]=w*k;const give=(c,w)=>{if(SNUG[c[0]])c[2]=w/em;else{c[1]=w*k;if(isTitle(c))c[2]=1}};
        g.onpointermove=v=>{const w=Math.max(.08*px,Math.min(.92*px,wide[i]+v.clientX-o));give(c,w);give(n,px-w);const t=hd.style.gridTemplateColumns=grid();L.each(r=>r.style.gridTemplateColumns=t)};g.onpointerup=g.onpointercancel=()=>{g.onpointermove=null;saveUI()}}}})};
  const paintRow=(e,r,i)=>{e.classList.toggle('sel',sel.has(r.n));e.setAttribute('aria-selected',sel.has(r.n));e.classList.toggle('now',r.s===cur);beats(e,r.s===cur);e.classList.toggle('bad',bad.has(r.s.i));const h=e.querySelector('.has_');if(h)h.textContent=(rate[r.s.i]?rate[r.s.i]+'★':'')+(fav.has(r.s.i)?'♥':'')};
  /* a line of text stands before the songs that only sound like the words, and the name of an album before its songs. Everything else counts the songs without these: rowOf is where a song stands, and songOf the song that stands there or comes next */
  let rowOf=null,songOf=null,form='table';const past=i=>rowOf&&i<rowOf.length?rowOf[i]:i,moreSung=()=>{sungToo=true;requery()},mid=el('div',null,body,'mid');
  const albumHead=g=>{const a=g.album,small=finger.matches,high=!small&&pane_.ahead==='high',H=songRow(),e=el('div',null,null,'ah'+(high?' high':small?' sm_':'')),year=(a?.y||'').slice(0,4),by=list(a?.by||[]);e.setAttribute('role','row');e.album=a;e.hint='Click to select its songs, double-click to play them';if(high)e.style.setProperty('--ah',2*H+'px');
    HD.cover(a||{t:'?'},small?40:high?Math.min(56,2*H-10):Math.min(34,H-4),e);const t=el('div',null,e,'cut');el('b',a?.t||'No album',t,small?'cut':'');if(small)el('div',[year,by,many(g.n,'song')].filter(Boolean).join(' · '),t,'m s cut');const more=small?'':[year,by].filter(Boolean).join(' · ');if(more)el(high?'div':'span',(high?'':' · ')+more,t,high?'m cut':'m');if(!small)el('span',many(g.n,'song')+' · '+long(g.d),e,'m num');for(const c of e.children)if(!c.matches('.cov'))c.setAttribute('role','gridcell');
    const all=()=>{const v=HD.view;sel.clear();for(let i=g.from;i<g.from+g.n;i++)if(v[i])sel.add(v[i].n);anchor=at=g.from;marks();if(v[g.from])HD.about(v[g.from].s)};e.onpointerdown=v=>{if(v.target.closest('.rnd')||v.button!==0&&v.button!==2)return;all();dragRow(v,L.sc,L,0,null,()=>HD.selected().map(r=>r.s))};e.ondblclick=v=>v.target.closest('.rnd')||playRows(g.from);e.oncontextmenu=v=>{v.preventDefault();rowMenu(v.clientX,v.clientY)};return e};
  const R=HD.rows(mid,songRow,(r,j)=>{const lone=t=>{const d=el('div',null,null,'lh alike'),c=el('span',t,d);d.setAttribute('role','row');c.setAttribute('role','gridcell');return d};if(r.more){const d=lone();el('button',r.more,d.firstChild,'nm').onclick=moreSung;return d}if(r.head)return lone(r.head);if(r.album!==undefined)return albumHead(r);if(r.under){const d=el('div',null,null,'nil_');d.setAttribute('role','presentation');return d}
    const i=songOf?songOf[j]:j,s=r.s,small=finger.matches,two=form==='two'&&!small,line=pane_.sline,e=el('div',null,null,'tr'+(line==='stripes'&&i%2?' odd':line==='lines'?' ul':'')+(s.gone?' gone':'')+(two?' two_':small?' sm_':''));if(!small)e.style.gridTemplateColumns=grid();e.setAttribute('role','row');e.id='song'+i;e.setAttribute('aria-rowindex',j+1);e.at=i;e.song=s;
    const withLine=(t,d=t)=>{if(found&&s.sung_===found){const l=sungLine(...s.line_);el('span',' · '+l,t,'m');if(TAMIL.test(l))d.hint=HD.latin(l)}};
    /* two lines and nothing to press by mistake. The stars and the heart are in the menu */
    if(small){const own=form==='album';if(own)el('div',String(COLUMNS.n.of(r)),e,'nr m num');else if(pane_.scov)HD.cover(s.al,40,e);const d=el('div',null,e,'both_'),t=el('div',s.t,d,'cut t');t.dataset.c='t';if(s.gone)t.hint='No longer in the library';withLine(t);const w=el('div',null,d,'who_ m s');for(const x of[list(s.a),!own&&s.al?.t].filter(Boolean))el('span',x,w,'cut');el('span','',e,'has_');el('span',COLUMNS.d.of(r),e,'m num')}
    else for(const c of cols()){const k=c[0],d=el('div',null,e);d.dataset.c=k;if(k==='r'||k==='h'){if(!s.gone)k==='r'?stars(s,d):heart(s,d);continue}const v=String(COLUMNS[k].of(r));
      if(two&&k==='t'){d.className='ta';if(pane_.scov)HD.cover(s.al,Math.min(34,songRow()-6),d);const t=el('div',null,d,'both_'),b=el('div',v,t,'cut t');withLine(b,d);el('div',list(s.a)||'\u00a0',t,'m s cut')}
      else if(two&&k==='al'){el('div',v,d,'cut');el('div',[(s.al?.y||'').slice(0,4),list(s.c||[])].filter(Boolean).join(' · ')||'\u00a0',d,'m s cut')}
      else if(k==='al'){d.className='ta';if(pane_.scov)HD.cover(s.al,Math.min(34,songRow()-4),d);el('span',v,d,'cut')}else{d.textContent=v;d.className='cut'+(COLUMNS[k].right?' r num':'')+(form==='album'&&k==='n'?' nr m':'');if(k==='t'&&s.gone)d.hint='No longer in the library';if(k==='t')withLine(d)}}
    e.onpointerdown=v=>{if(v.target.closest('button'))return;/* several that are selected stay so until it is clear that this is no drag */const many_=!v.shiftKey&&!v.ctrlKey&&!v.metaKey&&sel.size>1&&sel.has(r.n);if(!many_&&!(v.button===2&&sel.has(r.n)))pick(i,v.shiftKey,v.ctrlKey||v.metaKey,true);
      dragRow(v,L.sc,L,i,HD.query.source.kind==='list'?(a,b)=>{if(ownOrder())moveTo(a,b)}:null,()=>HD.selected().map(r=>r.s),many_?()=>pick(i,false,false,true):null)};e.onclick=v=>{if(v.pointerType==='touch'&&!v.target.closest('button'))playRows(i)};e.ondblclick=v=>v.target.closest('button')||playRows(i);e.oncontextmenu=v=>{v.preventDefault();if(!sel.has(r.n))pick(i,false,false,true);rowMenu(v.clientX,v.clientY)};
    if(!IS_FILE&&HD.offline?.has(s.i))e.classList.add('dl_');
    /* the list is one stop for the Tab key, and what these do is in the menu of the song too */
    for(const c of e.children)if(!c.matches('.cov'))c.setAttribute('role','gridcell');for(const b of e.querySelectorAll('button'))b.tabIndex=-1;const mc=el('span',null,e,'cell_');mc.setAttribute('role','gridcell');
    const mb=put(el('button',null,mc,'ic rowm'),'dots','More options for '+s.t);mb.tabIndex=-1;mb.onclick=v=>{v.stopPropagation();pick(i,false,false,true);const q=mb.getBoundingClientRect();rowMenu(q.left,q.bottom)};
    paintRow(e,r);return e},r=>HD.query.source.kind==='list'?r.s||r.album||r:null);
  /* where to scroll for a song: the first of an album comes with its name */
  const begin=i=>{let j=past(i);if(form==='album')while(j>0&&songOf[j-1]===i)j--;return j};
  const L={sc:R.sc,top:()=>{const j=R.top();return songOf?songOf[Math.min(j,songOf.length-1)]??j:j},go:i=>R.go(begin(i)),each:f=>R.each((e,r)=>e.at==null||f(e,r,e.at)),row:i=>R.row(past(i)),show:(i,middle)=>{if(!middle)R.show(begin(i));R.show(past(i),middle)},redraw:()=>R.redraw(),
    set(v,stay){const now=songForm(),turned=now!==form&&stay&&v.length?L.top():null,parts=v.parts||[];form=now;mid.dataset.form=form;rowOf=songOf=null;let all=v;
      if(form==='album'&&v.length||parts.length||inLyrics&&v.length){all=[];rowOf=new Int32Array(v.length);songOf=[];const put_=(x,i)=>{all.push(x);songOf.push(i)},twice=pane_.ahead==='high'&&!finger.matches;let g=null,n=0;
        v.forEach((r,i)=>{for(;n<parts.length&&parts[n][0]===i;n++)put_({head:parts[n][1]},i);if(form==='album'){if(!g||g.album!==(r.s.al||null)){g={album:r.s.al||null,from:i,n:0,d:0};put_(g,i);if(twice)put_({under:true},i)}g.n++;g.d+=r.s.d||0}rowOf[i]=all.length;put_(r,i)});
        if(inLyrics)put_({more:inLyrics===-2?'Looking in the lyrics…':inLyrics<0?'Look in the lyrics too':'Show '+many(inLyrics,'more song')+' with this in the lyrics'},v.length)}
      R.set(all,stay);if(turned!=null)L.go(turned)}};
  const letters=HD.strip(L,{word:'song',changed:w=>hd.style.setProperty('--strip',w+'px'),land:i=>pick(i)});
  let was_='';new ResizeObserver(()=>{const w=L.sc.clientWidth-22;if(w<50||w===room_)return;room_=w;const g=grid();if(g!==was_&&!hd.hidden){head();L.redraw()}was_=g}).observe(L.sc);
  L.sc.tabIndex=0;L.sc.setAttribute('role','grid');L.sc.firstChild.setAttribute('role','rowgroup');L.sc.setAttribute('aria-label','Songs');L.sc.setAttribute('aria-multiselectable',true);
  const marks=()=>L.each(paintRow);
  const pick=(i,shift,ctrl,mouse)=>{const v=HD.view,r=v[i];if(!r)return;if(shift&&anchor>=0){sel.clear();for(let j=Math.min(anchor,i);j<=Math.max(anchor,i);j++)if(v[j])sel.add(v[j].n)}else{if(ctrl)sel.has(r.n)?sel.delete(r.n):sel.add(r.n);else{sel.clear();sel.add(r.n)}anchor=i}at=i;if(!mouse)L.show(i);marks();L.sc.setAttribute('aria-activedescendant','song'+i);HD.about(r.s)};
  const rowMenu=(x,y)=>{const rs=HD.selected();if(rs.length)songMenu(x,y,rs.map(r=>r.s),L.sc,rs.length===1?()=>playRows(HD.view.indexOf(rs[0])):null,listItems(rs))};
  L.sc.onkeydown=e=>{const n=HD.view.length,page=Math.max(1,Math.floor(L.sc.clientHeight/songRow())-1),to={ArrowDown:at+1,ArrowUp:at-1,PageDown:at+page,PageUp:at-page,Home:0,End:n-1}[e.key];if(!n||e.metaKey)return;
    if(e.altKey){if(!moveRow(e.key))return}else if(to!=null)pick(Math.max(0,Math.min(n-1,to)),e.shiftKey);else if(e.key==='Enter')playRows(at);else if(e.key.toLowerCase()==='a'&&e.ctrlKey){for(const r of HD.view)sel.add(r.n);marks()}
    else if(/^[0-5]$/.test(e.key)&&!e.ctrlKey&&sel.size)HD.rate(HD.selected().map(r=>r.s).filter(s=>!s.gone),+e.key);else if(e.key==='Delete'&&sel.size)dropRows(HD.selected());else if(e.key==='ContextMenu'||e.key==='F10'&&e.shiftKey){const r=(L.row(at)||L.sc).getBoundingClientRect();rowMenu(r.left+60,r.top+20)}else return;e.preventDefault();e.stopPropagation()};
  const none=nothing(body);let was;
  const paint=()=>{const v=HD.view,q=HD.query,key=JSON.stringify([q.source,q.words,q.sort,...[q.pick,q.not].map(o=>Object.entries(o).map(([k,x])=>[k,...x]))]),same=key===was;was=key;
    if(!same){const here=new Set(v.map(r=>r.n));for(const n of sel)if(!here.has(n))sel.delete(n);anchor=at=v.findIndex(r=>sel.has(r.n))}
    head();L.sc.hidden=!v.length;hd.hidden=!v.length||finger.matches;fb.setAttribute('aria-pressed',!!filtered());v.length?none.say():none.say(...emptyState());L.set(v,same);L.sc.setAttribute('aria-rowcount',v.length);if(at<0)L.sc.removeAttribute('aria-activedescendant');
    /* a rating or a play that has changed since the list was sorted does not move the song, so the strip goes by the values of then */
    letters.set(q.sort&&!v.parts?v.length:0,()=>columnMarks(...q.sort,v.map(r=>v.values.get(r))));const some=v.some(r=>!r.s.gone);for(const b of off)b.disabled=!some;const bySung=v.filter(r=>found&&r.s.sung_===found).length;info.textContent=v.length?many(v.length,'song')+(bySung?' · '+count(bySung)+' by the lyrics':'')+' · '+long(sum(v.map(r=>r.s))):'No songs';
    chips.replaceChildren();sourceChip(chips);for(const k in q.pick)for(const key of q.pick[k]){const b=el('button',chipName(k,key),chips,'chip');b.append(ic('x'));b.hint='Remove this filter';b.onclick=()=>HD.setPick(k,key,true);if(ROLES[k]&&HD.songs.length){const p=el('button','About '+nameOf(k,key),chips,'chip who_');p.prepend(ic('person'));p.hint='Years, partners, albums, and what you have not played';p.onclick=()=>HD.openPerson(key)}}for(const k in q.not)for(const key of q.not[k]){const b=el('button',FILTERS[k].alone?'Not: '+nameOf(k,key):FILTERS[k].name+': not '+nameOf(k,key),chips,'chip');b.append(ic('x'));b.hint='Bring it back';b.onclick=()=>HD.leaveOut(k,key)}askedChips(chips)};
  songList={L,marks,pick,letters};return{paint,onPhone}});
watchers.push(k=>{if(finger.matches&&(k==='rate'||k==='fav'))songList?.marks()});
/* back to the song that plays, in the list it is in now or else among all songs */
HD.spot=()=>{if(!cur||cur.gone)return HD.say('Play a song first.');if(guestAlbums.has(cur.al?.p))return HD.say('This song is not in your library. It was opened from a file.');need('songs');const find=()=>HD.view.findIndex(r=>r.s===cur);let i=find();if(i<0){HD.setSource({kind:'library'});i=find()}if(i<0)return HD.say('This song is in a folder that is not shown now.');
  const{L}=songList;L.show(i,true);const r=L.row(i);if(!r)return;r.classList.remove('ring');r.offsetWidth;r.classList.add('ring');setTimeout(()=>r.classList.remove('ring'),1600)};
/* what a playlist adds to the Songs panel */
const inList=()=>HD.query.source.kind==='list';
const ownOrder=()=>{if(inList()&&!HD.query.sort&&!found&&!filtered())return true;if(inList())HD.say("To move songs, go back to the playlist's own order: click the sorted column until its arrow is gone, and remove any filter or search.");return false};
function moveTo(from,to){if(to<0||to>=HD.view.length)return;sel.clear();sel.add(to);anchor=at=to;HD.moveInList(HD.query.source.name,from,to);songList.L.show(to)}
function moveRow(key){const d={ArrowUp:-1,ArrowDown:1}[key];if(!d||!inList())return false;if(at>=0&&ownOrder())moveTo(at,at+d);return true}
function dropRows(rs){if(!inList()||!rs.length)return;const{name}=HD.query.source,old=HD.store.get('lists',[]).find(l=>l.name===name).songs;sel.clear();HD.removeFromList(name,rs.map(r=>r.n));HD.say('Removed '+what(rs.map(r=>r.s))+' from '+name+'.',()=>editList(name,l=>({...l,songs:old})))}
const listItems=rs=>HD.query.source.name===SKIPPED?[{t:'Forget the skips',i:'x',f:()=>{const old=skips;for(const r of rs)setSkips(r.s,()=>0);HD.say('Forgot the skips of '+what(rs.map(r=>r.s))+'.',()=>HD.store.change('skips',()=>old))}}]:!inList()?[]:[...rs.length===1?[{t:'Move up',i:'up',f:()=>moveRow('ArrowUp')},{t:'Move down',i:'down',f:()=>moveRow('ArrowDown')}]:[],{t:'Remove from this playlist',i:'x',key:'Delete',f:()=>dropRows(rs)}];
function sourceChip(par){const{kind,name}=HD.query.source;if(kind==='library')return;const b=el('button',({smart:'Smart list: ',rule:'Rules: '}[kind]||'Playlist: ')+name,par,'chip src');b.append(ic('x'));b.hint='Back to all songs';b.onclick=()=>HD.setSource({kind:'library'})}
/* icon, text and buttons for the Songs and Albums panels when nothing is left */
const allSongs=['Show all songs',()=>HD.setSource({kind:'library'})];
function emptyState(){const q=HD.query,{kind,name}=q.source,words=HD.fold(q.words)&&q.words.trim(),picks=filtered();
  if(words&&looksInLyrics())return['find','No name matches. Looking in the lyrics…'];
  if(rows().length){const t=words?'Nothing matches “'+words+'”'+(picks?' with these filters.':'.'):picks>1?'No song here matches all of these filters.':'No song here matches this filter.';
    return['find',t,...words?[['Clear the search',()=>HD.setWords('')]]:[],...picks?[['Clear the filters',()=>{q.pick={};q.not={};requery()}]]:[]]}
  if(kind==='library')return['note','There are no songs here. Run build_player.py to read your music folder.'];
  if(kind==='rule')return['rules',noMatch(name),['Edit the rules',()=>editRule(rules().find(r=>r.name===name))],allSongs];
  if(kind==='list')return['note','This playlist is empty. Right-click songs to add them.',allSongs];
  return{Favourites:['heart','Press the heart on a song to keep it here.',allSongs],'Never played':['note','You have played every song.',allSongs],[SKIPPED]:['next','Songs you skip twice or more, before they are half over, are listed here. They also come up less in mixes and shuffle.',allSongs],[MARKED]:['edit','Press T while a song plays to bookmark that moment. Such songs are kept here.',allSongs]}[name]||(CHECKS[name]?['note','There are no such songs any more.',allSongs]:['note','Songs appear here after you play them.',allSongs])}

/* ---- one cover for all versions ---- pressings of one album that share at least half of the songs of the smaller one. Two discs of an album are not versions of each other */
const pressings=()=>groupCache.pressings??=(()=>{const m=new Map();for(const[,all]of works()){if(all.length<2)continue;const has=all.map(a=>new Set(a.s.map(s=>bare(s.t)))),sets=[];
    all.forEach((a,i)=>{const near=sets.filter(l=>l.some(j=>{let n=0;for(const t of has[j])if(has[i].has(t))n++;return n*2>=Math.min(has[i].size,has[j].size)})),one=[i,...near.flat()];for(const l of near)sets.splice(sets.indexOf(l),1);sets.push(one)});
    for(const l of sets)if(l.length>1){const as=l.map(i=>all[i]).sort(better);for(const a of as)m.set(a,as)}}return m})();
/* the best one first: with most songs, then with the most detail, then one that says where it is from */
const detail=a=>{const m=/^(\d+)-([\d.]+)$/.exec(a.q||'');return m?m[1]*m[2]:/^[\d.]+$/.test(a.q||'')?1:0},better=(p,q)=>q.s.length-p.s.length||detail(q)-detail(p)||/- UNK\b/.test(p.p)-/- UNK\b/.test(q.p)||!!q.c-!!p.c||byName(p,q);
HD.pressingsOf=a=>pressings().get(a)||[];
/* where it is from, how good, and how many songs */
const aboutPressing=a=>[a.s[0]?sourceOf(a.s[0]):'',quality(a.q),many(a.s.length,'song')].filter(Boolean).join(' · ');
const pressingItems=a=>{const all=HD.pressingsOf(a);return all.length<2?[]:[{t:'Versions of this album',i:'albums',sub:()=>all.map(q=>({t:aboutPressing(q),on:HD.query.pick.al?.has(q.p),f:()=>HD.only('al',q.p)}))},null]};

/* ---- albums ---- */
const byName=(p,q)=>compare(p.t,q.t)||compare(p.p,q.p),ALBUMSORTS={'A to Z':byName,'Newest first':(p,q)=>(q.y||0)-(p.y||0)||byName(p,q),'Oldest first':(p,q)=>(p.y||9999)-(q.y||9999)||byName(p,q),'Recently added':(p,q)=>(q.m||0)-(p.m||0)||byName(p,q)};
/* eight ground/letter pairs for album spines, each with contrast >= 4.5 */
const SPINES=[['#8d2016','#fff4e0'],['#e7dcc0','#3a2412'],['#23262d','#f3d9a0'],['#236138','#f3f7e6'],['#1d3557','#f1f5f9'],['#d9a441','#241709'],['#5c2751','#f7edf5'],['#155e63','#eef9f9']];
const spineOf=p=>{let h=0;for(let i=0;i<p.length;i++)h=(h*31+p.charCodeAt(i))|0;return SPINES[Math.abs(h)%SPINES.length]};
/* a cover with two lines. What a click does is up to the panel */
const albumTile=(a,par,second,name=a.t)=>{const b=el('button',null,par,'al');b.album=a;b.hint='Click for its songs, double-click to play';b.onpointerdown=e=>dragRow(e,null,null,0,null,()=>a.s);HD.cover(a,0,b);const n=el('div',name,b,'t cut');if(name!==a.t)n.hint='On the album '+a.t;el('div',second,b,'m cut');
  b.oncontextmenu=e=>{e.preventDefault();const q=b.getBoundingClientRect();songMenu(e.clientX||q.left+20,e.clientY||q.top+20,a.s,b,null,pressingItems(a))};return b};
let albumLetters=null;
HD.panel('albums','Albums',(body,tools)=>{const info=el('span','',tools,'m info'),order=el('select',null,tools,'right'),size=el('input',null,tools),spine=()=>pane_.aword==='spine',under=()=>pane_.aword==='under'?1+(pane_.ayear||pane_.aby):0;order.setAttribute('aria-label','Order of the albums');for(const k in ALBUMSORTS)el('option',k,order).value=k;if(!ALBUMSORTS[UI.albums])UI.albums='A to Z';order.value=UI.albums;order.onchange=()=>{UI.albums=order.value;saveUI();paint()};
  size.type='range';size.min=80;size.max=260;size.dataset.notch=10;size.value=UI.tile;fill(size);size.setAttribute('aria-label','Cover size');let all=[],w=130,across=1,ranks={};
  const L=HD.rows(el('div',null,body,'mid'),()=>spine()?Math.round(setting('fs',13)*1.4)+10:w+under()*Math.round(setting('fs',13)*1.4)+(under()?5:0)+(pane_.agap>4?9:4),row=>{const sp=spine(),r=el('div',null,null,'gr w-'+pane_.aword);r.style.gap=pane_.agap+'px';r.style.gridTemplateColumns='repeat('+across+',minmax(0,1fr))';for(const i of row){const a=all[i];let b;
      if(sp){const[bg,fg]=spineOf(a.p||a.t);b=el('button',null,r,'al sp');b.album=a;b.hint='Click for its songs, double-click to play';b.style.setProperty('--sc',bg);b.style.setProperty('--sf',fg);b.onpointerdown=e=>dragRow(e,null,null,0,null,()=>a.s);
        b.oncontextmenu=e=>{e.preventDefault();const q=b.getBoundingClientRect();songMenu(e.clientX||q.left+20,e.clientY||q.top+20,a.s,b)};
        el('span',a.t,b,'t cut');if(pane_.aby&&a.by?.length)el('span',list(a.by),b,'spb cut');if(pane_.ayear&&a.y)el('span',(a.y||'').slice(0,4),b,'spy num')}
      else{b=albumTile(a,r,[pane_.ayear&&a.y,pane_.aby&&list(a.by)].filter(Boolean).join(' · '));const n=pane_.aone?HD.pressingsOf(a).length:0;if(n>1){const v=el('span',n+' versions',b.querySelector('.cov'),'vers_');v.hint='Right-click to choose another version'}if(!pane_.ayear&&!pane_.aby)b.lastChild.remove();if(pane_.aword==='none')b.setAttribute('aria-label',a.t)}
      b.tabIndex=-1;b.classList.toggle('on',!!HD.query.pick.al?.has(a.p));b.at=i;
      b.onclick=e=>{/* its songs may be on another panel */if(phone.matches||tablet.matches&&!HD.ui.shown('songs')){HD.query.pick.al=new Set([a.p]);need('songs');return requery()}if(e.detail===2){HD.query.pick.al=new Set([a.p]);requery();HD.play(a.s,0)}else HD.setPick('al',a.p,e.ctrlKey);focus(i,!e.detail)}}return r});
  const focus=(i,really=true)=>{if(!really)return;L.show(Math.floor(i/across));[...L.sc.querySelectorAll('.al')].find(b=>b.at===i)?.focus({preventScroll:true})};
  /* one stop for the Tab key, and the arrows go from cover to cover */
  let last_=-1;L.sc.tabIndex=0;L.sc.setAttribute('role','group');L.sc.setAttribute('aria-label','Albums');L.sc.onfocus=()=>{if(!L.sc.matches(':focus-visible'))return;const top=L.top()*across,rows_=Math.ceil(L.sc.clientHeight/(L.row(L.top())?.offsetHeight||1))*across;focus(last_>=top&&last_<top+rows_?last_:Math.min(top,all.length-1))};
  L.sc.addEventListener('focusin',e=>{if(e.target===L.sc)return;L.sc.tabIndex=-1;if(e.target.at!=null)last_=e.target.at});L.sc.addEventListener('focusout',()=>L.sc.tabIndex=0);
  L.sc.onkeydown=e=>{const i=document.activeElement?.at;if(e.key==='Enter'&&i!=null&&!e.altKey&&!e.ctrlKey&&all[i]){e.preventDefault();e.stopPropagation();HD.query.pick.al=new Set([all[i].p]);requery();HD.play(all[i].s,0);return}
    const to=i==null||e.altKey||e.ctrlKey?null:{ArrowLeft:i-1,ArrowRight:i+1,ArrowUp:i-across,ArrowDown:i+across}[e.key];if(to==null)return;e.preventDefault();e.stopPropagation();if(all[to])focus(to)};
  const flow=()=>{const W=L.sc.clientWidth-20;if(W<50)return;const g=pane_.agap;across=Math.max(1,Math.floor((W+g)/((spine()?300:+size.value)+g)));w=(W-g*(across-1))/across;const rs=[];for(let i=0;i<all.length;i+=across)rs.push(Array.from({length:Math.min(across,all.length-i)},(_,k)=>i+k));L.set(rs,true)};
  /* the row counts for the letter of its last album, so that no letter is passed over */
  const letters=albumLetters=HD.strip(L,{word:'album',first:()=>Math.min(all.length,(L.top()+1)*across)-1,row:i=>Math.floor(i/across),changed:()=>flow(),land:focus}),lay=()=>{flow();letters.fit()};
  new ResizeObserver(lay).observe(body);size.oninput=()=>{UI.tile=+size.value;saveUI();lay()};
  const none=nothing(body);
  const paint=()=>{if(+size.value!==UI.tile){size.value=UI.tile;fill(size)}HD.view;const found=new Set();for(const{s}of rows())if(s.al&&passes(s,'al'))found.add(s.al);const by=groupCache['albums'+UI.albums]??=new Map([...HD.albums].sort(ALBUMSORTS[UI.albums]).map((a,i)=>[a,i]));/* of the versions that are found only the best one is there, or the one that was picked */const picked=HD.query.pick.al;all=[...found].filter(a=>{if(!pane_.aone)return true;const l=HD.pressingsOf(a).filter(q=>found.has(q));return l.length<2||(l.find(q=>picked?.has(q.p))||l[0])===a}).sort((p,q)=>by.get(p)-by.get(q));info.textContent=all.length?many(all.length,'album'):'No albums';all.length?none.say():none.say(...emptyState());L.sc.hidden=!all.length;all.length?flow():L.set([]);const o=UI.albums;letters.set(all.length,()=>o==='A to Z'?HD.letterMarks(all.map(a=>a.t)):o==='Recently added'?dateMarks(all.map(a=>a.m)):stepMarks(all.map(a=>a.y),decade))};
  /* a narrow panel has no room for the slider beside the order */
  const sized=n=>{UI.tile=Math.max(80,Math.min(260,UI.tile+n));saveUI();paint()};
  return{paint,extras:()=>size.offsetWidth?[]:[{t:'Cover size',i:'albums',sub:()=>[{t:'Larger',f:()=>sized(40)},{t:'Smaller',f:()=>sized(-40)}]}]}});

/* ---- details ---- */
/* a song that was picked stays while others play, until one is played by hand (picked_ is in 2-play.js) */
let shownSong=null;HD.about=s=>{shownSong=s;picked_=!!s&&s!==cur;HD.refresh('details')};HD.onLibrary(()=>{shownSong=null;picked_=false;lyricsOf=null});
/* place of the first song of Side B, or 0 when there are no sides */
HD.sides=all=>{if(!all||all.length<4||all.some(q=>!(q.d>0)||q.k>1)||new Set(all.map(q=>q.k||1)).size>1)return 0;const total=all.reduce((n,q)=>n+q.d,0);let best=0,diff=Infinity,a=0;
  for(let i=1;i<all.length;i++){a+=all[i-1].d;const d=Math.abs(total-2*a);if(d<diff){diff=d;best=i}}return best};
/* albums with songs by the same composer, or by the same singer when there is none. One pressing of each film, in an order that stays the same for this album */
const moreBy=s=>{const f=s.c.length?'c':'a',name=s[f][0];if(!name)return null;const key=keyOf(name),own=HD.fold(s.al.t);
  const all=works().map(([al])=>al).filter(al=>HD.fold(al.t)!==own&&al.s.some(q=>keysOf(q,f).includes(key)));return all.length?{f,name,all:HD.draw(all,40,s.al.p)}:null};
/* a line of the songs of an album */
const lineH=()=>finger.matches?40:Math.round(setting('fs',13)*1.4)+6;
HD.panel('details','Details',(body,tools)=>{const d=el('div',null,body);d.id='det';d.tabIndex=0;let parts=null,size='';const back=el('button',null,tools,'btn right backto');back.append(ic('spot'),el('span','Back to what plays'));back.setAttribute('aria-label','Back to what plays');back.hint='This song stays here while others play';back.onclick=()=>HD.about(cur);
  /* a line is a name and what belongs to it: [what it is, text or names, {kind of filter, text before}] */
  const line=(dl,name,...all)=>{all=all.filter(x=>x[1]?.length);if(!all.length)return;el('dt',name,dl);const dd=el('dd',null,dl);
    all.forEach(([what,v,{kind,pre,own}={}],i)=>{if(i&&!own)dd.append(' · ');if(pre)dd.append(pre);const e=el('span',null,dd,'part'+(own?' m cut':''));e.dataset.n=what;if(what!==name)e.hint=what;if(kind)people(v,kind,e);else e.textContent=v})};
  const dB=v=>(+v||0).toFixed(1).replace('-','−')+' dB';
  /* as many lines beside the cover as fit there. What is left goes below, over the whole width */
  const pack=()=>{const{cover,head,who,facts}=parts;facts.prepend(...who.childNodes);who.hidden=true;if(pane_.dcov!=='beside'||!cover?.isConnected||head.offsetLeft<=cover.offsetLeft)return;who.hidden=false;
    while(facts.children.length){const two=[facts.children[0],facts.children[1]];who.append(...two);if(head.offsetHeight>cover.offsetHeight+2){facts.prepend(...two);break}}who.hidden=!who.children.length};
  /* a row to click. The second click of a double one may be too slow for the system, or come when the row has gone from under it: the versions stand lower for one song than for another. So the first click is kept for a moment */
  let first=null;const twice=e=>{const f=first;first=null;if(!f||!e.detail||e.detail>2||e.target.closest('.pl'))return;if(e.detail===2||performance.now()-f.t<700)if(e.target.closest('.sg')?.song===f.q||Math.hypot(e.clientX-f.x,e.clientY-f.y)<5){e.stopPropagation();e.preventDefault();f.play()}};body.addEventListener('click',twice,true);
  const songButton=(par,q,h,play=()=>HD.play(q.al.s,q.al.s.indexOf(q)))=>{const b=el('button',null,par,'sg');b.song=q;b.play=play;b.style.height=h+'px';b.hint='Click for its details, double-click to play';b.onclick=e=>{first=e.detail&&e.detail<3?{q,play,t:performance.now(),x:e.clientX,y:e.clientY}:null;HD.about(q)};
    b.onkeydown=e=>{if(e.key!=='Enter'||e.altKey||e.ctrlKey||e.metaKey||e.shiftKey)return;e.preventDefault();e.stopPropagation();if(!e.repeat)play()};b.oncontextmenu=e=>{e.preventDefault();e.stopPropagation();const r=b.getBoundingClientRect();songMenu(e.clientX||r.left+20,e.clientY||r.bottom,[q],b)};return b};
  const markRow=(b,s)=>{b.classList.toggle('on',b.song===s);b.classList.toggle('now',b.song===cur);if(b.song===s)b.setAttribute('aria-current',true);else b.removeAttribute('aria-current')};
  /* The songs of the album stand at the bottom, below the part that scrolls. How high they are goes by the album and the panel and never by the song, and the rows stay as they are. So nothing moves under the pointer when another song of the album is shown */
  const foot=el('section',null,body,'songs');foot.id='detsongs';foot.hidden=true;let rowsFor=null,at_=null;
  const songs=s=>{const all=s.al?.s||[],H=body.clientHeight,W=body.clientWidth;foot.hidden=s.gone||all.length<2||!paneParts('dparts').includes('songs')||!W;if(foot.hidden){rowsFor=null;foot.replaceChildren();return}
    /* in a low panel there is no room for two parts, so they come last in the one that scrolls */
    const low=H<240;if(low!==(foot.parentNode===d)||low&&d.lastChild!==foot)(low?d:body).append(foot);
    const across=Math.max(1,Math.floor((W-26)/206)),h=lineH(),split=skinShape()==='cassette'&&across>=2?HD.sides(all):0,key=[across,h,split,...all.map(q=>[q.i,q.n,q.t,q.d])].join('|'),fresh=rowsFor?.al!==s.al||rowsFor.key!==key;
    if(fresh){rowsFor={al:s.al,key};foot.replaceChildren();const top=el('header',null,foot);el('h4','Songs of this album',top);el('span',many(all.length,'song')+' · '+long(sum(all)),top,'m');
      const row=(par,q)=>{const b=songButton(par,q,h);el('span',q.n||'',b,'m num');el('span',q.t,b,'cut');el('span',q.d?fmt(q.d):'',b,'m num')},l=el('div',null,el('div',null,foot,'sgl'),'sgs'+(split?' sides_':''));
      if(split)[all.slice(0,split),all.slice(split)].forEach((half,i)=>{const col=el('div',null,l,'side'),sh=el('div',null,col,'sideh'),letter=i?'B':'A';sh.style.height=h+'px';sh.hint='Split where half the time is over.';el('b',letter,sh);el('span','Side '+letter,sh);el('span',fmt(sum(half)),sh,'m num');for(const q of half)row(col,q)});
      else{l.style.gridTemplateColumns='repeat('+across+',minmax(0,1fr))';for(const q of all)row(l,q)}}
    const box=foot.querySelector('.sgl'),need=box.firstChild.offsetHeight;
    if(low)box.style.height='';else{/* as much as the cover and a few lines leave, but a part of the panel in any case. Half a row at the end tells that there are more */
      const{cover,head}=parts,line=Math.round(setting('fs',13)*1.35)+2,beside=pane_.dcov==='beside'&&cover&&head.offsetLeft>cover.offsetLeft,most=Math.max(H*(beside?.4:1/3),H-(cover?.offsetHeight||0)-(beside?6:13)*line-30)-h-20;box.style.height=(need<=most?need:(Math.max(2,Math.floor(most/h-.5))+.5)*h)+'px'}
    for(const b of foot.querySelectorAll('.sg'))markRow(b,s);
    /* only as far as needed, and in the middle when the album comes up */
    if(!low&&(fresh||at_!==s)){const b=foot.querySelector('.sg.on');if(b){const y=b.getBoundingClientRect().top-box.getBoundingClientRect().top+box.scrollTop,v=box.clientHeight;if(fresh)box.scrollTop=y-(v-h)/2;else if(y<box.scrollTop)box.scrollTop=y;else if(y+h>box.scrollTop+v)box.scrollTop=y+h-v}}at_=s};
  /* what differs between the versions stands in columns. Another version of the song that plays goes on at the same moment, so that they can be compared by ear */
  const others=(box,s)=>{const all=HD.versionsOf(s);if(!all.length)return;const o=el('section',null,box,'versions');el('h4','Versions of this song',o);const loud=q=>{const k=whole.of(q);return measured(k)&&k.i>-70?k.i.toFixed(1).replace('-','−')+' LUFS':''},some=all.some(loud),l=el('div',null,o,'sgs vers'+(some?' loud_':'')),h=lineH();
    for(const q of all){const b=songButton(l,q,h,()=>cur&&q!==cur&&all.includes(cur)?HD.swap(q):HD.play(q.al.s,q.al.s.indexOf(q)));el('span',q===cur?'♪':'',b,'m num');el('span',aboutVersion(q,all,true),b,'cut').hint=q.t+' · '+q.al.p;el('span',quality(q.al.q)||'',b,'m');if(some)el('span',loud(q),b,'m num lufs_');el('span',q.d?fmt(q.d):'',b,'m num');markRow(b,s)}};
  const more=(box,s,room)=>{const by=moreBy(s);if(!by)return;const W=box.clientWidth,n=Math.min(12,by.all.length,Math.max(1,Math.floor((W+10)/82))),o=el('section',null,box,'by'),h=el('h4','More by ',o);el('button',by.name,h,'nm').onclick=()=>HD.only(by.f,by.name);
    const l=el('div',null,o,'tiles_');for(const al of by.all.slice(0,n)){const b=albumTile(al,l,'');b.lastChild.remove();b.hint='Click for its songs';b.onclick=()=>HD.only('al',al.p)}if(o.offsetHeight+14>room)o.remove()};
  /* more by the composer takes only the space that is left, also when other parts come after it */
  const fillUp=()=>{if(!parts)return;const{s,extra,boxes}=parts,on=document.activeElement,nth=extra.contains(on)?[...extra.querySelectorAll('button')].indexOf(on):-1,y=d.scrollTop;for(const b of Object.values(boxes))b.replaceChildren();pack();songs(s);if(boxes.versions)others(boxes.versions,s);const pad=getComputedStyle(d);
    const room=d.clientHeight-parseFloat(pad.paddingTop)-parseFloat(pad.paddingBottom)-[...d.children].reduce((n,e)=>n+e.offsetHeight,0);if(boxes.more)more(boxes.more,s,room);size=d.clientWidth+'x'+d.clientHeight;d.scrollTop=y;if(nth>=0)extra.querySelectorAll('button')[nth]?.focus({preventScroll:true})};
  new ResizeObserver(()=>{if(parts&&d.clientWidth&&size!==d.clientWidth+'x'+d.clientHeight)fillUp()}).observe(d);
  return{paint(){const s=shownSong,same=parts&&s?.al&&parts.s.al===s.al,y=same?d.scrollTop:0,on=same&&parts.extra.contains(document.activeElement)?[...parts.extra.querySelectorAll('button')].indexOf(document.activeElement):-1;back.hidden=!(picked_&&s&&cur&&!cur.gone);parts=null;d.replaceChildren();if(!s||s.gone)foot.hidden=true;if(!s){nothing(d).say('details','Click a song to see its details.');return}const w=el('div',null,d,'w'),a=s.al,how=pane_.dcov;d.className='c-'+how;let cover=null;
    w.oncontextmenu=e=>{if(!a||s.gone||e.target.closest('.nm:not(.marks .nm)')||String(getSelection()))return;e.preventDefault();songMenu(...where(e,w),[s],d)};if(how==='none');else if(a?.c&&!a.noCover){const g=cover=el('img',null,w,'big');g.alt='Cover of '+a.t;g.decoding='async';/* the small cover until the big one is there */if(a.v&&how!=='behind'){sheetOf(a,g.style);g.onload=()=>g.style.background=''}const fail=()=>{a.noCover=true;const c=big(a);g.replaceWith(c);if(parts?.cover===g)parts.cover=c};g.onerror=fail;afterStart(()=>setCoverImg(g,a,fail))}else if(a)w.append(cover=big(a));
    if(a&&cover)opens(cover,a);
    const t=el('div',null,w,'head');el('h3',s.t,t);if(s.gone){people(s.a,'a',t);el('p','This song is no longer in the library.',t,'m');return}
    const r=el('div',null,t,'marks');const whole_=el('button',a.t+(a.y?' ('+a.y+')':''),r,'nm');whole_.album=a;whole_.onclick=()=>HD.only('al',a.p);const m=el('span',null,r);stars(s,m);heart(s,m);noteButton(s,m);if(storyKey(s))el('button','Story',m,'btn story_').onclick=()=>HD.openStory(s);
    const who=el('dl',null,t,'who'),facts=el('dl',null,w,'facts'),f=s.film,p=plays[s.i],k=Object.fromEntries(whole.rows(s)),names=(n,v,kind)=>line(dl,n,[n,v,{kind}]);
    let dl=facts;const film=f&&(!s.sure||HD.fold(f.t||'')!==HD.fold(a.t))?(f.t||'')+(f.y?' ('+f.y+')':''):'',boxes={},extra=el('div',null,null,'extra');
    const say={names(){names('Singers',s.a,'a');names('Music',s.c,'c');names('Lyrics',s.l,'l')},
      film(){if(f){names('Director',f.d,'dir');names('Cast',f.k,'act')}line(dl,f?'Film':s.g.length?'Genre':'Label',['Film',film],['Genre',s.g,{kind:'g'}],['Producer',list(f?.p||[]),{pre:'produced by '}],['Label',a.o?[a.o]:[],{kind:'lab'}])},
      sound(){line(dl,'Sound',['Quality',quality(a.q)],['Length',s.d?fmt(s.d):''],['Tempo',k.Tempo]);
        line(dl,'Volume',['Levelling of the album',s.ra||s.rt?dB(s.ra)+' album':''],['Levelling of the song',s.ra||s.rt?dB(s.rt)+' song':'']);
        line(dl,'Loudness',['Loudness',k.Loudness],['True peak',k['True peak'],{pre:'peak '}]);if(endOf_(s))line(dl,'Ends at',['The highest sound',(endOf_(s)/10).toFixed(1)+' kHz'+(endOf_(s)<=CUTLINE?', perhaps made from an MP3':'')])},
      played(){line(dl,'Played',['Played',p?many(p[0],'time')+', last on '+fullDay(p[1]):'Never'],['Before Oli',HEARD[s.i]?fullDay(HEARD[s.i].at(-1)):'',{pre:'before Oli on '}],['Added',fullDay(s.m),{pre:'added '}])},
      file(){line(dl,'File',['File',s.f],['Folder',a.p,{own:true}])}};
    /* the facts before the first list are beside the cover and below it. Facts after a list stand below that. The songs of the album have a place of their own */
    for(const x of paneParts('dparts'))if(x==='songs')continue;else if(say[x]){if(!dl)dl=el('dl',null,extra,'facts');say[x]()}else{boxes[x]=el('div',null,extra);boxes[x].dataset.p=x;dl=null}
    markRows(s,w);
    if(f?.n)el('p',f.n,w,'about');if(f&&!s.sure)el('p','The film details are a best guess: only the album name was matched.',w,'m');
    d.append(extra);parts={s,w,cover,head:t,who,facts,extra,boxes};fillUp();d.scrollTop=y;if(on>=0)parts.extra.querySelectorAll('button')[on]?.focus({preventScroll:true})}}});
const big=a=>{const c=HD.cover({t:a.t});c.classList.add('big');return c};
/* skipping through songs draws only the last of them */
let aboutSoon;HD.on('song',()=>{cancelAnimationFrame(aboutSoon);aboutSoon=requestAnimationFrame(()=>picked_&&shownSong&&shownSong!==cur?HD.refresh('details'):HD.about(cur))});watchers.push(k=>{if(k==='plays')HD.refresh('details')});

/* ---- playlists ---- */
const songsIn=o=>o.kind==='smart'?SMART[o.name]():o.kind==='rule'?ruleSongs(o.name):HD.store.get('lists',[]).find(l=>l.name===o.name)?.songs.map(back)||[];
function deleteFrom(key,name){let old,i;HD.store.change(key,ls=>{i=ls.findIndex(l=>l.name===name);old=ls[i];return ls.filter(l=>l.name!==name)},[]);const pinBack=dropPin({lists:'list',rules:'rule',smart:'search'}[key]+':'+name);HD.say('Deleted '+name+'.',()=>{HD.store.change(key,ls=>{ls=[...ls];ls.splice(i,0,{...old,name:free(old.name,ls)});return ls},[]);pinBack()})}
async function renameList(name){const n=await askName('New name',name);if(!n||n===name)return;const to=free(n,HD.store.get('lists',[])),src=HD.query.source;if(src.kind==='list'&&src.name===name)src.name=to;editList(name,l=>({...l,name:to}));movePin('list:'+name,'list:'+to)}
HD.panel('lists','Playlists',(body,tools)=>{action(tools,'right rules','rules','New playlist that fills itself from rules',()=>editRule());action(tools,'new','plus','New playlist',()=>newList([]));
  const open=o=>o.kind==='search'?HD.openSearch(o.l):HD.setSource({kind:o.kind,name:o.name});
  const menu=(o,x,y,b)=>{const ss=o.kind==='search'?null:songsIn(o).filter(s=>!s.gone),play=ss?.length?[{strip:[['play','Play','Play',()=>HD.play(ss,0)],['after','Play next','Play next',()=>playAfter(ss)],['queue','Queue','Add to the queue',()=>queueUp(ss)]]},null]:[];
    HD.menu(x,y,[...play,{t:'Open',f:()=>open(o)},...pinItem(o.kind+':'+o.name),...ss?.length?offlineItems(ss,o):[],...o.kind==='list'?[null,...shareItems(o.name),{t:'Rename…',f:()=>renameList(o.name)},{t:'Export as .m3u8',f:()=>HD.saveM3u8(o.name)},{t:o.by?'Take it off my list':'Delete',f:()=>deleteFrom('lists',o.name)}]:o.kind==='rule'?[null,{t:'Edit rules…',f:()=>editRule(rules().find(r=>r.name===o.name))},{t:'Delete',f:()=>deleteFrom('rules',o.name)}]:o.kind==='search'?[null,{t:'Delete',f:()=>deleteFrom('smart',o.name)}]:[]],b)};
  const L=HD.rows(body,()=>finger.matches?48:rowH(),o=>{if(!o.kind)return el('div',o.name,null,'lh');if(o.kind==='new'){const r=el('div',null,null,'li m');r.o=o;r.append(ic('plus'));el('button',o.name,r,'cut');r.onclick=()=>newList([]);return r}const src=HD.query.source,r=el('div',null,null,'li'+(src.kind===o.kind&&src.name===o.name?' on':'')),b=el('button',o.name,r,'cut');r.o=o;if(o.kind==='search')b.hint='Saved search';if(o.shared){const i=ic('person');i.classList.add('shares');b.after(i);b.hint=o.by?'Shared by '+o.by:'You share this playlist'}if(o.keeps){const i=ic('download');i.classList.add('keeps');r.append(i);b.hint=[b.hint,'Kept on this device'].filter(Boolean).join('. ')}if(o.n!=null)el('span',count(o.n),r,'m num');
    r.onclick=e=>{open(o);if(e.detail===2){const ss=present();if(ss.length)HD.play(ss,0)}};r.oncontextmenu=e=>{e.preventDefault();const q=r.getBoundingClientRect();menu(o,e.clientX||q.left+20,e.clientY||q.bottom,b)};const more=put(el('button',null,r,'ic rowm'),'dots','More options for '+o.name);more.onclick=e=>{e.stopPropagation();const q=more.getBoundingClientRect();menu(o,q.left,q.bottom,more)};return r},o=>(o.kind||'')+':'+o.name+(o.shared?'*':'')+(o.keeps?'+':''));
  return{paint(){const ls=HD.store.get('lists',[]),ss=HD.store.get('smart',[]),made=[{name:'Smart lists'},...smartNames().map(name=>({kind:'smart',name}))];/* on a phone one's own come first, since not much fits on it */L.set([...phone.matches?[]:made,{name:'Playlists'},...ls.length?ls.map(l=>({kind:'list',name:l.name,n:l.songs.length,by:l.shared&&!l.shared.mine?l.shared.by:'',shared:!!l.shared})):[{kind:'new',name:'New playlist…'}],...rules().length?[{name:'From rules'},...rules().map(r=>({kind:'rule',name:r.name}))]:[],...ss.length?[{name:'Saved searches'},...ss.map(l=>({kind:'search',name:l.name,l}))]:[],...phone.matches?made:[]].map(o=>o.kind&&HD.offline?.kept.length&&keptAs(o)?{...o,keeps:true}:o),true)}}});

/* a library with nothing else plays all it has */
HD.shuffleAll=()=>{const l=HD.songs.filter(isSong),ss=l.length?l:HD.songs;setMode('songs');HD.play(ss,Math.floor(Math.random()*ss.length))};
/* ---- the queue ---- */
let qat=-1,queueList=null;
HD.panel('queue','Playing',(body,tools,title)=>{const left=el('span','',tools,'m cut info');action(tools,'right queues','queues','Other queues',()=>HD.openQueues());const more=action(tools,'endless','endless','Endless: adds similar songs when the queue runs low'),c=action(tools,'clear','bin','Clear the queue, except for this song');more.onclick=()=>{HD.endless(!endless);HD.say(!endless?'Endless is off.':repeat?'Endless is on. It starts when Repeat is off.':'Endless is on: similar songs follow when the queue runs low.')};c.onclick=()=>{const undo=HD.clearQueue();HD.say('Cleared the queue.',undo)};let was=-1;const on=el('div',null,body,'dj'),who=el('span',null,on,'cut');el('button','Send home',on,'btn').onclick=()=>{const{name}=dj;sendHome();changed();HD.say(name+' went home. The songs lined up stay.')};
  const go=i=>{failed=0;picked_=false;load(i,true)},marks=()=>L.each((r,e,i)=>r.classList.toggle('sel',i===qat)),pick=(i,mouse)=>{if(!queue.length)return;qat=Math.max(0,Math.min(queue.length-1,i));if(!mouse)L.show(qat);marks()},moveQ=(a,b)=>{if(b<0||b>=queue.length)return;qat=b;HD.move(a,b);L.show(b)},drop=i=>{if(i<queue.length)HD.remove(i)};
  const menu=(i,x,y)=>{const s=queue[i].s,mine=[{t:'Move up',i:'up',f:()=>moveQ(i,i-1)},{t:'Move down',i:'down',f:()=>moveQ(i,i+1)},{t:'Remove from the queue',i:'x',key:'Delete',f:()=>drop(i)}];songMenu(x,y,[s],L.sc,()=>go(i),mine)};
  /* one line, two, or large. What a DJ says about a song needs a line more */
  const L=HD.rows(body,()=>{const f=pane_.qform,h=setting('fs',13);return f==='one'?Math.max(finger.matches?48:24,rowH()):(f==='big'?Math.max(62,rowH()+34,Math.round(h*1.4*(1+pane_.qsing+pane_.qalbum))+8):Math.max(finger.matches?54:42,rowH()+12))+(queue.some(e=>e.why)?Math.round(h*1.35):0)},(e,i)=>{const s=e.s,f=pane_.qform,one=f==='one',r=el('div',null,null,'qi '+f+'_'+(i===pos?' now':i<pos?' old':'')+(s.gone?' gone':'')+(bad.has(s.i)?' bad':'')+(i===qat?' sel':''));r.at=i;r.song=s;if(one)el('span',count(i+1),r,'m num s nr');else HD.cover(s.al,f==='big'?52:34,r);beats(r,i===pos);const d=el('div',null,r),album=s.al?s.al.t+(s.al.y?' ('+s.al.y.slice(0,4)+')':''):'',sub=s.gone?['No longer in the library']:[pane_.qsing&&(list(s.a)||!pane_.qalbum&&album),pane_.qalbum&&album].filter(Boolean),why=whyOf(i);
    if(one){d.className='cut';el('span',s.t,d,'t');if(sub.length)el('span',' · '+sub.join(' · '),d,'m');if(why)el('span',' · '+why,d,'why')}else{el('div',s.t,d,'t cut');for(const x of f==='big'?sub:[sub.join(' · ')])if(x)el('div',x,d,'m s cut');if(why)el('div',why,d,'why s cut')}el('span',s.d?fmt(s.d):'',r,'m num');put(el('button',null,r,'ic rm'),'x','Remove '+s.t).onclick=()=>drop(i);r.querySelector('.rm').tabIndex=-1;
    /* a finger that moves over a row scrolls the list, so it has a handle to move the song */
    if(finger.matches){const g=put(el('button',null,r,'ic grip'),'grip','Move '+s.t);g.tabIndex=-1;g.onpointerdown=v=>{pick(i,true);dragRow(v,L.sc,L,i,moveQ,null)};r.onclick=v=>{if(v.pointerType!=='touch'||v.target.closest('button'))return;if(i!==pos)go(i);else if(!sounding())HD.toggle()}}
    r.onpointerdown=v=>{if(v.target.closest('button'))return;pick(i,true);if(v.pointerType!=='touch')dragRow(v,L.sc,L,i,moveQ,()=>[s])};r.ondblclick=v=>v.target.closest('button')||go(i);r.oncontextmenu=v=>{v.preventDefault();menu(i,v.clientX,v.clientY)};return r},e=>e);
  L.sc.tabIndex=0;L.sc.setAttribute('aria-label','Queue');
  L.sc.onkeydown=e=>{const d={ArrowUp:-1,ArrowDown:1}[e.key];if(!queue.length||e.ctrlKey||e.metaKey)return;if(d)e.altKey?moveQ(qat,qat+d):pick(qat+d);else if(e.key==='Enter'&&queue[qat])go(qat);else if(e.key==='Delete'&&qat>=0)drop(qat);else if((e.key==='ContextMenu'||e.key==='F10'&&e.shiftKey)&&queue[qat]){const r=(L.row(qat)||L.sc).getBoundingClientRect();menu(qat,r.left+60,r.top+20)}else return;e.preventDefault();e.stopPropagation()};
  const none=nothing(body);
  /* how long the queue still plays. With Repeat it has no end */
  const timeLeft=()=>{const a=A[live];left.textContent=pane_.qleft&&cur&&pos>=0&&queue.length&&!repeat?long(Math.max(0,(cur.d||0)-a.currentTime)+sum(queue.slice(pos+1).map(e=>e.s)))+' left':''};setInterval(()=>{if(sounding()&&HD.ui.shown('queue'))timeLeft()},20000);
  const paint=()=>{timeLeft();on.hidden=!dj;who.textContent=dj?dj.name+' is on':'';who.hint=dj?.about||'';more.setAttribute('aria-pressed',endless);title.textContent=queue.length?'Playing '+count(pos+1)+' of '+count(queue.length):'Playing';queue.length?none.say():none.say('queue','Nothing is playing. '+(finger.matches?'Tap':'Double-click')+' a song, and the rest of its list lines up here.',...HD.songs.length?[['Shuffle all songs',HD.shuffleAll]]:[]);c.hidden=queue.length<2;L.sc.hidden=!queue.length;if(qat>=queue.length)qat=queue.length-1;L.set([...queue],true);if(pos!==was&&pos>=0)L.show(pos,true);was=pos};
  queueList={L,paint,go};return{paint}});
function panel(){HD.refresh('queue','lyrics');paintMnext()}
function mark(){songList?.marks();queueList?.L.each((r,e)=>r.classList.toggle('bad',bad.has(e.s.i)))}

/* ---- lyrics ---- a big file, so it is loaded the first time it is asked for */
let lines=[],lit=null,lyricsOf=null,lyricsBox=null,lyricsAll=[];
HD.panel('lyrics','Lyrics',(body,tools)=>{const pick=letterChoice(tools),clock=(action(tools,'right sing','mic','Sing along (K)',()=>HD.sing()),action(tools,'clock','clock','Time the lines',()=>clockMenu(clock)));pick.classList.add('letters');
  const b=lyricsBox=el('div',null,body);b.id='lyr';b.tabIndex=0;lyricsOf=null;
  const dress_=()=>{const o=pane_;b.className=[b.classList.contains('bare_')&&cur&&cur===lyricsOf?'bare_':'','l-'+o.lalign,'r-'+o.lrest,o.llit?'glow_':''].join(' ').trim();b.style.fontSize=o.lsize?o.lsize+'px':'';b.style.lineHeight=o.lspace/100};
  const paint=()=>{dress_();pick.paint();clock.hidden=!cur?.ly||!window.LYRICS?.[cur.i]||!!timing;if(cur&&cur===lyricsOf)return paintLine();lyricsOf=null;b.replaceChildren();b.scrollTop=0;lines=lyricsAll=[];lit=null;const tell=t=>{el('p',t,b,'m')};
    const empty=t=>{nothing(b).say('lyrics',t)};if(!cur)return empty('Play a song to see its lyrics.');if(!cur.ly){lyricsOf=cur;return noWords(b)}
    if(!window.LYRICS){withLyrics(()=>HD.refresh('lyrics'));return linesSoon(b,'Loading lyrics…')}
    const t=window.LYRICS[cur.i];if(!t)return tell('The lyrics are missing. Run build_player.py again.');lyricsOf=cur;const l=linesOf(cur);if(timing)timingBar(b);
    if(timing||l.some(x=>x.at!=null)){lyricsAll=l;for(const x of l){x.e=words(el('div',null,b,'line'+(sung(x)||!x.t.trim()?'':' head')),x.t||(x.at!=null?'♪':'\u00a0'));if(x.at!=null&&!timing)x.e.onclick=()=>A[live].currentTime=x.at}if(timing)paintNext();else{lines=inTime(l);paintLine()}}
    else if(TAMIL.test(t)&&letters()==='both')for(const x of l)x.t.trim()?words(el('div',null,b,'pair'),x.t):el('br',null,b);else b.append(TAMIL.test(t)&&letters()==='latin'?spelled(t):t);if(cur.ly===2)tell('From the catalogue');if(cur.ly===3&&!timing)tell('From LRCLIB')};
  /* what LRCLIB can do for the song that plays */
  const extras=()=>!cur||cur.gone?[]:cur.ly===3?[{head:'LRCLIB'},{t:'Remove what came from there',f:()=>forgetWords(cur)}]:!cur.ly?[{head:'LRCLIB'},{t:'Look for the lyrics…',f:()=>askLrclib(cur)}]:window.LYRICS?.[cur.i]&&!inTime(linesOf(cur)).length?[{head:'LRCLIB'},{t:'Look for these lyrics with times…',f:()=>timesFromLrclib(cur)}]:[];
  return{paint,extras}});
/* the browser tells the time only four times a second, so the next line gets a timer of its own */
let lineSoon=0;
function paintLine(){clearTimeout(lineSoon);if(!lines.length||!HD.ui.shown('lyrics'))return;const now=A[live].currentTime+.05,x=lines.findLast(x=>x.at<=now)||null,next=sounding()&&lines.find(x=>x.at>now);
  if(next&&next.at-now<1)lineSoon=setTimeout(paintLine,Math.max(4,(next.at-now)*1000/(A[live].playbackRate||1)));if(x===lit)return;lit?.e.classList.remove('on');lit=x;if(x){x.e.classList.add('on');lyricsBox.scrollTo({top:x.e.offsetTop-lyricsBox.clientHeight/2,behavior:'smooth'})}}
