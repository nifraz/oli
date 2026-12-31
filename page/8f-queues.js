/* ---- queues that are set aside ---- by themselves, when another list begins. The last ten stay, and those with a name. "queues" holds them, the newest first */
const EARLIER=10,LONGQUEUE=500;let queueName='';
const goodQueue=q=>!!q&&listOf(q.ids,text)&&q.ids.length>0&&Number.isInteger(q.pos)&&q.pos>=0&&q.pos<q.ids.length,savedQueues=()=>{const l=HD.store.get('queues',[]);return Array.isArray(l)?l.filter(goodQueue):[]};
const queueTitle=()=>dj?dj.name:queue.every(e=>e.s.al===cur.al)?cur.al?.t||cur.t:cur.t+' and others';
/* the one that plays, as it is saved: not more than 500 songs, 50 of them from before this one */
const asSaved=()=>{const from=queue.length>LONGQUEUE?Math.max(0,pos-50):0,to=Math.min(queue.length,from+LONGQUEUE),q=queueNow(from,to),a=A[live];return{...q,pos:pos-from,t:a.readyState?a.currentTime:a.at||0,title:queueTitle(),name:queueName,at:Math.floor(Date.now()/1000)}};
/* next: the songs that will play now. The same list again is still the same queue */
function setAside(next){if(!cur||!ready||HD.source.passing)return;const same=next&&next.length===base.length&&next.every((s,i)=>s===base[i].s);if(same)return;const name=queueName;
  if(queue.length>1&&(name||pos>0||A[live].currentTime>=30)){const q=asSaved(),key=q.ids.join();let n=0;HD.store.change('queues',()=>[q,...savedQueues().filter(o=>name?o.name!==name:o.name||o.ids.join()!==key)].filter(o=>o.name||++n<=EARLIER))}queueName=''}
HD.queues=()=>savedQueues().filter(q=>!q.name||q.name!==queueName).sort((p,q)=>!!q.name-!!p.name).map(q=>({...q,title:q.name||q.title||'',song:HD.byId.get(q.ids[q.pos])||{t:'a song that left the library',a:[]}}));
const isQueue=(p,q)=>p.at===q.at&&p.name===q.name&&p.ids.length===q.ids.length&&p.ids[0]===q.ids[0],withoutQueue=q=>HD.store.change('queues',()=>savedQueues().filter(o=>!isQueue(o,q)));
HD.swapQueue=i=>{const q=HD.queues()[i];if(!q)return;const here=q.ids.map((id,n)=>({n,s:HD.byId.get(id)})).filter(e=>e.s);if(!here.length){withoutQueue(q);return HD.say('None of its songs are in the library now.')}
  setAside();if(!q.name)withoutQueue(q);sendHome();failed=0;way=1;const at=here.findIndex(e=>e.n>=q.pos),go=at<0?here.length-1:at,kept=here.map(e=>e.n);
  setMode(q.shuffle||'');HD.setRepeat(q.repeat||'');takeQueue({...q,ids:kept.map(n=>q.ids[n]),base:inRanks(kept.map(n=>q.base?.[n]??n)),why:q.why&&kept.map(n=>q.why[n])});queueName=q.name||'';picked_=false;load(go,true,here[go].n===q.pos?q.t:0);HD.say('Back in '+q.title+'.')};
HD.keepQueue=(name,q)=>{name=free(name,savedQueues().filter(o=>q?!isQueue(o,q):o.name!==queueName));if(q)HD.store.change('queues',()=>savedQueues().map(o=>isQueue(o,q)?{...o,name}:o));else if(cur){const old=queueName;queueName=name;HD.store.change('queues',()=>[asSaved(),...savedQueues().filter(o=>!old||o.name!==old)]);saveQueue()}};
HD.openQueues=()=>{const d=$('queues'),box=d.querySelector('.list'),none=d.querySelector('.none'),now=Date.now()/1000,when=t=>{const n=Math.floor((now-t)/86400);return n<1?'today':n<2?'yesterday':n<30?n+' days ago':day(t)};
  const paint=()=>{box.replaceChildren();const l=HD.queues(),row=(q,i)=>{const r=el('div',null,box,'qrow'),b=el('button',null,r,'q');HD.cover(q.song.al,40,b);const t=el('span',null,b);el('b',q.title,t,'cut');el('span',many(q.ids.length,'song')+', at '+q.song.t+', '+fmt(Math.floor(q.t))+(i<0?' · playing now':' · '+when(q.at)),t,'m s cut');b.onclick=()=>{d.close();if(i>=0)HD.swapQueue(i)};
      const keep=put(el('button',null,r,'ic keep'),q.name?'edit':'pin',q.name?'Another name':'Keep this queue under a name');keep.onclick=async()=>{const name=await askName(q.name?'New name':'Name of this queue',q.title);if(!name||name===q.name)return;HD.keepQueue(name,i<0?null:q);paint()};
      if(i>=0)put(el('button',null,r,'ic rm'),'x','Remove '+q.title).onclick=()=>{const old=savedQueues();withoutQueue(q);paint();HD.say('Removed the queue '+q.title+'.',()=>{HD.store.change('queues',()=>old);paint()})}};
    if(queue.length&&cur)row({...asSaved(),ids:queue.map(e=>e.s.i),title:queueName||queueTitle(),song:cur},-1);l.forEach(row);none.hidden=l.length>0};
  paint();if(!d.open)d.showModal()};
