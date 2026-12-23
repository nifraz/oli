/* ---- playlists that fill themselves ---- a rule is {name, all, when: [{f, op, v}], limit, order}, saved under "rules" */
const DAYS={played:{name:'Last played',of:s=>plays[s.i]?.[1]||0},added:{name:'Added',of:s=>s.m||0}};
const NUMBERS={rate:{name:'Rating',unit:'stars',of:s=>rate[s.i]||0},plays:{name:'Plays',unit:'times',of:s=>plays[s.i]?.[0]||0},length:{name:'Length',unit:'minutes',of:s=>(s.d||0)/60}};
const named=k=>k!=='al'&&k!=='rate'&&!!FILTERS[k],OPS=f=>NUMBERS[f]?{atleast:'is at least',atmost:'is at most'}:DAYS[f]?{within:'is in the last',notwithin:'is not in the last'}:f==='fav'?{is:'is'}:{is:'is',not:'is not'};
const ORDERS={album:'By album',random:'In any order',newest:'Newest first',most:'Most played first',least:'Longest unheard first'};
/* what one condition asks of a song. A condition this page doesn't know matches nothing */
function meets({f,op,v}){if(!(named(f)||NUMBERS[f]||DAYS[f]||f==='fav')||!Object.hasOwn(OPS(f),op))return()=>false;
  if(f==='fav')return s=>fav.has(s.i)===!!v;if(NUMBERS[f]){const{of}=NUMBERS[f];return op==='atleast'?s=>of(s)>=v:s=>of(s)<=v}
  if(DAYS[f]){const{of}=DAYS[f],from=Date.now()/1000-v*86400;return s=>of(s)>=from===(op==='within')}
  const key=toKey(f,String(v));return s=>keysOf(s,f).includes(key)===(op==='is')}
HD.rule=r=>{const tests=r.when.map(meets),n=+r.limit>0?+r.limit:1/0,p=s=>plays[s.i]||[0,0];
  const ss=HD.songs.filter(s=>!tests.length||(r.all===false?tests.some(t=>t(s)):tests.every(t=>t(s)))).sort(inOrder);
  const by={newest,most:(a,b)=>p(b)[0]-p(a)[0]||p(b)[1]-p(a)[1],least:(a,b)=>p(a)[1]-p(b)[1]}[r.order];
  return(r.order==='random'?mixed(ss):by?ss.sort(by):ss).slice(0,n)};
const rules=()=>HD.store.get('rules',[]),ruleSongs=name=>{const r=rules().find(r=>r.name===name);return r?HD.rule(r):[]};
/* why a rule finds nothing: often a name that has left the library */
const noMatch=name=>{const gone=rules().find(r=>r.name===name)?.when.find(w=>named(w.f)&&w.op==='is'&&!groups(w.f).has(toKey(w.f,String(w.v))));return gone?gone.v+' is not in the library now, so no song matches.':'No song matches these rules now.'};
function editRule(old){const d=$('rule'),box=d.querySelector('.whens'),name=d.querySelector('.name'),all=d.querySelector('.all'),order=d.querySelector('.order'),limit=d.querySelector('.limit');
  const fields={...Object.fromEntries(Object.keys(FILTERS).filter(k=>known(k)&&named(k)).map(k=>[k,FILTERS[k].name])),...Object.fromEntries([...Object.entries(NUMBERS),...Object.entries(DAYS)].map(([k,x])=>[k,x.name])),fav:'Favourite'};
  const options=(s,o,v)=>{s.replaceChildren();for(const k in o)el('option',o[k],s).value=k;if(v!=null)s.value=v;if(!s.value)s.selectedIndex=0};
  const read=()=>({name:name.value.trim(),all:all.value==='all',when:[...box.children].map(r=>r.read()).filter(w=>w.v!==''&&w.v!=null),limit:Math.max(0,Math.floor(+limit.value||0)),order:order.value});
  const hits=()=>d.querySelector('.hits').textContent=many(HD.rule(read()).length,'song').replace(/song$/,'song matches now').replace(/songs$/,'songs match now');
  const add=w=>{const r=el('div',null,box,'when row'),f=el('select',null,r,'f'),op=el('select',null,r,'op'),slot=el('span',null,r,'slot');f.setAttribute('aria-label','What');op.setAttribute('aria-label','How');options(f,fields,w.f);
    const value=v=>{slot.replaceChildren();const k=f.value,F=FILTERS[k],few=named(k)&&F.plain&&k!=='folder';let e;
      if(k==='fav'||few){e=el('select',null,slot,'v');const o=k==='fav'?{yes:'yes',no:'no'}:{'':'Choose…',...Object.fromEntries([...groups(k).values()].sort(F.order||((p,q)=>p.rank-q.rank)).map(g=>[g.key,g.name]))};if(few&&v)o[v]??=v;options(e,o,k==='fav'?v===false?'no':'yes':v??'')}
      else if(named(k)){e=el('input',null,slot,'v');e.placeholder='Name';e.value=v??'';const l=el('datalist',null,slot);l.id='names'+Math.random();e.setAttribute('list',l.id);for(const g of[...groups(k).values()].sort((p,q)=>p.rank-q.rank))el('option',null,l).value=g.name}
      else{e=el('input',null,slot,'v');e.type='number';e.min=0;e.step=k==='length'?'any':1;e.value=v??'';el('span',NUMBERS[k]?.unit||'days',slot,'m')}e.setAttribute('aria-label','Value');e.onkeydown=v=>{if(v.key==='Enter')v.preventDefault()}};
    const kind=v=>{options(op,OPS(f.value),v?.op);value(v?.v)};kind(w);f.onchange=()=>kind();
    r.read=()=>{const v=slot.querySelector('.v').value.trim(),k=f.value;return{f:k,op:op.value,v:k==='fav'?v==='yes':named(k)||v===''?v:+v}};
    put(el('button',null,r,'ic rm'),'x','Remove this condition').onclick=()=>{r.remove();hits()}};
  d.querySelector('h2').textContent=old?'Edit rules':'New playlist from rules';box.replaceChildren();name.value=old?.name||'';all.value=old?.all===false?'any':'all';options(order,ORDERS,old?.order);limit.value=+old?.limit>0?old.limit:'';
  for(const w of old?old.when.filter(w=>fields[w.f]):[{f:'c'}])add(w);hits();d.oninput=d.onchange=hits;d.querySelector('.more').onclick=()=>{add({f:'a'});box.lastChild.querySelector('.f').focus();hits()};d.querySelector('.no').onclick=()=>d.close();
  d.querySelector('form').onsubmit=e=>{e.preventDefault();const r=read();if(!r.name){name.focus();return}
    HD.store.change('rules',rs=>{const i=old?rs.findIndex(x=>x.name===old.name):-1;r.name=free(r.name,rs.filter((_,n)=>n!==i));if(i<0)return[...rs,r];const src=HD.query.source;if(src.kind==='rule'&&src.name===old.name)src.name=r.name;return rs.with(i,r)},[]);
    d.close();HD.setSource({kind:'rule',name:r.name})};
  d.showModal();d.scrollTop=0;if(!old)name.focus()}
