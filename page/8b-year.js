/* ---- a year ---- counted by different songs, since MusicBee's log has each file only once */
const YEARSONGS=50;
HD.year=y=>{const from=new Date(y,0,1)/1000,spring=new Date(y,3,1)/1000,to=new Date(y+1,0,1)/1000,all=[];for(const[i,l]of allTimes()){const s=HD.byId.get(i);if(s)for(const t of l)if(t>=from&&t<to)all.push([t,s])}
  all.sort((p,q)=>p[0]-q[0]);const list=[...new Set(all.map(x=>x[1]))],months=Array.from({length:12},()=>new Set()),hours=Array.from({length:24},()=>new Set()),days=new Map(),albums=new Map();
  for(const[t,s]of all){const d=new Date(t*1000),k=isoDay(d);months[d.getMonth()].add(s);hours[d.getHours()].add(s);if(!days.has(k))days.set(k,{date:d,songs:new Set()});days.get(k).songs.add(s)}
  for(const s of list)albums.set(s.al,(albums.get(s.al)||0)+1);
  const top=k=>{const n=new Map();for(const s of list)for(const key of keysOf(s,k))n.set(key,(n.get(key)||0)+1);return[...n].map(([key,n])=>({key,name:nameOf(k,key),n})).sort((p,q)=>q.n-p.n||compare(p.name,q.name))};
  const deep=[...albums].filter(([a])=>a.s.length>=4).map(([al,n])=>({al,n,of:al.s.length})).sort((p,q)=>q.n/q.of-p.n/p.of||q.n-p.n)[0],busy=[...days.values()].sort((p,q)=>q.songs.size-p.songs.size)[0];
  /* albums from the start of the year that were not played again, in any pressing */
  const early=new Set(all.filter(x=>x[0]<spring).map(x=>x[1])),back=works().map(([al,same])=>{const ss=same.flatMap(a=>a.s);return{al,n:ss.filter(s=>early.has(s)).length,last:Math.max(0,...ss.map(s=>HD.timesOf(s.i).at(-1)||0))}}).filter(x=>x.n>=2&&x.last<spring).sort((p,q)=>q.n-p.n)[0];
  const n=new Map();for(const[t,i]of HD.store.get('log',[]))if(t>=from&&t<to&&HD.byId.has(i))n.set(i,(n.get(i)||0)+1);const often=[...n].filter(x=>x[1]>1).map(([i,n])=>({song:HD.byId.get(i),n})).sort((p,q)=>q.n-p.n);
  return{year:y,songs:list.length,albums:albums.size,seconds:sum(list),composers:top('c'),singers:top('a'),decades:top('dec'),deepest:deep||null,months:months.map(x=>x.size),busiest:busy?{date:busy.date,n:busy.songs.size}:null,hours:hours.map(x=>x.size),
    back:back?.al||null,most:often.length>=20?often:null,lost:window.INFO?.lost?.[y]||0,list}};
HD.years=()=>{const n=new Map();for(const[i,l]of allTimes())if(HD.byId.has(i))for(const y of new Set(l.map(t=>new Date(t*1000).getFullYear())))n.set(y,(n.get(y)||0)+1);return[...n].filter(x=>x[1]>=YEARSONGS).map(x=>x[0]).sort((p,q)=>q-p)};
