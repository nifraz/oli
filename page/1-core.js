const HD=window.HD={};
/* ---- small helpers ---- */
const $=i=>document.getElementById(i),el=(t,x,p,c)=>{const e=document.createElement(t);if(x!=null)e.textContent=x;if(c)e.className=c;if(p)p.append(e);return e};
/* one set of icons on a 24 x 24 grid: 'lines|always solid|solid when the button is on' */
const ICONS={after:'M4 4.5V9a3 3 0 0 0 3 3h6.5M10.5 9l3 3-3 3M17 12h3.5M9 5.5h11.5M4 18.5h16.5',tolist:'M4 6h16M4 11h11M4 16h7M18 13v6M15 16h6',folder:'M4 7.5a2 2 0 0 1 2-2h3.6l2 2.4H18a2 2 0 0 1 2 2V17a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2z',goto:'M5 12h13M12.5 6.5 18 12l-5.5 5.5',spot:'M12 3.5v3M12 17.5v3M3.5 12h3M17.5 12h3M12 7.5a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9z||M12 10.5a1.5 1.5 0 1 0 0 3 1.5 1.5 0 0 0 0-3z',only:'M4.5 6h15L14 13v5.5l-4-2V13z',out:'M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16zM6.5 6.5l11 11',copy:'M9 8.5h9a1.5 1.5 0 0 1 1.5 1.5v9A1.5 1.5 0 0 1 18 20.5H9A1.5 1.5 0 0 1 7.5 19v-9A1.5 1.5 0 0 1 9 8.5zM16.5 5.5V5A1.5 1.5 0 0 0 15 3.5H6A1.5 1.5 0 0 0 4.5 5v9A1.5 1.5 0 0 0 6 15.5',person:'M12 4.5a3.7 3.7 0 1 0 0 7.4 3.7 3.7 0 0 0 0-7.4zM4.8 19.5c.7-3.2 3.6-5 7.2-5s6.5 1.8 7.2 5',queues:'M8.5 4.8H18a2 2 0 0 1 2 2V14M6 8.5h8.5a2 2 0 0 1 2 2V18a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-7.5a2 2 0 0 1 2-2zM7.5 12.5h5.5M7.5 16h3.5',edit:'M4.5 19.5l.9-4L16 4.9a1.7 1.7 0 0 1 2.4 0l.7.7a1.7 1.7 0 0 1 0 2.4L8.5 18.6zM14.3 6.6l3.1 3.1',pin:'M12 15v6M8 4h8M9 4v5.5L6.5 13v2h11v-2L15 9.5V4',clock:'M12 3.8a8.2 8.2 0 1 0 0 16.4 8.2 8.2 0 0 0 0-16.4zM12 7.5V12l3 2',heart:'||M12 20C9 17.8 4 14.2 4 9.8A4.3 4.3 0 0 1 12 7.5a4.3 4.3 0 0 1 8 2.3C20 14.2 15 17.8 12 20z',right:'M9.5 6.5 15 12l-5.5 5.5',left:'M14.5 6.5 9 12l5.5 5.5',up:'M6.5 14.5 12 9l5.5 5.5',down:'M6.5 9.5 12 15l5.5-5.5',play:'|M8 5.8v12.4a.8.8 0 0 0 1.2.7l10-6.2a.8.8 0 0 0 0-1.4l-10-6.2a.8.8 0 0 0-1.2.7z',pause:'|M8 5h1.5a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1H8a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1zM14.5 5H16a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1h-1.5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1z',next:'M6 6v12l9-6zM18.5 6v12',prev:'M18 6v12l-9-6zM5.5 6v12',shuf:'M3 7h2.5c5.5 0 6.5 10 12 10H21M3 17h2.5c1.8 0 3.1-1.1 4.2-2.5M13.8 9.5C14.8 8.1 16 7 17.5 7H21M18 4l3 3-3 3M18 14l3 3-3 3',rep:'M4 11.5V10a3 3 0 0 1 3-3h13M17 4l3 3-3 3M20 12.5V14a3 3 0 0 1-3 3H4M7 20l-3-3 3-3',vol:'M4 9.5v5h3.5L12 18.5v-13L7.5 9.5zM15.5 9.2a4 4 0 0 1 0 5.6M18.2 6.8a7.4 7.4 0 0 1 0 10.4',mute:'M4 9.5v5h3.5L12 18.5v-13L7.5 9.5zM16 9.7l4.6 4.6M20.6 9.7 16 14.3',x:'M7 7l10 10M17 7 7 17',plus:'M12 5.5v13M5.5 12h13',dots:'|M5.5 10.5a1.5 1.5 0 1 0 0 3 1.5 1.5 0 0 0 0-3zM12 10.5a1.5 1.5 0 1 0 0 3 1.5 1.5 0 0 0 0-3zM18.5 10.5a1.5 1.5 0 1 0 0 3 1.5 1.5 0 0 0 0-3z',moon:'||M19.8 14.2A8.2 8.2 0 1 1 9.8 4.2a6.6 6.6 0 0 0 10 10z',mini:'M5.5 5h13A2.5 2.5 0 0 1 21 7.5v9a2.5 2.5 0 0 1-2.5 2.5h-13A2.5 2.5 0 0 1 3 16.5v-9A2.5 2.5 0 0 1 5.5 5z||M12.5 12h5v3.5h-5z',full:'M4 9V6a2 2 0 0 1 2-2h3M15 4h3a2 2 0 0 1 2 2v3M20 15v3a2 2 0 0 1-2 2h-3M9 20H6a2 2 0 0 1-2-2v-3',gear:'M4 7.5h9M18 7.5h2M4 16.5h2M11 16.5h9M18 7.5a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0zM11 16.5a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0z',size:'M13.5 4.5h6v6M10.5 19.5h-6v-6M19 5l-5.5 5.5M5 19l5.5-5.5',undo:'M5 9h9.5a5 5 0 0 1 0 10H10M8.5 5.5 5 9l3.5 3.5',cols:'M5.5 5h13A1.5 1.5 0 0 1 20 6.5v11a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 17.5v-11A1.5 1.5 0 0 1 5.5 5zM9.3 5v14M14.7 5v14',panels:'M5.5 5h13A1.5 1.5 0 0 1 20 6.5v11a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 17.5v-11A1.5 1.5 0 0 1 5.5 5zM10 5v14M10 12h10',endless:'M12 12c-1.9-2.6-3.3-3.8-5.2-3.8a3.8 3.8 0 0 0 0 7.6c1.9 0 3.3-1.2 5.2-3.8s3.3-3.8 5.2-3.8a3.8 3.8 0 0 1 0 7.6c-1.9 0-3.3-1.2-5.2-3.8z',bin:'M4.5 7h15M9.5 7V5a1 1 0 0 1 1-1h3a1 1 0 0 1 1 1v2M6.5 7l.7 11.6A1.5 1.5 0 0 0 8.7 20h6.6a1.5 1.5 0 0 0 1.5-1.4L17.5 7M10.3 11v5M13.7 11v5',mic:'M6 11.5a6 6 0 0 0 12 0M12 17.5V21||M12 3.5a3 3 0 0 1 3 3v5a3 3 0 0 1-6 0v-5a3 3 0 0 1 3-3z',queue:'M4 6.5h16M4 12h9M4 17.5h7||M15.5 12.7v6.6l5-3.3z',rules:'M9.5 5l1.5 4 4 1.5-4 1.5-1.5 4L8 12l-4-1.5L8 9zM17.5 13.5v6M14.5 16.5h6',help:'M12 3.5a8.5 8.5 0 1 0 0 17 8.5 8.5 0 0 0 0-17zM9.7 9.7a2.4 2.4 0 1 1 3.7 2c-.9.6-1.4 1-1.4 1.9M12 16.6v.01',hold:'M4 19.5h16M4 15c2.5 0 2.5-8 5.3-8s2.7 5 5.3 5c2 0 2.4-2 5.4-2',freeze:'M12 3.5v17M4.6 7.8l14.8 8.4M19.4 7.8 4.6 16.2M9.8 5l2.2 2.2L14.2 5M9.8 19l2.2-2.2 2.2 2.2',lyrics:'M6 4.5h12A2.5 2.5 0 0 1 20.5 7v7a2.5 2.5 0 0 1-2.5 2.5h-5.5L8 20.2v-3.7H6A2.5 2.5 0 0 1 3.5 14V7A2.5 2.5 0 0 1 6 4.5zM7.5 8.8h9M7.5 12.2h5.5',timer:'M12 6.7a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM12 10v3.7l2.6 1.6M9.8 3.3h4.4M12 3.3v3.4',find:'M11 4.5a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13zM15.8 15.8 20 20',most:'M4 6.5h9M4 12h6.5M4 17.5h4M17.5 5.5v13M14.5 15.5l3 3 3-3',az:'M4 11l3.2-7 3.2 7M5.1 8.7h4.2M4.5 14h5.4l-5.4 6h5.4M17.5 5.5v13M14.5 15.5l3 3 3-3',details:'M12 3.5a8.5 8.5 0 1 0 0 17 8.5 8.5 0 0 0 0-17zM12 11v5.5M12 7.6v.01',bars:'M5 19.5v-7M12 19.5v-14M19 19.5v-10',eq:'M6 4.5v6M6 14.5v5M12 4.5v2M12 10.5v9M18 4.5v8M18 16.5v3||M6 10.5a2 2 0 1 0 0 4 2 2 0 0 0 0-4zM12 6.5a2 2 0 1 0 0 4 2 2 0 0 0 0-4zM18 12.5a2 2 0 1 0 0 4 2 2 0 0 0 0-4z',spectrum:'M4 19.5v-5M8 19.5v-10M12 19.5V4.5M16 19.5v-8M20 19.5v-4',note:'M9.5 17.5V6.2L19 4.5v11M9.5 17.5a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0zM19 15.5a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0z'};
const ic=n=>{const NS='http://www.w3.org/2000/svg',s=document.createElementNS(NS,'svg');s.setAttribute('viewBox','0 0 24 24');s.setAttribute('aria-hidden','true');ICONS[n].split('|').forEach((d,i)=>{if(!d)return;const p=document.createElementNS(NS,'path');p.setAttribute('d',d);if(i)p.setAttribute('class',i>1?'on':'f');s.append(p)});return s};
const put=(b,n,label)=>{b.replaceChildren(ic(n));if(label){b.setAttribute('aria-label',label);b.tip=label}return b};
/* a button in the title of a panel */
const action=(tools,c,n,label,f)=>{const b=put(el('button',null,tools,'ic '+c),n,label);if(f)b.onclick=f;return b};
/* what a panel says when it has nothing to show: say(icon, text, [button, what it does], ...) or say() to take it away */
const nothing=par=>{const e=el('div',null,par,'none');e.say=(n,t,...acts)=>{e.hidden=!n;e.replaceChildren();if(!n)return e;e.append(ic(n));el('p',t,e);if(acts.length){const r=el('div',null,e,'row');for(const[b,f]of acts)el('button',b,r,'btn').onclick=f}return e};return e.say()};
/* how far the coloured part of a slider reaches */
const fill=e=>e.style.setProperty('--p',(e.value-e.min)/(e.max-e.min));document.addEventListener('input',e=>e.target.type==='range'&&fill(e.target),true);
const fmt=s=>{s=Math.max(0,Math.round(s||0));const h=Math.floor(s/3600),m=Math.floor(s/60)%60;return(h?h+':'+String(m).padStart(2,'0'):m)+':'+String(s%60).padStart(2,'0')};
const many=(n,w)=>n.toLocaleString('en')+' '+w+(n===1?'':'s'),sum=ss=>ss.reduce((n,s)=>n+(s.d||0),0);
const long=s=>{const m=Math.round(s/60);return m<60?m+' min':Math.floor(m/60).toLocaleString('en')+' h '+m%60+' min'};
const compare=new Intl.Collator('en',{sensitivity:'base',numeric:true}).compare;
const enc=p=>p.split('/').map(encodeURIComponent).join('/'),within=(a,file)=>a.p?a.p+'/'+file:file,TOP='Top folder';
/* lower case, no accents, no punctuation. Tamil vowel signs are marks too, so only Latin accents go. */
HD.fold=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').normalize('NFC').toLowerCase().replace(/[^\p{L}\p{M}\p{N}]+/gu,' ').trim();
/* "A. R. Rahman" is found as "a r rahman" and as "ar rahman" */
const index=parts=>{const x=HD.fold(parts.filter(Boolean).join(' ')),j=x.replace(/(?<=^| )(\p{L}) (?=\p{L}(?: |$))/gu,'$1');return' '+(j===x?x:x+' '+j)};
let msgTimer;const message=$('msg');HD.say=(t,undo,label='Undo')=>{const m=message,top=[...document.querySelectorAll('dialog[open]')].at(-1)||document.fullscreenElement||document.body;if(m.parentNode!==top)top.append(m);m.textContent=t;m.hidden=false;if(undo)el('button',label,m).onclick=()=>{m.hidden=true;undo()};clearTimeout(msgTimer);msgTimer=setTimeout(()=>m.hidden=true,undo?9000:4000)};
/* a small question. Gives the text typed, or the button chosen, or null */
const dialog=(title,value,buttons)=>new Promise(done=>{const d=$('dlg'),input=d.querySelector('input'),row=d.querySelector('.row');d.querySelector('h2').textContent=title;input.hidden=value==null;input.value=value??'';row.replaceChildren();d.returnValue='';
  buttons.forEach((b,i)=>{const e=el('button',b,row,i?'':'go');e.value=b});const no=el('button','Cancel',row);no.type='button';no.onclick=()=>d.close('');
  d.onclose=()=>done(d.returnValue?(value==null?d.returnValue:input.value):null);d.showModal();if(value!=null)input.select()});
HD.ask=(title,value='')=>dialog(title,value,['OK']);

/* ---- saved in this browser ---- */
const memory={},KEEP=['fav','plays','lists','smart','rate','rules','presets','log','timed','marks','skips','mood'],watchers=[];let warned=false; // memory is only used when the browser is full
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
  const initial=()=>{const b=box.querySelector('.bars');box.textContent=(a?.t.match(/[\p{L}\p{N}]/u)||['♪'])[0].toUpperCase();if(b)box.append(b)};
  if(a?.v){const n=a.v-1,s=box.style;s.backgroundImage='url("_Player/covers/'+Math.floor(n/64)+'.webp?'+encodeURIComponent(LIB.built)+'")';s.backgroundSize='800%';s.backgroundPosition=n%8/7*100+'% '+Math.floor(n%64/8)/7*100+'%'}
  else if(a?.c&&!a.noCover){const g=el('img',null,box);g.alt='';g.loading='lazy';g.decoding='async';g.onerror=()=>{a.noCover=true;initial()};g.src=enc(within(a,a.c))}else initial();return box};
/* the moving bars on the cover of the song that plays */
const beats=(row,on)=>{const c=row.querySelector('.cov'),b=c?.querySelector('.bars');if(!on)b?.remove();else if(c&&!b){const d=el('span',null,c,'bars');for(let i=0;i<3;i++)el('i',null,d)}};
