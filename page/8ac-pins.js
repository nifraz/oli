/* ---- pinned to Home ---- playlists, searches, albums and people that one goes back to. They are part of how the panels look (5c-panes.js), so each device has its own */
const PINMOST=12,pinOf=p=>{const n=p.indexOf(':');return[p.slice(0,n),p.slice(n+1)]};
/* {kind, name, t: what it is called, and what it is}, or null when that is not here now */
const pinAt=p=>{const[kind,name]=pinOf(p),in_=k=>HD.store.get(k,[]).find(l=>l.name===name);
  if(kind==='al'){const al=albumAt(name);return al&&HD.albums.includes(al)?{kind,name,t:al.t,al}:null}
  if(kind==='who'){const key=onePerson(name),k=Object.keys(ROLES).find(k=>known(k)&&groups(k).has(key));return k?{kind,name:key,t:nameOf(k,key)}:null}
  if(kind==='smart')return smartNames().includes(name)?{kind,name,t:name}:null;const l=in_({list:'lists',rule:'rules',search:'smart'}[kind]);return l?{kind,name,t:name,l}:null};
const pinsOf=row=>row==='pinned'?pane_.hpins.filter(p=>p.startsWith('al:')):[row.slice(4)],rowHere=row=>!!PANEPARTS.hrows[row]||pinsOf(row).some(pinAt),rowName=row=>PANEPARTS.hrows[row]||(row==='pinned'?'Pinned albums':pinAt(row.slice(4))?.t||pinOf(row.slice(4))[1]);
const pinsNow=()=>({hpins:pane_.hpins,hrows:pane_.hrows,hoff:pane_.hoff}),setPins=pins=>setPanes({hpins:pins,hrows:withPins(pane_.hrows,pins),hoff:pane_.hoff.filter(x=>PANEPARTS.hrows[x]||pinRows(pins).includes(x))});
const isPinned=p=>pane_.hpins.includes(p);
HD.pin=(p,on=true)=>{const had=pinsNow(),t=pinAt(p)?.t||pinOf(p)[1];if(on===isPinned(p))return;
  /* those that are not here now give way first */
  let pins=on?[...pane_.hpins,p]:pane_.hpins.filter(x=>x!==p);if(pins.length>PINSKEPT){const i=pane_.hpins.findIndex(x=>!pinAt(x));if(i>=0)pins.splice(i,1)}
  if(on&&(pins.length>PINSKEPT||pinRows(pins.filter(pinAt)).length>PINMOST))return HD.say('Home has room for '+PINMOST+' rows that are pinned. Take one off first.');setPins(pins);HD.say(t+(on?' is on Home now.':' is off Home.'),()=>setPanes(had))};
const unpinRow=row=>{const had=pinsNow(),out=pinsOf(row),t=rowName(row);setPins(pane_.hpins.filter(p=>!out.includes(p)));HD.say(t+(row==='pinned'?' are':' is')+' off Home.',()=>setPanes(had))};
const pinItem=p=>!P.home||!PINNED.test(p)?[]:[{t:isPinned(p)?'Take it off Home':'Pin to Home',i:'pin',f:()=>HD.pin(p,!isPinned(p))}];
/* it has another name now, or is deleted: gives what brings the row back */
const movePin=(from,to)=>{if(!isPinned(from)||from===to)return;const f=x=>x===from?to:x==='pin:'+from?'pin:'+to:x;setPanes({hpins:pane_.hpins.map(f),hrows:pane_.hrows.map(f),hoff:pane_.hoff.map(f)})};
const dropPin=p=>{if(!isPinned(p))return()=>{};const had=pinsNow();setPins(pane_.hpins.filter(x=>x!==p));return()=>setPanes(had)};
watchers.push(k=>{if(['lists','rules','smart','names'].includes(k)&&pane_.hpins.length)HD.refresh('home')});

/* ---- the rows ---- as many covers as fit beside each other, one for each album. tile is that of Home */
HD.paintPins=(par,n,tile)=>{for(const row of paneParts('hrows'))if(!PANEPARTS.hrows[row]&&rowHere(row)){const s=el('section',null,par),h=el('header',null,s),c=el('div',null,s,'covers');s.dataset.r=row;h.oncontextmenu=e=>{e.preventDefault();HD.menu(...where(e,h),[{t:'Take it off Home',i:'pin',f:()=>unpinRow(row)},{t:'Look of Home',i:'gear',f:()=>paneSheet('home')}],h)};
    if(row==='pinned'){el('h3','Pinned albums',h);for(const p of pinsOf(row)){const al=pinAt(p)?.al;if(al)tile(al,c,[al.y?.slice(0,4),list(al.by)].filter(Boolean).join(' · '))}continue}
    const x=pinAt(row.slice(4)),{kind,name,t}=x,person=kind==='who'?HD.person(name):null,ss=(person?person.songs:kind==='search'?HD.searchSongs(x.l):songsIn(x)).filter(s=>!s.gone),b=el('button',t,el('h3',null,h),'nm');b.onclick=()=>person?HD.openPerson(name):kind==='search'?HD.openSearch(x.l):HD.setSource({kind,name});b.hint=person?'Opens the page about them':'Shows its songs';
    if(!ss.length){c.remove();el('p','There are no songs in it now.',s,'m');continue}
    const go=el('button','Play',h,'btn all');go.hint=many(ss.length,'song')+', '+long(sum(ss));go.setAttribute('aria-label','Play '+t);go.onclick=()=>HD.play(ss,0);
    const first=new Map();ss.forEach((s,i)=>{if(s.al&&!first.has(s.al))first.set(s.al,i)});
    if(person){const heard=al=>al.s.some(s=>HD.timesOf(s.i).length)?1:0;for(const al of[...first.keys()].sort((p,q)=>heard(p)-heard(q)).slice(0,n))tile(al,c,[al.y?.slice(0,4),heard(al)?'':'Never played'].filter(Boolean).join(' · '))}
    else for(const[al,i]of[...first].slice(0,n)){const b=albumTile(al,c,ss[i].t);b.al=al;b.hint='Plays from here';b.onclick=()=>HD.play(ss,i)}}};
