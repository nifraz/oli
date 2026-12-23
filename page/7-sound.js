/* ---- sound tools ----
   A page opened from disk gets only silence when it processes a song from a link. A song read through a folder the user has
   given the page is fine, so the tools need that folder. The page only asks to read. The browser forgets the permission when
   it restarts, unless the user allows it on every visit, so it is asked for again at the first press of play. */
const snd=HD.sound={on:false,handle:null,context:null,pre:null,analyser:null,master:null};
const folderStore=v=>new Promise((done,no)=>{const q=indexedDB.open('hdplayer',1);q.onupgradeneeded=()=>q.result.createObjectStore('k');q.onerror=()=>no(q.error);
  q.onsuccess=()=>{const o=q.result.transaction('k',v?'readwrite':'readonly').objectStore('k'),r=v?o.put(v,'folder'):o.get('folder');r.onsuccess=()=>{done(r.result);q.result.close()};r.onerror=()=>no(r.error)}});
async function openSong(s){let d=snd.handle;const parts=within(s.al,s.f).split('/'),file=parts.pop();for(const p of parts)d=await d.getDirectoryHandle(p);return(await d.getFileHandle(file)).getFile()}
snd.connect=async h=>{try{await h.getDirectoryHandle('_Player')}catch(e){HD.say(/NotFound|TypeMismatch/.test(e.name)?'That is not the music folder. Choose the one that holds Player.html.':'The browser could not read that folder. '+e.message);return false}
  snd.handle=h;snd.saved=folderStore(h).catch(()=>{});if(snd.on)return true;
  const c=snd.context=new AudioContext({latencyHint:'playback'});snd.pre=c.createGain();snd.analyser=c.createAnalyser();snd.analyser.fftSize=8192;snd.analyser.smoothingTimeConstant=.5;snd.master=c.createGain();snd.master.gain.value=muted?0:(volume_/100)**2;
  snd.pre.connect(snd.analyser).connect(snd.master).connect(c.destination);snd.on=true;
  rewire(()=>{const a=new Audio();c.createMediaElementSource(a).connect(snd.pre);return a});tell('tools');return true};
let refused=false,asking=false;
snd.wake=async()=>{if(snd.on||!snd.handle||refused||asking||!navigator.userActivation?.isActive)return snd.on;asking=true;
  try{if(await snd.handle.requestPermission({mode:'read'})==='granted')return await snd.connect(snd.handle);refused=true;HD.say('Playing without the sound tools, because the browser may not read the folder.')}catch(e){refused=true}finally{asking=false}return false};
/* a button, where the user can also choose another folder */
snd.ask=async()=>{try{if(snd.handle&&await snd.handle.requestPermission({mode:'read'})==='granted')return await snd.connect(snd.handle);
  if(!window.showDirectoryPicker){HD.say('The sound tools need Chrome or Edge.');return false}return await snd.connect(await showDirectoryPicker({id:'music',mode:'read'}))}
  catch(e){if(e.name!=='AbortError')HD.say('The browser could not read that folder. '+e.message);return false}};
addEventListener('dragover',e=>{if([...e.dataTransfer?.types||[]].includes('Files'))e.preventDefault()});
addEventListener('drop',async e=>{const i=[...e.dataTransfer?.items||[]].find(i=>i.kind==='file');if(!i)return;e.preventDefault();const h=await i.getAsFileSystemHandle?.();if(h?.kind==='directory')snd.connect(h)});
const toolsButton=()=>{$('tools').textContent=snd.on?'On':'Turn on';$('tools').disabled=snd.on};HD.on('tools',toolsButton);$('tools').onclick=snd.ask;toolsButton();
folderStore().then(async h=>{if(!h||snd.handle)return;snd.handle=h;if(await h.queryPermission({mode:'read'})==='granted')snd.connect(h)}).catch(()=>{});
