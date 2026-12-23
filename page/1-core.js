const HD=window.HD={};
/* ---- small helpers ---- */
const $=i=>document.getElementById(i),el=(t,x,p,c)=>{const e=document.createElement(t);if(x!=null)e.textContent=x;if(c)e.className=c;if(p)p.append(e);return e};
const ICONS={heart:'M12 20.5 4.2 12.8a5 5 0 0 1 7.1-7.1l.7.7.7-.7a5 5 0 0 1 7.1 7.100z',right:'M9 6l6 6-6 6z',down:'M6 9l6 6 6-6z',pause:'M6 5h4v14H6zM14 5h4v14h-4z',next:'M6 5v14l9-7zM16 5h2.5v14H16z',prev:'M18 5v14l-9-7zM5.5 5H8v14H5.5z',shuf:'M16 4h5v5l-1.8-1.8-4 4-1.4-1.4 4-4zM3 6h4l10 10.6 1-1 .1-.1L21 13v7h-7l2.2-2.2L6.2 8H3zM3 16h3.2l2.6-2.7 1.4 1.4L7 18H3z',rep:'M7 7h10V4l5 4.5-5 4.5v-3.500H9V13H7zM17 17H7v3l-5-4.5L7 11v3.500h8V11h2z',vol:'M4 9v6h4l5 4V5L8 9zM15.5 8.5v7a4 4 0 0 0 0-7z',mute:'M4 9v6h4l5 4V5L8 9zM16 9.700 17 8.700 19 10.700 21 8.700 22 9.700 20 11.700 22 13.700 21 14.700 19 12.700 17 14.700 16 13.700 18 11.700z',x:'M6 7.4 7.4 6 12 10.6 16.6 6 18 7.4 13.4 12l4.6 4.6-1.4 1.4L12 13.4 7.400 18 6 16.6 10.6 12z',play:'M8 5v14l11-7z',dots:'M5 10h4v4H5zM10.5 10h4v4h-4zM16 10h4v4h-4z',plus:'M11 5h2v6h6v2h-6v6h-2v-6H5v-2h6z',moon:'M20 14.5A8.5 8.5 0 1 1 9.500 4 7 7 0 0 0 20 14.500z',mini:'M3 5h18v14H3zM5 7v10h14V7zM11 11h6v4h-6z',full:'M4 4h6v2H6v4H4zM14 4h6v6h-2V6h-4zM4 14h2v4h4v2H4zM18 14h2v6h-6v-2h4z',gear:'M4 6h9v2H4zM17 6h3v2h-3zM14 4h2v6h-2zM4 16h3v2H4zM11 16h9v2h-9zM8 14h2v6H8z'};
const ic=n=>{const NS='http://www.w3.org/2000/svg',s=document.createElementNS(NS,'svg'),p=document.createElementNS(NS,'path');s.setAttribute('viewBox','0 0 24 24');s.setAttribute('aria-hidden','true');p.setAttribute('d',ICONS[n]);s.append(p);return s};
const put=(b,n,label)=>{b.replaceChildren(ic(n));if(label){b.setAttribute('aria-label',label);b.title=label}return b};
const fmt=s=>{s=Math.max(0,Math.round(s||0));const h=Math.floor(s/3600),m=Math.floor(s/60)%60;return(h?h+':'+String(m).padStart(2,'0'):m)+':'+String(s%60).padStart(2,'0')};
const many=(n,w)=>n.toLocaleString('en')+' '+w+(n===1?'':'s'),sum=ss=>ss.reduce((n,s)=>n+(s.d||0),0);
const long=s=>{const m=Math.round(s/60);return m<60?m+' min':Math.floor(m/60).toLocaleString('en')+' h '+m%60+' min'};
const compare=new Intl.Collator('en',{sensitivity:'base',numeric:true}).compare;
const enc=p=>p.split('/').map(encodeURIComponent).join('/'),within=(a,file)=>a.p?a.p+'/'+file:file,TOP='Top folder';
/* lower case, no accents, no punctuation. Tamil vowel signs are marks too, so only Latin accents go. */
HD.fold=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').normalize('NFC').toLowerCase().replace(/[^\p{L}\p{M}\p{N}]+/gu,' ').trim();
/* "A. R. Rahman" is found as "a r rahman" and as "ar rahman" */
const index=parts=>{const x=HD.fold(parts.filter(Boolean).join(' ')),j=x.replace(/(?<=^| )(\p{L}) (?=\p{L}(?: |$))/gu,'$1');return' '+(j===x?x:x+' '+j)};
let msgTimer;HD.say=(t,undo)=>{const m=$('msg');m.textContent=t;m.hidden=false;if(undo)el('button','Undo',m).onclick=()=>{m.hidden=true;undo()};clearTimeout(msgTimer);msgTimer=setTimeout(()=>m.hidden=true,undo?9000:4000)};
/* a small question. Gives the text typed, or the button chosen, or null */
const dialog=(title,value,buttons)=>new Promise(done=>{const d=$('dlg'),input=d.querySelector('input'),row=d.querySelector('.row');d.querySelector('h2').textContent=title;input.hidden=value==null;input.value=value??'';row.replaceChildren();d.returnValue='';
  buttons.forEach((b,i)=>{const e=el('button',b,row,i?'':'go');e.value=b});const no=el('button','Cancel',row);no.type='button';no.onclick=()=>d.close('');
  d.onclose=()=>done(d.returnValue?(value==null?d.returnValue:input.value):null);d.showModal();if(value!=null)input.select()});
HD.ask=(title,value='')=>dialog(title,value,['OK']);

/* ---- saved in this browser ---- */
const memory={},KEEP=['fav','plays','lists','smart','rate','rules','presets','log'],watchers=[];let warned=false; // memory is only used when the browser is full
HD.store={get(key,start){if(key in memory)return memory[key]??start;try{return JSON.parse(localStorage.getItem('hdplayer:'+key))??start}catch(e){return start}},
  put(key,v){try{localStorage.setItem('hdplayer:'+key,JSON.stringify(v));delete memory[key]}catch(e){memory[key]=v;if(!warned&&KEEP.includes(key)){warned=true;HD.say('Your changes are not being saved: this browser has no room for them.')}}},
  /* always starts from what is stored now, so that two open tabs don't undo each other */
  change(key,fn,start){const v=fn(this.get(key,start));this.put(key,v);if(KEEP.includes(key)){if(!this.get('changedAt'))this.put('changedAt',Math.floor(Date.now()/1000));watchers.forEach(f=>f(key))}return v}};
addEventListener('storage',e=>{const k=(e.key||'').replace('hdplayer:','');if(KEEP.includes(k))watchers.forEach(f=>f(k))});
/* the first time this version opens: set aside a copy of what the earlier player saved, before anything is written */
if(HD.store.get('before2')==null){const old={};for(const k of['fav','plays','lists','smart','settings','queue','place','changedAt','exportedAt']){const v=HD.store.get(k);if(v!=null)old[k]=v}
  try{localStorage.setItem('hdplayer:before2',JSON.stringify(old))}catch(e){HD.say('There is no room in this browser for a copy of what the earlier player saved. Your data is still there.')}}
/* and bring over, once, what was set in the prototype */
{const proto=k=>{try{return JSON.parse(localStorage.getItem('hdproto:'+k))}catch(e){return null}},[rates,counts,st]=['rate','plays','state'].map(proto);
  if((rates||counts||st)&&!HD.store.get('fromPrototype')){HD.store.put('fromPrototype',true);if('fromPrototype'in memory)delete memory.fromPrototype;else{ // no room: try again next time
    
    if(rates)HD.store.change('rate',r=>({...rates,...r}),{});if(counts)HD.store.change('plays',p=>{const o={...p};for(const i in counts)o[i]=[(o[i]?.[0]||0)+counts[i][0],Math.max(o[i]?.[1]||0,counts[i][1])];return o},{});
    if(st){const{cur,layouts,facets,cols,sort,tile,eq,look:l}=st;if(!HD.store.get('ui'))HD.store.put('ui',{cur,layouts,facets,cols,sort,tile});if(eq?.b&&!HD.store.get('eq'))HD.store.put('eq',{on:!!eq.on,name:eq.name,bands:eq.b});
      if(l)HD.store.change('settings',s=>({acc:l.acc,row:l.row,fs:l.fs,theme:l.theme,...s}),{})}}}}
const setting=(k,start)=>HD.store.get('settings',{})[k]??start,setSetting=(k,v)=>HD.store.change('settings',s=>({...s,[k]:v}),{});

/* ---- the library ---- */
const LIB=window.LIBRARY,every=LIB?LIB.albums:[],FILMS=window.INFO?.films||{},filmOf=window.INFO?.songs||{},hasFilms=Object.keys(FILMS).length>0;HD.byId=new Map();
for(const k in FILMS){const f=FILMS[k];f.d??=[];f.k??=[];f.x_=index([f.t,...f.d,...f.k])}
for(const a of every){a.p??='';a.by??=[];a.t??='';a.under=a.p.startsWith('_');
  for(const s of a.s){s.al=a;s.a??=[];s.c??=[];s.l??=[];s.g??=[];const f=filmOf[s.i];if(f){s.film=FILMS[f[0]];s.sure=!f[1]}s.x_=index([s.t,a.t,a.y,...s.a,...s.c,...s.l])+(s.film?.x_||'');const had=HD.byId.get(s.i);if(!had||(had.al.under&&!a.under))HD.byId.set(s.i,s)}
  a.x_=index([a.t,a.y,...a.by])}
/* "S.P." and "S. P." are the same person. The spelling used most is the one shown. */
const keyOf=n=>HD.fold(n)||n;let groupCache={};
/* key -> {name, songs, rank by name}, for one of the filters */
const groups=k=>groupCache[k]??=(()=>{const F=FILTERS[k],m=new Map();for(const s of HD.songs)for(const n of new Set(F.of(s))){const key=F.plain?n:keyOf(n);let g=m.get(key);if(!g)m.set(key,g={key,names:new Map()});g.names.set(n,(g.names.get(n)||0)+1)}
  for(const g of m.values())g.name=F.label?F.label(g.key):[...g.names].sort((p,q)=>q[1]-p[1])[0][0];
  const by=F.order||((p,q)=>compare(p.name,q.name));[...m.values()].sort(by).forEach((g,i)=>g.rank=i);return m})();
function choose(){groupCache={};const all=setting('hidden',false);HD.albums=every.filter(a=>all||!a.under);HD.songs=HD.albums.flatMap(a=>a.s);
  /* place in the library by album, then disc and track */
  let n=0;for(const a of [...HD.albums].sort((p,q)=>compare(p.t,q.t)||compare(p.p,q.p)))for(const s of a.s)s.r_=n++;forget()}
/* a small cover, from the sheets the build makes. Without them the image itself, and without that the initial */
HD.cover=(a,px,par)=>{const box=el('div',null,par,'cov');box.setAttribute('aria-hidden','true');if(px)box.style.width=box.style.height=px+'px';
  const initial=()=>box.textContent=(a?.t.match(/[\p{L}\p{N}]/u)||['♪'])[0].toUpperCase();
  if(a?.v){const n=a.v-1,s=box.style;s.backgroundImage='url("_Player/covers/'+Math.floor(n/64)+'.webp?'+encodeURIComponent(LIB.built)+'")';s.backgroundSize='800%';s.backgroundPosition=n%8/7*100+'% '+Math.floor(n%64/8)/7*100+'%'}
  else if(a?.c&&!a.noCover){const g=el('img',null,box);g.alt='';g.loading='lazy';g.decoding='async';g.onerror=()=>{a.noCover=true;initial()};g.src=enc(within(a,a.c))}else initial();return box};
