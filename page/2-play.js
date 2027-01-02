/* ---- the queue ----
   queue holds {s: song} in playing order, so the same song can be in it twice. base remembers the order without shuffle. */
const A=[new Audio(),new Audio()],bad=new Set(),listeners={song:[],state:[],played:[],layout:[],tools:[],eq:[],look:[]};
let live=0,queue=[],base=[],pos=-1,shuffle='',repeat='',want=false,failed=0,skipTimer,startedAt=0,heard=0,last=0,counted=false,quiet=false,unheard=false;
HD.on=(k,f)=>listeners[k].push(f);const tell=(k,s)=>listeners[k].forEach(f=>f(s));
HD.players=A;Object.defineProperty(HD,'audio',{get:()=>A[live]});HD.state={get queue(){return queue.map(e=>e.s)},get pos(){return pos},get shuffle(){return shuffle},get repeat(){return repeat}};
const sounding=()=>!!cur&&want&&(!A[live].paused||A[live].opening); // after an error the browser still says it isn't paused
const broken=a=>!!a.error||!!a.lost;
const url=s=>s.file?'guest:'+s.i:HD.source.audioUrl(s);
const mixed=list=>{list=[...list];for(let i=list.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[list[i],list[j]]=[list[j],list[i]]}return list};
/* chance alone makes clumps. Each next song is the best of 60 drawn by chance: another composer and singer than the last ones, no title of the last 60 songs, and not one heard in the last four months or often skipped, as long as there are others */
const SPREAD=500,LATELY=120*86400;
function spread(es,past=[]){const pool=mixed(es);if(pool.length<3)return pool;const out=past.slice(-60),from=out.length,at={c:new Map(),a:new Map(),al:new Map(),t:new Map()},since=(m,ks,most)=>{let d=most;for(const k of ks)if(k!=='chorus'&&m.has(k))d=Math.min(d,out.length-m.get(k));return d},now=HD.now()/1000;
  const noted=(s,i)=>{for(const k of['c','a'])for(const x of keysOf(s,k))at[k].set(x,i);at.al.set(s.al,i);at.t.set(s.b_??=bare(s.t),i)};out.forEach((e,i)=>noted(e.s,i));
  const worth=s=>since(at.c,keysOf(s,'c'),9)*2+since(at.a,keysOf(s,'a'),9)-(since(at.t,[s.b_??=bare(s.t)],61)<=60?99:0)-(since(at.al,[s.al],9)<9?6:0)-(now-(HD.timesOf(s.i).at(-1)||0)<LATELY?25:0)-20*(1-chanceOf(s))+Math.random()*3;
  while(pool.length&&out.length-from<SPREAD){let best=0,top=-1/0;for(let i=0;i<60&&i<pool.length;i++){const v=worth(pool[i].s);if(v>top){top=v;best=i}}const[e]=pool.splice(best,1);noted(e.s,out.length);out.push(e)}return[...out.slice(from),...pool]}
function arrange(now,past=[now]){if(!shuffle)queue=[...base];
  else if(shuffle==='songs'){const done=new Set(past);queue=[...past,...spread(base.filter(e=>!done.has(e)),past)]}
  else{const byAlbum=new Map();for(const e of base){const k=e.s.al||e.s;byAlbum.has(k)||byAlbum.set(k,[]);byAlbum.get(k).push(e)}
    const mine=now.s.al||now.s,first=byAlbum.get(mine);byAlbum.delete(mine);queue=[...first,...mixed(byAlbum.values()).flat()]}
  pos=queue.indexOf(now)}
/* a paused song goes on where it was, if the list it was clicked in is part of what is playing */
const resumes=ss=>{const a=A[live];if(broken(a)||a.ended)return false;const has=new Set(base.map(e=>e.s));return ss.every(s=>s.gone||has.has(s))};
/* true while Details stays with a song that was picked there or in a list. What is played by hand is shown again */
let picked_=false;
HD.play=(ss,i)=>{way=1;const now=ss[i];if(!now||now.gone)return;picked_=false;setAside(ss.filter(s=>!s.gone));sendHome();base=ss.filter(s=>!s.gone).map(s=>({s}));arrange(base[ss.slice(0,i).filter(s=>!s.gone).length]);failed=0;load(pos,true)};
/* another version of the song that plays: at its place in the queue, and at the same moment */
HD.swap=s=>{const old=queue[pos];if(!old||s.gone)return;const a=A[live],t=a.ended?0:placeOf(a),e={...old,s},i=base.indexOf(old),other=A[1-live];queue[pos]=e;if(i>=0)base[i]=e;if(other.u===url(s))other.u='';picked_=false;failed=0;load(pos,true,s.d&&t>s.d-5?0:t)};
function setMode(m){shuffle=m;const t={'':'Shuffle: off',songs:'Shuffle: songs',albums:'Shuffle: albums'}[m];put($('shuf'),'shuf',t).setAttribute('aria-pressed',!!m);if(m==='albums')el('sup','A',$('shuf'));return t}
HD.setShuffle=m=>{setMode(m);if(pos>=0)arrange(queue[pos],queue.slice(0,pos+1));changed()};
HD.setRepeat=m=>{repeat=m;const t={'':'Repeat: off',all:'Repeat: all',one:'Repeat: this song'}[m];put($('rep'),'rep',t).setAttribute('aria-pressed',!!m);if(m==='one')el('sup','1',$('rep'));changed()};
HD.addToQueue=ss=>{const es=ss.map(s=>({s}));base.push(...es);if(shuffle==='songs')for(const e of es)queue.splice(pos+1+Math.floor(Math.random()*(queue.length-pos)),0,e);else queue=queue.concat(es);if(pos<0&&queue.length)load(0,false);else changed()};
HD.playNext=ss=>{if(pos<0)return HD.addToQueue(ss);const es=ss.map(s=>({s})),i=base.indexOf(queue[pos])+1;base=[...base.slice(0,i),...es,...base.slice(i)];queue=[...queue.slice(0,pos+1),...es,...queue.slice(pos+1)];changed()};
/* at a place in the queue. Gives a function that takes them out again */
HD.insert=(ss,i)=>{if(pos<0)return HD.addToQueue(ss);const es=ss.map(s=>({s})),now=queue[pos],before=queue[i-1];queue.splice(i,0,...es);pos=queue.indexOf(now);if(shuffle)base.splice(before?base.indexOf(before)+1:0,0,...es);else base=[...queue];changed();
  return()=>{const out=new Set(es),on=queue[pos];out.delete(on);queue=queue.filter(e=>!out.has(e));base=base.filter(e=>!out.has(e));pos=queue.indexOf(on);changed()}};
HD.move=(from,to)=>{const now=queue[pos];queue.splice(to,0,...queue.splice(from,1));pos=queue.indexOf(now);if(!shuffle)base=[...queue];changed()};
HD.remove=i=>{const[e]=queue.splice(i,1);base.splice(base.indexOf(e),1);if(i===pos)load(Math.min(pos,queue.length-1),sounding()&&pos<queue.length);else{if(i<pos)pos--;changed()}};
/* leaves the current song. Gives a function that brings the others back */
HD.clearQueue=()=>{const old=[queue,base],e=queue[pos];queue=e?[e]:[];base=[...queue];pos=e?0:-1;changed();return()=>{const now=queue[pos];[queue,base]=old;pos=now?queue.indexOf(now):-1;if(now&&pos<0){queue.push(now);base.push(now);pos=queue.length-1}changed()}};
/* the next song still in the library, from place n in direction k, or -1 */
const usable=(n,k)=>{while(queue[n]?.s.gone)n+=k;return queue[n]?n:-1};
const follows=()=>{const n=usable(pos+1,1);return n>=0||repeat!=='all'||shuffle?n:usable(0,1)};
let way=1;
HD.step=(k,auto,swept)=>{if(!queue.length)return;const a=A[live];if(k<0&&!auto&&!swept&&a.currentTime>4){a.currentTime=0;return}
  if(k>0){skipped(auto);if(!auto)passedOver()}if(k>0&&follows()<0)topUp();way=k;let n=usable(pos+k,k);if(n<0&&k<0){way=1;n=repeat==='all'?usable(queue.length-1,-1):usable(0,1)}
  if(n<0&&repeat==='all'){if(shuffle){const e=base[Math.floor(Math.random()*base.length)];arrange(shuffle==='albums'?base.find(x=>x.s.al===e.s.al):e);if(shuffle==='songs')pos=0;n=usable(shuffle==='albums'?0:pos,1)}else n=usable(0,1)}
  if(n<0){if(auto){want=false;paintState()}return}load(n,auto||want)};
HD.toggle=()=>{clearTimeout(skipTimer);const a=A[live];if(!cur){playChosen();return}failed=0;
  if(sounding()){want=false;endFade();a.pause();if(a.opening)paintState()}else if(cur.gone)HD.step(1,true);else if(broken(a))load(pos,true);else if(a.ended){const n=follows();load(n<0?Math.max(0,usable(0,1)):n,true)}else{want=true;start(a)}};
const start=a=>{if(!snd.on&&HD.source.supportsDirectAudio){snd.enableHttp();return}snd.wake().then(auto.wake);snd.context?.resume();if(a.opening){paintState();return}a.play().catch(e=>{if(e.name==='NotAllowedError'){want=false;HD.say('Press play to start.');paintState()}})};
/* u, the link, stays the mark of which song a player holds. With the sound tools on, the song itself comes from the folder a moment later */
const letGo=a=>{if(a.blob){URL.revokeObjectURL(a.blob);a.blob=null}};
function attach(a,u,s,at=0){a=fitting(a,u?s:null);a.what=s;a.pause();a.u=u;a.at=at;a.due=!!at;a.lost=false;a.opening=null;a.from=0;if(at)a.addEventListener('loadedmetadata',()=>{if(a.u===u){a.currentTime=at;a.due=false}},{once:true});
  const cached=s&&(s.file||HD.offline?.has(s.i)||kept.has(s.i));
  if(!u){letGo(a);a.removeAttribute('src');return a}
  if(!cached&&HD.source.directStream&&!a.flow){letGo(a);if(HD.source.usesCors)a.crossOrigin='anonymous';else a.removeAttribute('crossorigin');a.src=(at||a!==A[live]||APPLE)&&HD.source.whole?HD.source.whole(u):u;
    if(snd.on&&skip&&!at&&!HD.source.isCompact?.()){const mark=u;openSong(s).then(file=>{if(a.u===mark)skipLead(a,file,mark)}).catch(()=>{})}return a}
  if(!cached&&!snd.on&&HD.source.kind==='file'){letGo(a);a.src=u;return a}
  if(a.src){a.removeAttribute('src');a.load()}letGo(a);const mine=a.opening={};
  openSong(s).then(file=>{if(a.opening!==mine)return;a.opening=null;if(a.flow)a.open(file);else{a.blob=URL.createObjectURL(file);a.src=a.blob}if(skip&&!at)skipLead(a,file,a.u);if(a===A[live]&&want)start(a)},e=>{if(a.opening!==mine)return;a.opening=null;if(/NotAllowed|Security/.test(e.name)&&HD.source.kind==='file')return snd.off();a.lost=true;a.onerror()});return a}
/* puts new players in place of the present ones, and carries on where the song was */
/* where the song is, or will be: the length is known a moment before the jump to its place */
const placeOf=a=>a.readyState&&!a.due?a.currentTime:a.at||0;
function rewire(make){endFade();const a=A[live],t=a.ended?0:placeOf(a);for(const x of A){for(const e of EVENTS)x[e]=null;x.pause();x.removeAttribute('src');x.load()}
  A.splice(0,2,make(),make());A.forEach(wire);live=0;tried='';let b=A[0];if(cur&&!cur.gone){b=attach(b,url(cur),cur,t);b.song=cur;last=t}volume();if(want&&cur)start(b);paintState()}

function load(p,go,at=0,fade=false){stopWaiting();rescued=null;note();entry=null;clearTimeout(skipTimer);if(!fade)endFade();
  if(go&&!snd.on&&HD.source.supportsDirectAudio){cur=null;snd.enableHttp()}
  pos=p;cur=queue[p]?.s||null;want=go&&!!cur;heard=last=0;counted=unheard=false;
  const other=A[1-live],u=cur?url(cur):'';let a=A[live];if(other.armed&&(other.u!==u||!a.ended))other.disarm();
  if(u&&other.u===u&&other.readyState&&!broken(other)){if(!fade)a.pause();live=1-live;a=other;if(!a.armed&&Math.abs(a.currentTime-(a.from||0))>.05)a.currentTime=a.from||0}
  else if(u&&a.u===u&&!broken(a)&&!a.opening)a.currentTime=at||a.from||0;
  else a=attach(a,u,cur,at);
  const old=A[1-live];if(HD.source.directStream&&!fade&&!old.flow&&old.u){old.u='';old.opening=null;letGo(old);old.removeAttribute('src');old.load()} // it would go on loading
  a.song=cur;a.levelled=null;tried='';volume();showNow();if(cur)tell('song',cur);if(cur&&!u){if(go)HD.step(way,true)}else if(go)start(a);changed()}
/* is it the song, or is the whole drive gone? */
function fail(){const s=cur,t=last||A[live].at||0;if(rescue(t))return;if(!want)return giveUp();const mine=broke={};HD.driveGone().then(gone=>{if(broke!==mine||cur!==s)return;broke=null;if(!want)return giveUp();if(gone)waitForDrive(t);else giveUp()})}
let broke=null;
/* the sound stopped long before its end: the rest could not be read */
const tooEarly=a=>a.currentTime>0&&cur.d-a.currentTime>5&&!bad.has(cur.i);
function giveUp(){bad.add(cur.i);failed++;if(!want){mark();return}
  if(failed>=3){want=false;failed=0;const end=queue.slice(Math.max(0,pos-2),pos+1).map(e=>/\.\w+$/.exec(e.s.f||'')?.[0].toLowerCase());HD.say(end[0]&&end[0]!=='.flac'&&end.every(x=>x===end[0])?'This browser cannot play these '+end[0]+' songs.':'Three songs in a row would not play. Is the drive connected?');paintState();return}
  HD.say('Cannot play '+cur.t+'. Skipping it.');mark();skipTimer=setTimeout(()=>HD.step(way,true),700)}

/* what is practised now: {s: the song, a and b: from and to in seconds or null, rep: again and again, rate in percent}. See 8gb-practice.js */
let drill=null;
/* seconds of this song that are here already, from where it is */
const ahead=a=>{const t=a.currentTime,b=a.buffered;for(let i=0;i<b.length;i++)if(b.start(i)<=t+.1&&t<=b.end(i))return b.end(i)>=a.duration-1||a.readyState===4&&a.networkState===1?1/0:b.end(i)-t;return 0}; // a browser that rests has as much as it wants
/* Over a network the song that plays comes first. Others are loaded once it has enough for a while */
const calm=()=>!HD.source.directStream||A[live].flow||ahead(A[live])>=10;
/* and pictures and words once it sounds, or after 4 seconds */
const afterStart=f=>{const a=A[live];if(!HD.source.directStream||!cur||!want||a.readyState>2)return f();let t;const go=()=>{clearTimeout(t);a.removeEventListener('playing',go);f()};t=setTimeout(go,4000);a.addEventListener('playing',go)};
/* the next song is loaded early into the other player, which keeps the gap short */
let tried='';function prepare(a){const near=a.duration-a.currentTime<=15+fadeFor;if(fading||!near&&!(HD.source.directStream&&heard>=5&&calm()))return;if(near&&follows()<0)topUp();const e=repeat==='one'?null:queue[follows()],u=e?url(e.s):'';if(!u||tried===u||a.u===u)return;tried=u;attach(A[1-live],u,e.s);if(level&&!e.s.gone)levelOf(e.s)}
HD.enough=d=>Math.min(d/2,240);
function listen(a){const d=a.currentTime-last;last=a.currentTime;if(d>0&&d<1.5){heard||(startedAt=Date.now());heard+=d;if(quiet&&!counted)unheard=true}if(!counted&&a.duration&&heard>=HD.enough(a.duration)){counted=true;if(!unheard)tell('played',cur)}}
/* ---- listening without counting ---- for guests, or for a night. What plays meanwhile is in no count, no history and no skips, and goes to no one. It ends with the page, so that it can't be forgotten */
Object.defineProperty(HD,'quiet',{get:()=>quiet});HD.setQuiet=on=>{if(quiet===on)return;quiet=on;/* the song that plays now is none that counts, whether it began under it or goes on under it */if(!counted&&(heard||sounding()))unheard=true;$('quiet').checked=on;paintQuiet();tell('state');HD.say(on?'What plays now is not counted, until you turn this off or close Oli.':'What plays is counted again, from the next song on.')};
const quietMark=(par,word)=>{const b=put(el('button',null,par,word?'btn quiet_':'quiet_'),'quiet',word?null:'Not counted. Click to count again');if(word)el('span',word,b);b.onclick=e=>{e.stopPropagation();HD.setQuiet(false)};return b},paintQuiet=()=>{$('bar').querySelector('.quiet_')?.remove();if(quiet)quietMark($('bar'))};
let dragging=false,savedAt=0;
/* the song has ended, or only silence is left */
const over=()=>{way=1;if(lastOne())return sleepNow();sleepCount();if(repeat==='one')load(pos,true);else HD.step(1,true)};
const EVENTS=['onplay','onpause','onplaying','onseeking','onseeked','ontimeupdate','ondurationchange','onended','onerror'];
/* until the server has made a song, its length is what the library says, and a jump past what is already here waits for the whole song */
/* Safari, and every browser on an iPhone, only takes sound that can be had in parts, so it waits for the whole song */
const APPLE=/^Apple/.test(navigator.vendor);
const LENGTH=Object.getOwnPropertyDescriptor(HTMLMediaElement.prototype,'duration').get,PLACE=Object.getOwnPropertyDescriptor(HTMLMediaElement.prototype,'currentTime');
/* Chrome says that such a song has no end, or for AAC, that it ends where it is now and that no other place can be had */
const noEnd=a=>LENGTH.call(a)===1/0,unfinished=a=>noEnd(a)||LENGTH.call(a)>0&&/\/stream\//.test(a.src)&&!a.src.endsWith('&whole=1')&&a.seekable.length>0&&!a.seekable.end(a.seekable.length-1);
const growing=a=>Object.defineProperties(a,{duration:{configurable:true,get(){return unfinished(a)?a.what?.d||NaN:LENGTH.call(a)}},
  currentTime:{configurable:true,get(){return PLACE.get.call(a)},set(t){const here=()=>{for(let i=0;i<a.buffered.length;i++)if(a.buffered.start(i)<=t&&t<a.buffered.end(i))return true;return false};
    if(!unfinished(a)||!HD.source.whole||a.src.endsWith('&whole=1')||noEnd(a)&&here())return PLACE.set.call(a,t);
    const on=!a.paused,u=a.u;a.at=t;a.due=true;a.addEventListener('loadedmetadata',()=>{if(a.u===u){PLACE.set.call(a,t);a.due=false}},{once:true});a.src=HD.source.whole(a.src);if(on)a.play().catch(()=>{})}}});
const wire=a=>{if(!a.flow){growing(a);a.defaultPlaybackRate=a.playbackRate=drill?drill.rate/100:1}a.preload='auto';const mine=f=>()=>{if(a===A[live]&&cur)f()};
  a.onplay=a.onpause=mine(()=>{if(a.paused){if(!a.ended)endFade();note();joinNext()}paintState();savePlace()});a.onplaying=mine(()=>{failed=0;if(bad.delete(cur.i))mark();paintLine()});a.onseeking=mine(()=>{last=a.currentTime;silentFrom=null});a.onseeked=mine(()=>{paintTime();paintLine();drillAt()});
  a.ontimeupdate=mine(()=>{listen(a);if(drillNow(a)){paintTime();paintLine()}else{if(endIsSilent(a)){silentFrom=null;return over()}paintTime();prepare(a);joinNext();crossfade(a);paintLine()}if(Math.abs(a.currentTime-savedAt)>5)savePlace()});a.ondurationchange=mine(paintTime);
  a.onended=mine(()=>{listen(a);if(looping()){a.currentTime=drill.a;return start(a)}note();if(!tooEarly(a))return over();const s=cur,t=a.currentTime;if(!rescue(t))HD.driveGone().then(gone=>{if(cur===s&&want)gone?waitForDrive(t):over()})});a.onerror=()=>{if(!a.u)return;if(a.flow&&!a.lost)return otherwise(a);if(a===A[live])fail();else a.u=''}};A.forEach(wire);
/* volume = slider x levelling x crossfade. The page can only turn songs down, so a positive gain counts as 1. */
let volume_=setting('volume',100),muted=false,level=setting('level','ra'),fadeFor=setting('fade',0),fading=null;
/* a song without tags is levelled by its measured loudness, to the -18 LUFS that ReplayGain aims at. The figure comes from this browser or from the server */
const askedLoud=new Map(),lufsOf=s=>{const k=whole.of(s),i=k&&typeof k.i==='number'?k.i:askedLoud.get(s.i);
  if(i===undefined&&HD.source.loudness&&s.al&&!s.file){askedLoud.set(s.i,null);HD.source.loudness(s).then(v=>{askedLoud.set(s.i,v);volume()},()=>{})}return i??null};
const levelOf=s=>{const tagged=s[level]??s[level==='ra'?'rt':'ra'];if(tagged!=null)return tagged;let i=lufsOf(s);if(i==null||i<=-70)return null;
  /* by album: all its songs by the same amount, once each of them is known */
  if(level==='ra'&&s.al?.s.length>1){let power=0,time=0;for(const x of s.al.s){const v=x===s?i:whole.known.get(x.i)?.i??askedLoud.get(x.i);if(typeof v!=='number'){time=0;break}power+=(x.d||1)*10**(v/10);time+=x.d||1}if(time)i=10*Math.log10(power/time)}return-18-i};
/* what is learnt while a song plays counts from the next time on, or the sound would jump in the middle of it */
const gainNow=a=>{const s=a.song;if(!level||!s||s.gone)return 0;const had=a.levelled,now=performance.now();if(had?.s===s&&had.level===level&&(had.gain!=null||now-had.at>3000))return had.gain||0;
  a.levelled={s,level,gain:levelOf(s),at:had?.s===s&&had.level===level?had.at:now};return a.levelled.gain||0};
function volume(){const x=fading?Math.min(1,(performance.now()-fading.at)/fading.ms):1;
  for(const a of A){const gain=gainNow(a),part=!fading?1:a===A[live]?Math.sin(x*Math.PI/2):Math.cos(x*Math.PI/2);a.volume=Math.min(1,Math.max(0,(snd.on?1:hush*(volume_/100)**2)*Math.min(1,10**(gain/20))*part));a.muted=muted&&!snd.on}
  if(snd.on)snd.master.gain.setTargetAtTime(muted?0:hush*(volume_/100)**2,snd.context.currentTime,.02);
  if(fading&&x>=1)endFade()}
function endFade(){if(!fading)return;clearInterval(fading.timer);fading=null;const b=A[1-live];b.pause();b.u='';volume()}
/* starts the next song while this one still sounds. Not into or out of songs shorter than two fades */
function crossfade(a){if(!fadeFor||fading||!want||repeat==='one'||lastOne()||!a.duration||a.duration-a.currentTime>fadeFor)return;const n=follows(),e=queue[n],b=A[1-live];
  if(!e||n===pos||a.duration<2*fadeFor||b.u!==url(e.s)||!b.duration||b.duration<2*fadeFor)return;
  fading={at:performance.now(),ms:Math.max(100,(a.duration-a.currentTime)*1000/(a.playbackRate||1))};sleepCount();load(n,true,0,true);fading.timer=setInterval(volume,50)}

/* saved so that the page can carry on after it is reopened */
/* songs a to b of the queue. base holds their places in the order without shuffle */
const inRanks=l=>{const at=new Map([...l].sort((p,q)=>p-q).map((x,i)=>[x,i]));return l.map(x=>at.get(x))};
const queueNow=(a=0,b=queue.length)=>{const at=new Map(base.map((e,i)=>[e,i])),es=queue.slice(a,b);return{ids:es.map(e=>e.s.i),base:inRanks(es.map(e=>at.get(e))),shuffle,repeat,...es.some(e=>e.why)?{why:es.map((_,i)=>whyOf(a+i))}:{},...dj?{dj:[dj.key,dj.memory,dj.start]}:{}}};
let saveTimer;const saveQueue=()=>{clearTimeout(saveTimer);saveTimer=null;if(!HD.source.passing)try{HD.store.change('queue',()=>({...queueNow(),names:queue.length>1000?null:queue.map(e=>e.s.t),name:queueName}))}catch(e){}};
const savePlace=()=>{if(!cur||HD.source.passing)return;const a=A[live];savedAt=placeOf(a);try{HD.store.change('place',()=>({pos,t:savedAt}))}catch(e){}};
function changed(){if(!ready)return;clearTimeout(saveTimer);saveTimer=setTimeout(saveQueue,200);savePlace();joinNext();panel();mark();keepLater();mini?.next()}
addEventListener('pagehide',()=>{if(saveTimer)saveQueue();savePlace()});
const takeQueue=q=>{queue=q.ids.map((i,n)=>({s:HD.byId.get(i)||{i,t:q.names?.[n]||'Song no longer in the library',a:[],gone:true}}));base=[];queue.forEach((e,n)=>base[q.base?.[n]??n]=e);base=base.filter(Boolean);
  if(q.why)queue.forEach((e,n)=>q.why[n]&&Object.assign(e,because({why:q.why[n]},queue[n-1]?.s)));if(DJS[q.dj?.[0]]){callIn(q.dj[0],q.dj[1]||{});dj.start=q.dj[2]}};
let ready=false;function resume(){const q=HD.source.passing?null:HD.store.get('queue'),place=HD.store.get('place');setMode(q?.shuffle||'');HD.setRepeat(q?.repeat||'');ready=true;if(!q?.ids?.length)return;takeQueue(q);queueName=q.name||'';
  if(place&&queue[place.pos])load(place.pos,false,place.t);else load(0,false)}
