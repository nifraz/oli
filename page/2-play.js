/* ---- the queue ----
   queue holds {s: song} in playing order, so the same song can be in it twice. base remembers the order without shuffle. */
const A=[new Audio(),new Audio()],bad=new Set(),listeners={song:[],state:[],played:[],layout:[]};
let live=0,queue=[],base=[],pos=-1,shuffle='',repeat='',want=false,failed=0,skipTimer,heard=0,last=0,counted=false;
HD.on=(k,f)=>listeners[k].push(f);const tell=(k,s)=>listeners[k].forEach(f=>f(s));
HD.players=A;Object.defineProperty(HD,'audio',{get:()=>A[live]});HD.state={get queue(){return queue.map(e=>e.s)},get pos(){return pos},get shuffle(){return shuffle},get repeat(){return repeat}};
const sounding=()=>!!cur&&want&&!A[live].paused; // after an error the browser still says it isn't paused
const url=s=>s.al&&!s.gone?enc(within(s.al,s.f)):'';
const mixed=list=>{list=[...list];for(let i=list.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[list[i],list[j]]=[list[j],list[i]]}return list};
function arrange(now,past=[now]){if(!shuffle)queue=[...base];
  else if(shuffle==='songs'){const done=new Set(past);queue=[...past,...mixed(base.filter(e=>!done.has(e)))]}
  else{const byAlbum=new Map();for(const e of base){const k=e.s.al||e.s;byAlbum.has(k)||byAlbum.set(k,[]);byAlbum.get(k).push(e)}
    const mine=now.s.al||now.s,first=byAlbum.get(mine);byAlbum.delete(mine);queue=[...first,...mixed(byAlbum.values()).flat()]}
  pos=queue.indexOf(now)}
/* a paused song goes on where it was, if the list it was clicked in is part of what is playing */
const resumes=ss=>{const a=A[live];if(a.error||a.ended)return false;const has=new Set(base.map(e=>e.s));return ss.every(s=>s.gone||has.has(s))};
HD.play=(ss,i)=>{way=1;const now=ss[i];if(!now||now.gone)return;base=ss.filter(s=>!s.gone).map(s=>({s}));arrange(base[ss.slice(0,i).filter(s=>!s.gone).length]);failed=0;load(pos,true)};
function setMode(m){shuffle=m;const t={'':'Shuffle: off',songs:'Shuffle: songs',albums:'Shuffle: albums'}[m];put($('shuf'),'shuf',t).setAttribute('aria-pressed',!!m);if(m==='albums')el('sup','A',$('shuf'));return t}
HD.setShuffle=m=>{setMode(m);if(pos>=0)arrange(queue[pos],queue.slice(0,pos+1));changed()};
HD.setRepeat=m=>{repeat=m;const t={'':'Repeat: off',all:'Repeat: all',one:'Repeat: this song'}[m];put($('rep'),'rep',t).setAttribute('aria-pressed',!!m);if(m==='one')el('sup','1',$('rep'));changed()};
HD.addToQueue=ss=>{const es=ss.map(s=>({s}));base.push(...es);if(shuffle==='songs')for(const e of es)queue.splice(pos+1+Math.floor(Math.random()*(queue.length-pos)),0,e);else queue=queue.concat(es);if(pos<0&&queue.length)load(0,false);else changed()};
HD.playNext=ss=>{if(pos<0)return HD.addToQueue(ss);const es=ss.map(s=>({s})),i=base.indexOf(queue[pos])+1;base=[...base.slice(0,i),...es,...base.slice(i)];queue=[...queue.slice(0,pos+1),...es,...queue.slice(pos+1)];changed()};
HD.move=(from,to)=>{const now=queue[pos];queue.splice(to,0,...queue.splice(from,1));pos=queue.indexOf(now);if(!shuffle)base=[...queue];changed()};
HD.remove=i=>{const[e]=queue.splice(i,1);base.splice(base.indexOf(e),1);if(i===pos)load(Math.min(pos,queue.length-1),sounding()&&pos<queue.length);else{if(i<pos)pos--;changed()}};
/* leaves the current song. Gives a function that brings the others back */
HD.clearQueue=()=>{const old=[queue,base],e=queue[pos];queue=e?[e]:[];base=[...queue];pos=e?0:-1;changed();return()=>{const now=queue[pos];[queue,base]=old;pos=now?queue.indexOf(now):-1;if(now&&pos<0){queue.push(now);base.push(now);pos=queue.length-1}changed()}};
/* the next song still in the library, from place n in direction k, or -1 */
const usable=(n,k)=>{while(queue[n]?.s.gone)n+=k;return queue[n]?n:-1};
const follows=()=>{const n=usable(pos+1,1);return n>=0||repeat!=='all'||shuffle?n:usable(0,1)};
let way=1;
HD.step=(k,auto)=>{if(!queue.length)return;const a=A[live];if(k<0&&!auto&&a.currentTime>4){a.currentTime=0;return}
  way=k;let n=usable(pos+k,k);if(n<0&&k<0){way=1;n=repeat==='all'?usable(queue.length-1,-1):usable(0,1)}
  if(n<0&&repeat==='all'){if(shuffle){const e=base[Math.floor(Math.random()*base.length)];arrange(shuffle==='albums'?base.find(x=>x.s.al===e.s.al):e);if(shuffle==='songs')pos=0;n=usable(shuffle==='albums'?0:pos,1)}else n=usable(0,1)}
  if(n<0){if(auto){want=false;paintState()}return}load(n,auto||want)};
HD.toggle=()=>{clearTimeout(skipTimer);const a=A[live];if(!cur){playChosen();return}failed=0;
  if(sounding()){want=false;endFade();a.pause()}else if(cur.gone)HD.step(1,true);else if(a.error)load(pos,true);else if(a.ended){const n=follows();load(n<0?Math.max(0,usable(0,1)):n,true)}else{want=true;start(a)}};
const start=a=>a.play().catch(e=>{if(e.name==='NotAllowedError'){want=false;HD.say('Press play to start.');paintState()}});

function load(p,go,at=0,fade=false){clearTimeout(skipTimer);if(!fade)endFade();pos=p;cur=queue[p]?.s||null;want=go&&!!cur;heard=last=0;counted=false;
  const other=A[1-live],u=cur?url(cur):'';let a=A[live];
  if(u&&other.u===u&&other.readyState&&!other.error){if(!fade)a.pause();live=1-live;a=other;if(a.currentTime)a.currentTime=0}
  else if(u&&a.u===u&&!a.error)a.currentTime=at;
  else{a.pause();a.u=u;if(u){a.src=u;if(at)a.addEventListener('loadedmetadata',()=>{if(a.u===u)a.currentTime=at},{once:true})}else a.removeAttribute('src')}
  a.song=cur;tried='';volume();showNow();if(cur)tell('song',cur);if(cur&&!u){if(go)HD.step(way,true)}else if(go)start(a);changed()}
function fail(){bad.add(cur.i);failed++;if(!want){mark();return}
  if(failed>=3){want=false;failed=0;const end=queue.slice(Math.max(0,pos-2),pos+1).map(e=>/\.\w+$/.exec(e.s.f||'')?.[0].toLowerCase());HD.say(end[0]&&end[0]!=='.flac'&&end.every(x=>x===end[0])?'This browser cannot play these '+end[0]+' songs.':'Three songs in a row would not play. Is the drive connected?');paintState();return}
  HD.say('Cannot play '+cur.t+'. Skipping it.');mark();skipTimer=setTimeout(()=>HD.step(way,true),700)}

/* the next song is loaded early into the other player, which keeps the gap short */
let tried='';function prepare(a){if(fading||a.duration-a.currentTime>15+fadeFor)return;const e=repeat==='one'?null:queue[follows()],u=e?url(e.s):'';if(!u||tried===u||a.u===u)return;tried=u;const b=A[1-live];b.pause();b.u=u;b.src=u}
HD.enough=d=>Math.min(d/2,240);
function listen(a){const d=a.currentTime-last;last=a.currentTime;if(d>0&&d<1.5)heard+=d;if(!counted&&a.duration&&heard>=HD.enough(a.duration)){counted=true;tell('played',cur)}}
let dragging=false,savedAt=0;
for(const a of A){a.preload='auto';const mine=f=>()=>{if(a===A[live]&&cur)f()};
  a.onplay=a.onpause=mine(()=>{if(a.paused&&!a.ended)endFade();paintState();savePlace()});a.onplaying=mine(()=>{failed=0;if(bad.delete(cur.i))mark()});a.onseeking=mine(()=>last=a.currentTime);a.onseeked=mine(()=>{paintTime();paintLine()});
  a.ontimeupdate=mine(()=>{listen(a);paintTime();prepare(a);crossfade(a);paintLine();if(Math.abs(a.currentTime-savedAt)>5)savePlace()});a.ondurationchange=mine(paintTime);
  a.onended=mine(()=>{listen(a);way=1;if(repeat==='one')load(pos,true);else HD.step(1,true)});a.onerror=()=>{if(!a.u)return;if(a===A[live])fail();else a.u=''}}
/* volume = slider x levelling x crossfade. The page can only turn songs down, so a positive gain counts as 1. */
let volume_=setting('volume',100),muted=false,level=setting('level','ra'),fadeFor=setting('fade',0),fading=null;
function volume(){const x=fading?Math.min(1,(performance.now()-fading.at)/fading.ms):1;
  for(const a of A){const gain=level&&a.song?.[level]||0,part=!fading?1:a===A[live]?Math.sin(x*Math.PI/2):Math.cos(x*Math.PI/2);a.volume=Math.min(1,Math.max(0,(volume_/100)**2*Math.min(1,10**(gain/20))*part));a.muted=muted}
  if(fading&&x>=1)endFade()}
function endFade(){if(!fading)return;clearInterval(fading.timer);fading=null;const b=A[1-live];b.pause();b.u='';volume()}
/* starts the next song while this one still sounds. Not into or out of songs shorter than two fades */
function crossfade(a){if(!fadeFor||fading||!want||repeat==='one'||!a.duration||a.duration-a.currentTime>fadeFor)return;const n=follows(),e=queue[n],b=A[1-live];
  if(!e||n===pos||a.duration<2*fadeFor||b.u!==url(e.s)||!b.duration||b.duration<2*fadeFor)return;
  fading={at:performance.now(),ms:Math.max(100,(a.duration-a.currentTime)*1000)};load(n,true,0,true);fading.timer=setInterval(volume,50)}

/* saved so that the page can carry on after it is reopened */
let saveTimer;const saveQueue=()=>{clearTimeout(saveTimer);saveTimer=null;try{const at=new Map(base.map((e,i)=>[e,i]));HD.store.change('queue',()=>({ids:queue.map(e=>e.s.i),names:queue.length>1000?null:queue.map(e=>e.s.t),base:queue.map(e=>at.get(e)),shuffle,repeat}))}catch(e){}};
const savePlace=()=>{if(!cur)return;savedAt=A[live].currentTime;try{HD.store.change('place',()=>({pos,t:savedAt}))}catch(e){}};
function changed(){if(!ready)return;clearTimeout(saveTimer);saveTimer=setTimeout(saveQueue,200);savePlace();panel();mark()}
addEventListener('pagehide',()=>{if(saveTimer)saveQueue();savePlace()});
let ready=false;function resume(){const q=HD.store.get('queue'),place=HD.store.get('place');setMode(q?.shuffle||'');HD.setRepeat(q?.repeat||'');ready=true;if(!q?.ids?.length)return;
  queue=q.ids.map((i,n)=>({s:HD.byId.get(i)||{i,t:q.names?.[n]||'Song no longer in the library',a:[],gone:true}}));base=[];queue.forEach((e,n)=>base[q.base?.[n]??n]=e);base=base.filter(Boolean);
  if(place&&queue[place.pos]){load(place.pos,false,place.t);$('seek').value=0}else load(0,false)}
