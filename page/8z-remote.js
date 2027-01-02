/* ---- a remote for the other devices of a profile ---- a page that has played says to the server what plays, and waits there for something to do. Another page of the same profile can see it, control it, and take the queue over */
const remote={tab:Math.random().toString(36).slice(2),told:'',at:0,busy:false,played:false,there:[],known:null,done:[]};HD.remote=remote;
const mayLink=()=>!!HD.source?.profiles&&!!PROFILE&&!!meHere()?.key,hears=()=>mayLink()&&setting('remote',true)&&remote.played&&!!cur;
const pause_=ms=>new Promise(r=>setTimeout(r,ms));
/* up to 300 songs around the one that plays, which is enough to go on elsewhere */
const stateHere=()=>{const a=A[live],from=Math.max(0,pos-50),part=queue.slice(from,from+300);return{id:cur.i,t:cur.t,a:list(cur.a||[]),al:cur.al?.t||'',on:sounding(),runs:!a.opening&&!broken(a)&&a.readyState>2,at:Math.round(a.currentTime*10)/10,d:Math.round(a.duration||cur.d||0),v:+$('vol').value,ids:part.map(e=>e.s.i),n:pos-from,left:queue.length-pos-1,can:['resume','add','sync'],done:remote.done}};
/* it tells again when something is not as the others would work it out from what they know */
const tellState=async()=>{if(!hears())return;const s=stateHere(),key=JSON.stringify([s.id,s.on,s.runs,s.v,s.d,s.n,s.ids.length,s.ids[s.n+1]]),now=performance.now(),runs=remote.last?.on?remote.last.at+(now-remote.at)/1000:remote.last?.at;if(key===remote.told&&Math.abs(runs-s.at)<2)return;
  remote.told=key;remote.at=now;remote.last=s;try{await askServer('here',{tab:remote.tab,state:s,wait:0})}catch(e){remote.told=''}};
const OBEY={toggle:()=>HD.toggle(),pause:()=>{if(sounding())HD.toggle()},next:()=>HD.step(1),prev:()=>HD.step(-1),seek:({t})=>{if(Number.isFinite(t)&&cur)A[live].currentTime=Math.max(0,Math.min(A[live].duration||cur.d||0,t))},
  volume:({v})=>{if(!Number.isFinite(v))return;const e=$('vol');e.value=Math.max(0,Math.min(100,v));e.oninput?.();e.onchange?.()},play:x=>{if(playFrom(x)&&x.by)HD.say(x.by+' plays '+cur.t)},
  /* only agents ask for these (agent_tools.py). An older page doesn't know them, so it says what it can */
  resume:()=>{if(!sounding())HD.toggle()},sync:()=>{HD.sync.now()},
  add:({ids,next,by})=>{if(!Array.isArray(ids))return;const ss=ids.map(i=>HD.byId.get(i)).filter(Boolean);if(!ss.length)return;(next?HD.playNext:HD.addToQueue)(ss);HD.say(by+': '+what(ss)+(next?ss.length>1?' play next':' plays next':' added to the queue'))}};
/* goes on with a queue of another device, at the same song and second */
function playFrom({ids,n,t,on}){if(!Array.isArray(ids))return false;const at=HD.byId.get(ids[n]);if(!at)return false;const ss=ids.map(i=>HD.byId.get(i)).filter(Boolean),i=ids.slice(0,n).filter(i=>HD.byId.has(i)).length;HD.play(ss,i);const a=A[live],go=()=>{if(cur===at&&t>1)A[live].currentTime=t};a.readyState?go():a.addEventListener('loadedmetadata',go,{once:true});if(on===false)HD.toggle();return true}
const listenIn=async()=>{if(remote.busy)return;remote.busy=true;let wrong=0;while(hears()){try{await tellState();const r=await askServer('here',{tab:remote.tab,wait:25});wrong=0;for(const x of r.do||[])if(Object.hasOwn(OBEY,x?.do))try{OBEY[x.do](x);if(x.no)remote.done=[...remote.done,[x.no,Array.isArray(x.ids)?x.ids.filter(i=>!HD.byId.has(i)).length:0]].slice(-10)}catch(e){console.error(e)}if(r.do?.length){await pause_(60);remote.told='';tellState()}}
    catch(e){if([400,403,404].includes(e.status))break;remote.told='';await pause_(Math.min(60000,2000*2**wrong++))}}remote.busy=false};
HD.on('state',()=>{if(sounding())remote.played=true;if(!hears())return;tellState();listenIn()});HD.on('song',()=>tellState());setInterval(()=>{if(hears()&&remote.busy)tellState()},1000);

/* ---- the remote itself ---- */
const REMOTE=$('remote'),remoteBox=REMOTE.querySelector('.there');
const order=(x,what)=>askServer('tell',{to:x.tab,what}).catch(e=>HD.say(said_(e)));
function remoteRow(x){const box=el('section',null,remoteBox,'far');box.cover=el('div',null,box,'pic');const t=el('div',null,box,'t');box.label=el('span','',t,'m s cut');box.song=el('b','',t,'cut');box.by=el('span','',t,'m cut');
  const bar=el('div',null,box,'seek_');box.time=el('span','',bar,'m s num');box.seek=el('input',null,bar);box.seek.type='range';box.seek.min=0;box.seek.setAttribute('aria-label','Position');box.end=el('span','',bar,'m s num');
  const row=el('div',null,box,'row'),b=(n,label,f)=>{const e=put(el('button',null,row,'ic'),n,label);e.onclick=f;return e};b('prev','Previous',()=>order(box.x,{do:'prev'}));box.pp=b('play','Play',()=>order(box.x,{do:'toggle'}));b('next','Next',()=>order(box.x,{do:'next'}));
  const v=el('label',null,row,'vol_');v.append(ic('vol'));box.vol=el('input',null,v);box.vol.type='range';box.vol.min=0;box.vol.max=100;box.vol.setAttribute('aria-label','Volume there');
  for(const[e,f]of[[box.seek,v=>({do:'seek',t:v})],[box.vol,v=>({do:'volume',v})]]){let soon=0;e.oninput=()=>{e.held=performance.now();fill?.(e)};e.onchange=()=>{e.held=performance.now();clearTimeout(soon);soon=setTimeout(()=>order(box.x,f(+e.value)),60)}}
  const foot=el('div',null,box,'row foot_');box.take=el('button','Go on here',foot,'btn');box.take.hint='The queue comes to this device, and the other one stops';box.take.onclick=()=>{const s=box.x.state,on=s.on;if(!playFrom({ids:s.ids,n:s.n,t:nowThere(box.x),on}))return HD.say('This library does not have that song.');if(on)order(box.x,{do:'pause'});REMOTE.close()};
  box.give=el('button','Play there what plays here',foot,'btn');box.give.onclick=()=>{const s=stateHere(),on=s.on;order(box.x,{do:'play',ids:s.ids,n:s.n,t:s.at,on:true});if(on)HD.toggle()};return box}
const nowThere=x=>Math.min(x.state.d||1/0,(+x.state.at||0)+(x.state.on?x.age+(performance.now()-x.got)/1000:0));
const paintFar=()=>{const rows_=new Map([...remoteBox.querySelectorAll('.far')].map(b=>[b.x.tab,b]));remoteBox.querySelector('.none')?.remove();
  for(const x of remote.there){const b=rows_.get(x.tab)||remoteRow(x),s=x.state;rows_.delete(x.tab);b.x=x;b.label.textContent=(x.label||'A device')+(s.on?', playing':', paused');b.song.textContent=s.t||'';b.by.textContent=[s.a,s.al].filter(Boolean).join(', ');const song=HD.byId.get(s.id);if(b.shown!==s.id){b.shown=s.id;b.cover.replaceChildren();if(song)HD.cover(song.al,56,b.cover)}
    put(b.pp,s.on?'pause':'play',s.on?'Pause':'Play');b.take.disabled=!song;b.give.hidden=!cur||cur.gone;const free_=e=>performance.now()-(e.held||-1e9)>2500;if(free_(b.vol)){b.vol.value=s.v;fill?.(b.vol)}}
  for(const b of rows_.values())b.remove();if(!remote.there.length)el('p','Nothing plays on your other devices. Start a song there, with the same profile, and it is shown here.',remoteBox,'none m');farTimes()};
const farTimes=()=>{for(const b of remoteBox.querySelectorAll('.far')){const t=nowThere(b.x),d=b.x.state.d||0;b.time.textContent=fmt(Math.floor(t));b.end.textContent=d?fmt(d):'';b.seek.max=d||1;if(performance.now()-(b.seek.held||-1e9)>2500){b.seek.value=t;fill?.(b.seek)}}};
HD.openRemote=async()=>{if(!mayLink())return HD.say('This needs a profile on a server of Oli.');for(const d of document.querySelectorAll('dialog[open]'))d.close();remoteBox.replaceChildren();const wait=linesSoon(remoteBox,'Asking the server…');REMOTE.showModal();const mine=remote.turn=(remote.turn||0)+1,clock=setInterval(()=>{if(!REMOTE.open||mine!==remote.turn)return clearInterval(clock);farTimes()},500);remote.known=null;
  while(REMOTE.open&&mine===remote.turn){try{const r=await askServer('others',{tab:remote.tab,known:remote.known,wait:20});if(mine!==remote.turn)return;wait.remove();remote.known=r.version;const got=performance.now();remote.there=r.there.filter(x=>x.state&&typeof x.state==='object').map(x=>({...x,got}));paintFar()}
    catch(e){if(mine!==remote.turn||!REMOTE.open)return;wait.remove();remoteBox.replaceChildren();el('p',said_(e),remoteBox,'none m');if([403,404].includes(e.status))return;await pause_(3000)}}};
$('remotex').onclick=()=>REMOTE.close();$('remoteon').onchange=()=>{setSetting('remote',$('remoteon').checked);if(!$('remoteon').checked)remote.told='';else listenIn()};
HD.onLibrary(()=>{$('remoteln').hidden=!mayLink();$('remoteon').checked=setting('remote',true)});
