/* ---- names that are one person ---- "Vani Jairam" and "Vani Jayaram". Which two are one is for you to say, in the check-up. The files stay as they are: "names" only remembers what was said.
   {name as keyOf had it: {to: the name it belongs to, n: how it is written, t: how the other one is}}, and {"one|other": {no: 1}} for two that are not the same */
const PEOPLE=['c','a','l','dir','act'];let saidNames=HD.store.get('names',{}),oneName=new Map();
const readNames=()=>{saidNames=HD.store.get('names',{});oneName=new Map();for(const k in saidNames){let to=saidNames[k].to;if(!to)continue;for(let n=0;n<9&&saidNames[to]?.to&&to!==k;n++)to=saidNames[to].to;if(to!==k)oneName.set(k,to)}};readNames();
/* songs under the other spelling are found by the name too */
const spellToo=()=>{if(!oneName.size)return;const more=new Map([...oneName].map(([k,to])=>[k,index([saidNames[k].t||to])+initials([saidNames[k].t||to])]));for(const a of every)for(const s of a.s)for(const n of new Set([...s.a,...s.c,...s.l])){const x=more.get(HD.fold(n));if(x&&!s.x_.includes(x)){s.x_+=x;s.z_=undefined}}};
spellToo();HD.onLibrary(spellToo);
watchers.push(k=>{if(k!=='names')return;readNames();for(const o of[HD.query.pick,HD.query.not])for(const p of PEOPLE)if(o[p])for(const n of[...o[p]])if(oneName.has(n)){o[p].delete(n);o[p].add(oneName.get(n))}spellToo();for(const a of every)for(const s of a.s)delete s.k_;groupCache={};asked_={};palLib=null;forget();requery();HD.refresh();if(NAMESHEET.open)paintNames()});
/* the sound of a whole name, where "t" and "th" are the same, since names are written both ways */
const nameSound=n=>sounds(HD.fold(n).replace(/ay[ai](?=[a-z])/g,'ai')).replace(/0/g,'t').split(' ').filter(Boolean);
/* [the lesser one, the one it may be], both {key, name, n}. They sound the same, or but for one letter, or one of them has no initials. The one with more songs keeps its name */
HD.sameNames=()=>{const all=new Map();for(const s of HD.songs){const had=new Set();for(const k of PEOPLE)for(const n of FILTERS[k].of(s)){const key=keyOf(n);let g=all.get(key);if(!g)all.set(key,g={key,n:0,as:new Map(),roles:new Set()});g.roles.add(k);if(!had.has(key)){had.add(key);g.n++}g.as.set(n,(g.as.get(n)||0)+1)}}
  const list_=[...all.values()].map(g=>{const name=[...g.as].sort((p,q)=>q[1]-p[1])[0][0],ws=nameSound(name),long_=ws.filter(w=>w.length>2),first=ws.filter(w=>w.length<3).join('');return{key:g.key,name,n:g.n,roles:g.roles,ws,whole:ws.join(''),long_:long_.join(' '),first}}).filter(g=>g.whole.length>3),out=[],taken=new Set();
  /* both do the same work, say as singers, and "Siva" is not "Jiiva", though they sound the same here */
  const hard=g=>/^j/.test(g.key),alike=(p,q)=>[...p.roles].some(r=>q.roles.has(r))&&hard(p)===hard(q);
  const add=(a,b)=>{const[p,q]=a.n<b.n||a.n===b.n&&a.name.length<b.name.length?[a,b]:[b,a],id=[p.key,q.key].sort().join('|');if(p.key===q.key||taken.has(p.key)||saidNames[id]?.no||!alike(p,q))return;taken.add(p.key);out.push([p,q])};
  const by=(of,use)=>{const m=new Map();for(const g of list_){const k=of(g);if(k)(m.get(k)||m.set(k,[]).get(k)).push(g)}for(const l of m.values())if(l.length>1){l.sort((p,q)=>q.n-p.n);use(l)}};
  by(g=>g.whole,l=>{for(const g of l.slice(1))add(g,l[0])});
  /* without the initials, or with fewer of them, of a name that has nearly all of the songs. The other way round, "K. Shankar" is not "Shankar" */
  by(g=>g.long_,l=>{const top=l[0];for(const g of l.slice(1))if(g.first.length<top.first.length&&top.first.includes(g.first)&&top.n>=5*g.n)add(g,top)});
  /* one letter. The first two are right in nearly every one */
  by(g=>g.whole.length>6?g.whole.slice(0,2):'',l=>{l.forEach((g,i)=>{for(let j=0;j<i;j++){const o=l[j];if(o.first===g.first&&Math.abs(o.whole.length-g.whole.length)<2&&oneSlip(o.whole,g.whole)&&(o.n>=3*g.n||g.n<4)){add(g,o);break}}})});
  return out.sort((p,q)=>q[0].n-p[0].n||compare(p[0].name,q[0].name))};
/* exactly one letter that is wrong, missing or too much */
const oneSlip=(a,b)=>{if(a.length>b.length)[a,b]=[b,a];let i=0;while(i<a.length&&a[i]===b[i])i++;return a.length===b.length?a.slice(i+1)===b.slice(i+1):a.slice(i)===b.slice(i+1)};
const joinNames=(p,q)=>HD.store.change('names',o=>({...o,[p.key]:{to:q.key,n:p.name,t:q.name}}),{}),forgetName=k=>HD.store.change('names',o=>{const x={...o};delete x[k];return x},{});

const NAMESHEET=$('names');put(NAMESHEET.querySelector('.shut'),'x','Close (Escape)').onclick=()=>NAMESHEET.close();
let namesAll=false;const paintNames=()=>{const box=NAMESHEET.querySelector('.page'),y=NAMESHEET.scrollTop,pairs=HD.sameNames(),done=Object.keys(saidNames).filter(k=>saidNames[k].to),MOST=30;box.replaceChildren();
  el('p',pairs.length?'Is it the same person? Then both are one name in Filter, in searches and in your statistics. The names in your files stay as they are.':'No other names look like one person.',box,'m');
  const row=(a,b,say,acts,last='')=>{const r=el('div',null,box,'ln'),t=el('span',null,r);el('b',a,t);el('span',say,t,'m');if(last)el('br',null,t);el('b',b,t);el('span',last,t,'m');const d=el('div',null,r,'row');for(const[w,f]of acts){const x=el('button',w,d,'btn');x.setAttribute('aria-label',w+': '+a+', '+b);x.onclick=()=>{const at=[...box.querySelectorAll('.btn')].indexOf(x);f();const l=box.querySelectorAll('.btn');l[Math.min(at,l.length-1)]?.focus({preventScroll:true})}}};
  for(const[p,q]of namesAll?pairs:pairs.slice(0,MOST))row(p.name,q.name,' '+many(p.n,'song'),[['Same',()=>joinNames(p,q)],['Not the same',()=>HD.store.change('names',o=>({...o,[[p.key,q.key].sort().join('|')]:{no:1}}),{})]],' '+many(q.n,'song'));
  if(!namesAll&&pairs.length>MOST)el('button','Show all '+pairs.length,box,'btn').onclick=()=>{namesAll=true;paintNames()};
  if(done.length){el('h3','Joined by you',box);for(const k of done)row(saidNames[k].n||k,saidNames[k].t||saidNames[k].to,' is ',[['Take apart',()=>forgetName(k)]])}NAMESHEET.scrollTop=y};
HD.openNames=()=>{for(const d of document.querySelectorAll('dialog[open]'))d.close();namesAll=false;NAMESHEET.showModal();paintNames()};
