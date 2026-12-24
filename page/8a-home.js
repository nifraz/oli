/* ---- when songs were played ---- here, and in MusicBee as far as its log says */
HD.now=()=>new Date();
const HEARD=window.INFO?.heard||{};let known_=null;watchers.push(k=>{if(k==='plays'||k==='log')known_=null});
/* id -> times in seconds, first to last. Two notes within 10 minutes are one play */
const allTimes=()=>known_??=(()=>{const m=new Map(),add=(i,t)=>{const l=m.get(i);l?l.push(t):m.set(i,[t])};
  for(const i in HEARD)for(const t of HEARD[i])add(i,t);for(const[t,i]of HD.store.get('log',[]))add(i,t);for(const i in plays)if(plays[i][1])add(i,plays[i][1]);
  for(const[i,l]of m){l.sort((p,q)=>p-q);m.set(i,l.filter((t,n)=>!n||t-l[n-1]>600))}return m})();
HD.timesOf=i=>allTimes().get(i)||[];

/* ---- what Home suggests ---- */
/* pressings and copies of one film count as one: [the one with most songs, every one of them] */
const works=()=>groupCache.works??=(()=>{const m=new Map();for(const a of HD.albums)if(!a.under){const k=HD.fold(a.t)+'|'+(a.y||'').slice(0,4),l=m.get(k);l?l.push(a):m.set(k,[a])}
  return[...m.values()].map(l=>[l.reduce((p,q)=>q.s.length>p.s.length?q:p),l])})();
/* albums of 4 songs or more: when one was last played, how many of its songs were, and how much it is liked */
const lookBack=()=>works().filter(([al])=>al.s.length>=4).map(([al,all])=>{const had=new Set();let last=0,liked=0;
  for(const a of all)for(const s of a.s){const t=HD.timesOf(s.i).at(-1);if(t){had.add(HD.fold(s.t));last=Math.max(last,t)}liked+=(fav.has(s.i)?2:0)+Math.max(0,(rate[s.i]||0)-3)}return{al,last,had:had.size,liked}});
HD.neglected=()=>{const now=HD.now()/1000;return lookBack().filter(x=>x.last&&(x.had>=3||x.liked)).map(x=>({...x,days:Math.floor((now-x.last)/86400)})).filter(x=>x.days>=60)
  .sort((p,q)=>(q.had+q.liked)*q.days-(p.had+p.liked)*p.days).slice(0,40).map(({al,days})=>({al,days}))};
/* the composers you play most come up more often */
HD.neverPlayed=()=>{const n=new Map();for(const i of allTimes().keys()){const s=HD.byId.get(i);if(s)for(const c of keysOf(s,'c'))n.set(c,(n.get(c)||0)+1)}
  return lookBack().filter(x=>!x.last).map(({al})=>{const by=new Map();for(const s of al.s)for(const c of keysOf(s,'c'))by.set(c,(by.get(c)||0)+1);
    return{al,weight:1+Math.max(0,...[...by].filter(([,k])=>k*2>=al.s.length).map(([c])=>n.get(c)||0))}})};
const isoDay=d=>d.getFullYear()+'-'+pad(d.getMonth()+1)+'-'+pad(d.getDate());
/* films with an exact date and a sure match, each with the album that has most of its songs */
const dated=()=>groupCache.dated??=(()=>{const m=new Map();for(const s of HD.songs)if(s.sure&&s.film?.r&&!s.al.under){const f=s.film,k=f.t+'|'+f.r,x=m.get(k)||{title:f.t,on:f.r,albums:new Map()};x.albums.set(s.al,(x.albums.get(s.al)||0)+1);m.set(k,x)}
  return[...m.values()].map(x=>({title:x.title,on:x.on,al:[...x.albums].sort((p,q)=>q[1]-p[1])[0][0],albums:[...x.albums.keys()]}))})();
/* today, or else the nearest day within a week that has a film */
HD.onThisDay=()=>{const now=HD.now(),today=isoDay(now),known=a=>a.s.some(s=>rate[s.i]||HD.timesOf(s.i).length);
  for(const n of[0,...[1,2,3,4,5,6,7].flatMap(n=>[n,-n])]){const d=new Date(now.getFullYear(),now.getMonth(),now.getDate()+n),y=d.getFullYear(),days=[isoDay(d).slice(5)];
    if(days[0]==='02-28'&&new Date(y,1,29).getMonth()!==1)days.push('02-29');
    const films=dated().filter(x=>days.includes(x.on.slice(5))&&x.on<=today).map(x=>({al:x.al,title:x.title,years:y-x.on.slice(0,4),on:x.on,known:x.albums.some(known)}));
    if(films.length)return{date:d,films:films.sort((p,q)=>q.known-p.known||compare(q.on,p.on)).map(({al,title,years})=>({al,title,years}))}}
  return{date:now,films:[]}};
/* some of the items, by chance, but the same ones for the same seed */
HD.draw=(items,n,seed)=>{let h=2166136261;for(const c of seed)h=Math.imul(h^c.codePointAt(),16777619);
  const next=()=>{h=h+0x6d2b79f5|0;let t=Math.imul(h^h>>>15,1|h);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
  return items.map(x=>[next()**(1/(x.weight||1)),x]).sort((p,q)=>q[0]-p[0]).slice(0,n).map(x=>x[1])};
