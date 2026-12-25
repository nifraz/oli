/* ---- when the drive drops out ---- with the sound tools, this song and the next three are kept in memory, so the music goes on. When nothing is left, Oli waits, and goes on at the same second when the drive is back */
const KEEPNEXT=3,MOSTKEPT=4e8;let kept=new Map(),keeping=0,keepSoon,away=null;HD.keepAfter=5000;
const nextOnes=()=>{const out=[cur];for(let i=pos+1;out.length<=KEEPNEXT&&queue[i];i++)if(!queue[i].s.gone)out.push(queue[i].s);return out};
const keepSongs=async()=>{const mine=++keeping,want_=nextOnes();for(const i of kept.keys())if(!want_.some(s=>s.i===i))kept.delete(i);let size=0;for(const b of kept.values())size+=b.size;
  for(const s of want_){if(kept.has(s.i))continue;try{const f=await openSong(s);if(mine!==keeping||size+f.size>MOSTKEPT)return;const b=new Blob([await f.arrayBuffer()],{type:f.type});if(mine!==keeping)return;kept.set(s.i,b);size+=b.size}catch(e){return}}};
/* some seconds after a song has started, so that skipping through songs reads nothing */
const keepLater=()=>{clearTimeout(keepSoon);if(snd.on&&cur&&!cur.gone)keepSoon=setTimeout(()=>{if(snd.on&&cur&&want&&!away)keepSongs()},HD.keepAfter)};
HD.on('song',keepLater);HD.on('tools',()=>{if(!snd.on){keeping++;kept.clear()}else keepLater()});Object.defineProperty(HD,'kept',{get:()=>[...kept.keys()]});
/* asks the folder, or without the tools for a sheet of covers. Without either it can't be known */
HD.driveGone=async()=>{if(snd.on)try{await snd.handle.getDirectoryHandle('_Player');return false}catch(e){return e.name==='NotFoundError'}const a=every.find(a=>a.v);if(!a)return false;
  return new Promise(done=>{const g=new Image(),t=setTimeout(()=>done(true),8000);g.onload=()=>{clearTimeout(t);done(false)};g.onerror=()=>{clearTimeout(t);done(true)};g.src='_Player/covers/'+Math.floor((a.v-1)/64)+'.webp?'+Date.now()})};
/* a line above the player bar that stays until it is answered */
HD.notice=(id,text,...acts)=>{$(id)?.remove();if(!text)return;const d=el('div',null,null,'notice');d.id=id;d.setAttribute('role','status');el('span',text,d);for(const[t,f]of acts)el('button',t,d,'btn').onclick=()=>{d.remove();f?.()};$('bar').before(d);return d};
let rescued=null;
/* the song that plays broke off. Gives true when it goes on from memory */
const rescue=t=>{const b=kept.get(cur.i);if(!b||rescued===cur)return false;rescued=cur;const a=attach(A[live],url(cur),cur,t);a.song=cur;volume();if(want)start(a);return true};
const waitForDrive=t=>{const s=cur;stopWaiting();away={s,t};A[live].pause();HD.notice('away','The drive is gone. Oli goes on at '+fmt(Math.floor(t))+' of “'+s.t+'” when it is back.',['Stop waiting',()=>{stopWaiting();want=false;paintState()}]);paintState();
  const look=async()=>{const mine=away;if(!mine)return;const gone=await HD.driveGone();if(away!==mine)return;if(gone){mine.timer=setTimeout(look,HD.lookEvery);return}load(pos,true,t);HD.say('The drive is back.')};away.timer=setTimeout(look,HD.lookEvery)};
HD.lookEvery=2500;function stopWaiting(){if(!away)return;clearTimeout(away.timer);away=null;$('away')?.remove()}
