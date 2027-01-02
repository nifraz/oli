/* ---- media sources ---- decouples Oli from file:// so the same app runs offline from disk,
   from a user-picked local folder in a hosted static web app, from a minimal HTTP/transcoding server, or from offline cache */
const IS_FILE=location.protocol==='file:';
const parseAssign=t=>{t=(t||'').trim();if(!t)return null;let s=t[0]==='{'||t[0]==='['?t:t.slice(t.indexOf('=')+1).replace(/;\s*$/,'').trim();
  if(s.startsWith("JSON.parse('")&&s.endsWith("')"))s=s.slice(12,-2).replace(/\\(.)/g,'$1');
  else if(s.startsWith('JSON.parse("')&&s.endsWith('")'))s=JSON.parse(s.slice(11,-1));
  return JSON.parse(s)};
/* an ordinary http address, but for this computer's own, gets no AudioWorklet and no service worker from the browser */
const PLAIN_HTTP=!IS_FILE&&!window.isSecureContext;
const cleanBase=u=>String(u||'').trim().replace(/\/+$/,'');
const withToken=(u,tok)=>!tok?u:u+(u.includes('?')?'&':'?')+'token='+encodeURIComponent(tok);
/* key: of this device, for a profile or for the owner of the server. It goes only in a header, never in an address, where others could read it */
const fetchHeaders=(tok,key)=>({...tok?{Authorization:'Bearer '+tok}:{},...key?{'X-Oli-Key':key}:{}}),keyAt=base=>whos()[base||'']?.key||'';
const canPlay=(()=>{const known={};return kind=>known[kind]??=(()=>{try{return!!document.createElement('audio').canPlayType(kind)}catch(e){return false}})()})();
const OPUS='audio/ogg; codecs="opus"',PLAYED_AS={mp3:'audio/mpeg',aac:'audio/aac',wav:'audio/wav',ogg:'audio/ogg; codecs="vorbis"',oga:'audio/ogg; codecs="vorbis"',opus:OPUS};
const endOf=s=>/\.(\w+)$/.exec(s?.f||'')?.[1].toLowerCase()||'',mimeOf=s=>({flac:'audio/flac',m4a:'audio/mp4'})[endOf(s)]||PLAYED_AS[endOf(s)]?.split(';')[0]||'audio/flac';
/* lossy songs have no bits in their quality */
const lossy=s=>/^[\d.]+$/.test(s?.q||s?.al?.q||'');
/* what this browser doesn't play, such as ALAC in Chrome and Edge. An .m4a song without bits is AAC, which every browser plays */
const strange=s=>{const end=endOf(s);return end==='m4a'?!lossy(s)&&!canPlay('audio/mp4; codecs="alac"'):!!PLAYED_AS[end]&&!canPlay(PLAYED_AS[end])};

/* sliceable HTTP reader matching File's slice(a,b).arrayBuffer() and arrayBuffer() for FLAC gapless, silence, mood and waveform */
/* not through the browser's own store: it would go on loading what nobody wants any more, and one who reads the same song meanwhile would have to begin again */
class HttpSliceReader{
  constructor(url,size,type,tok,signal){this.url=url;this.size=size||0;this.type=type||'audio/flac';this.tok=tok||'';this.signal=signal}
  async ensureSize(){if(this.size>0)return this.size;const r=await fetch(this.url,{method:'HEAD',headers:fetchHeaders(this.tok),signal:this.signal});if(!r.ok)throw Error('HTTP '+r.status);this.size=+(r.headers.get('content-length')||0);return this.size}
  slice(from=0,to){const self=this;return{async arrayBuffer(){const f=Math.max(0,Math.floor(from));let range='bytes='+f+'-';if(to!=null&&Number.isFinite(to)){const end=Math.max(f,Math.floor(to)-1);range='bytes='+f+'-'+end}
    const r=await fetch(self.url,{headers:{...fetchHeaders(self.tok),Range:range},signal:self.signal,cache:'no-store'});if(!r.ok&&r.status!==206)throw Error('HTTP '+r.status);
    const cr=r.headers.get('content-range');if(cr&&!self.size){const m=/\/(\d+)$/.exec(cr);if(m)self.size=+m[1]}
    const buf=await r.arrayBuffer();if(r.status===200&&to!=null)return buf.slice(f,Math.floor(to));return buf}}}
  async arrayBuffer(){const r=await fetch(this.url,{headers:fetchHeaders(this.tok),signal:this.signal,cache:'no-store'});if(!r.ok)throw Error('HTTP '+r.status);const buf=await r.arrayBuffer();if(!this.size)this.size=buf.byteLength;return buf}}

function fileSource(){
  const rel=s=>within(s.al,s.f);
  return{kind:'file',label:'Local disk',usesCors:false,directStream:false,supportsDirectAudio:false,hasPlayerDir:true,transcodes:false,
    audioUrl:s=>s.al&&!s.gone?enc(rel(s)):'',
    sheetUrl:(n,built)=>'_Player/covers/'+n+'.webp?'+encodeURIComponent(built||''),
    coverUrl:a=>a?.c&&!a.noCover?enc(within(a,a.c)):'',
    async openBytes(s){let d=snd.handle;if(!d)throw Object.assign(Error('No folder'),{name:'NotAllowedError'});const parts=rel(s).split('/'),file=parts.pop();for(const p of parts)d=await d.getDirectoryHandle(p);return(await d.getFileHandle(file)).getFile()},
    async openCover(al){return this.openBytes({al,f:al.c})},
    async loadLyrics(){return new Promise(done=>{const s=el('script');s.src='_Player/lyrics.js';s.onload=s.onerror=()=>done(window.LYRICS||{});document.head.append(s)})},
    async loadStory(){return new Promise(done=>{const s=el('script');s.src='_Player/story.js';s.onload=s.onerror=()=>done(window.STORY||{});document.head.append(s)})},
    async checkAvailable(){if(snd.on&&snd.handle)try{await snd.handle.getDirectoryHandle('_Player');return true}catch(e){return e.name!=='NotFoundError'}const a=every.find(a=>a.v);if(!a)return true;
      return new Promise(done=>{const g=new Image(),t=setTimeout(()=>done(false),8000);g.onload=()=>{clearTimeout(t);done(true)};g.onerror=()=>{clearTimeout(t);done(false)};g.src='_Player/covers/'+Math.floor((a.v-1)/64)+'.webp?'+Date.now()})},
    dispose(){}}}

function folderSource(handle,scanned){
  const blobs=new Map(),rel=s=>within(s.al,s.f);
  const track=u=>{blobs.set(u,u);return u},cached=(key,fn)=>{if(blobs.has(key))return blobs.get(key);const p=Promise.resolve().then(fn).then(u=>{blobs.set(key,u);return u},()=>{blobs.set(key,'');return''});blobs.set(key,p);return p};
  const fileAt=async path=>{let d=handle;const parts=path.split('/').filter(Boolean),file=parts.pop();for(const p of parts)d=await d.getDirectoryHandle(p);return(await d.getFileHandle(file)).getFile()};
  const readJson=async name=>{try{return parseAssign(await(await fileAt('_Player/'+name)).text())}catch(e){return null}};
  return{kind:'folder',label:handle.name||'Local folder',handle,usesCors:false,directStream:false,supportsDirectAudio:false,hasPlayerDir:!scanned,transcodes:false,
    audioUrl:s=>s.al&&!s.gone?'folder:'+rel(s):'',
    sheetUrl:n=>cached('sh:'+n,async()=>{if(scanned?.sheets?.has(n))return URL.createObjectURL(scanned.sheets.get(n));const f=await fileAt('_Player/covers/'+n+'.webp');return URL.createObjectURL(f)}),
    coverUrl:a=>!a?.c||a.noCover?'':cached('cv:'+within(a,a.c),async()=>{if(scanned?.covers?.has(a.p))return URL.createObjectURL(scanned.covers.get(a.p));const f=await fileAt(within(a,a.c));return URL.createObjectURL(f)}),
    async openBytes(s){return fileAt(rel(s))},
    async openCover(al){if(scanned?.covers?.has(al.p))return scanned.covers.get(al.p);return fileAt(within(al,al.c))},
    async loadLyrics(){return scanned?.lyrics||(await readJson('lyrics.js'))||{}},
    async loadStory(){return(await readJson('story.js'))||{}},
    async checkAvailable(){try{if(scanned){for await(const _ of handle.entries())return true;return true}await handle.getDirectoryHandle('_Player');return true}catch(e){return e.name!=='NotFoundError'}},
    dispose(){for(const v of blobs.values())if(typeof v==='string'&&v.startsWith('blob:'))URL.revokeObjectURL(v);blobs.clear()}}}

function filesSource(fileMap,label,scanned){
  const blobs=new Map(),rel=s=>within(s.al,s.f);
  const cached=(key,fn)=>{if(blobs.has(key))return blobs.get(key);const p=Promise.resolve().then(fn).then(u=>{blobs.set(key,u);return u},()=>{blobs.set(key,'');return''});blobs.set(key,p);return p};
  const readJson=async name=>{const f=fileMap.get('_Player/'+name);return f?parseAssign(await f.text()):null};
  return{kind:'files',label:label||'Selected folder',usesCors:false,directStream:false,supportsDirectAudio:true,hasPlayerDir:!scanned,transcodes:false,
    audioUrl:s=>s.al&&!s.gone?'files:'+rel(s):'',
    sheetUrl:n=>cached('sh:'+n,async()=>{if(scanned?.sheets?.has(n))return URL.createObjectURL(scanned.sheets.get(n));const f=fileMap.get('_Player/covers/'+n+'.webp');return f?URL.createObjectURL(f):''}),
    coverUrl:a=>!a?.c||a.noCover?'':cached('cv:'+within(a,a.c),async()=>{if(scanned?.covers?.has(a.p))return URL.createObjectURL(scanned.covers.get(a.p));const f=fileMap.get(within(a,a.c));return f?URL.createObjectURL(f):''}),
    async openBytes(s){const f=fileMap.get(rel(s));if(!f)throw Object.assign(Error('Missing file'),{name:'NotFoundError'});return f},
    async openCover(al){if(scanned?.covers?.has(al.p))return scanned.covers.get(al.p);return fileMap.get(within(al,al.c))},
    async loadLyrics(){return scanned?.lyrics||(await readJson('lyrics.js'))||{}},
    async loadStory(){return(await readJson('story.js'))||{}},
    async checkAvailable(){return true},
    dispose(){for(const v of blobs.values())if(typeof v==='string'&&v.startsWith('blob:'))URL.revokeObjectURL(v);blobs.clear()}}}

function httpSource(base,opts={}){
  const root=cleanBase(base),tok=opts.token||'',transcodes=!!opts.transcodes,canScan=!!opts.canScan;
  const rel=s=>within(s.al,s.f);
  const quality=()=>setting('quality','orig');
  const rawUrl=path=>withToken((root?root+'/':'')+enc(path),tok);
  /* a lossy song that is no bigger than what was asked for comes as it is: made again, it would only sound worse and start later */
  const changes=(s,q=quality())=>transcodes&&(strange(s)||q!=='orig'&&!(lossy(s)&&s.r&&s.r<=1.1*q.split('-')[1]));
  const streamUrl=(s,q=quality())=>{if(!changes(s,q))return rawUrl(rel(s));
    let[fmt,br]=q!=='orig'?q.split('-'):lossy(s)?['aac','320']:['flac',''];if(fmt==='opus'&&!canPlay(OPUS))fmt='aac';
    const u=(root?root:'')+'/stream/'+enc(rel(s))+'?format='+encodeURIComponent(fmt)+(br?'&bitrate='+encodeURIComponent(br):'')+'&id='+encodeURIComponent(s.i);
    return withToken(u,tok)};
  /* with the time of the build the browser may keep it, and doesn't ask for each place that shows it */
  const coverAt=a=>{const u=rawUrl(within(a,a.c));return LIB?.built?u+(u.includes('?')?'&':'?')+'v='+encodeURIComponent(LIB.built):u};
  const fetchText=async path=>{const r=await fetch(withToken((root?root+'/':'')+path,tok),{headers:fetchHeaders(tok)});if(!r.ok)throw Error('HTTP '+r.status);return r.text()};
  return{kind:'http',label:root||'This server',base:root,token:tok,profiles:!!opts.profiles,owner:!!opts.owner,agents:!!opts.agents,me:opts.me||null,libraryId:opts.libraryId||'',kinds:Array.isArray(opts.kinds)?opts.kinds:null,usesCors:true,directStream:true,supportsDirectAudio:true,hasPlayerDir:true,transcodes,canScan,
    isCompact:()=>transcodes&&quality()!=='orig',
    rawUrl,streamUrl,
    /* a song that the server is still making has no length and can't be searched. This asks for it when it is ready */
    whole:u=>u.includes('/stream/')?u+'&whole=1':u,
    audioUrl:s=>s.al&&!s.gone?streamUrl(s):'',
    sheetUrl:(n,built)=>withToken((root?root+'/':'')+'_Player/covers/'+n+'.webp'+(built?'?v='+encodeURIComponent(built):''),tok),
    coverUrl:a=>a?.c&&!a.noCover?coverAt(a):'',
    /* the server makes a changed song while it sends it, so that one is taken whole. Of the others only the parts that are needed */
    async openBytes(s,signal){const u=streamUrl(s);if(changes(s)){const r=await fetch(u,{headers:fetchHeaders(tok),signal});if(!r.ok)throw Error('HTTP '+r.status);return r.blob()}
      const r=new HttpSliceReader(u,0,mimeOf(s),tok,signal);await r.ensureSize();return r},
    async openCover(al){const r=await fetch(coverAt(al),{headers:fetchHeaders(tok)});if(!r.ok)throw Error('HTTP '+r.status);return r.blob()},
    async loadLyrics(){try{return parseAssign(await fetchText('_Player/lyrics.js'))||{}}catch(e){return{}}},
    /* songs by the words that are sung: [song, number of the line, the line, 0 or 1]. A server without this gives nothing, and the page reads the lyrics itself */
    sung:opts.sung?async text=>{const r=await fetch(withToken((root?root:'')+'/api/sung?q='+encodeURIComponent(text),tok),{headers:fetchHeaders(tok),signal:AbortSignal.timeout(20e3)});if(!r.ok)throw Error('HTTP '+r.status);return(await r.json()).songs}:null,
    async loadStory(){try{return parseAssign(await fetchText('_Player/story.js'))||{}}catch(e){return{}}},
    async checkAvailable(){try{const r=await fetch(withToken((root?root+'/':'')+'_Player/library.js',tok),{method:'HEAD',headers:fetchHeaders(tok)});return r.ok}catch(e){return false}},
    async rescan(){const r=await fetch(withToken((root?root:'')+'/api/scan',tok),{method:'POST',headers:fetchHeaders(tok,keyAt(root))});if(!r.ok)throw Object.assign(Error('HTTP '+r.status),{status:r.status});return r.json()},
    async meta(){const r=await fetch(withToken((root?root:'')+'/api/meta',tok),{headers:fetchHeaders(tok,keyAt(root))});if(!r.ok)throw Error('HTTP '+r.status);return r.json()},
    /* how loud a song without ReplayGain tags is, measured by the server once for everybody. Without ffmpeg it can't */
    async loudness(s){if(!transcodes)return null;const r=await fetch(withToken((root?root:'')+'/api/loudness/'+enc(rel(s)),tok),{headers:fetchHeaders(tok)});return r.ok?(await r.json()).lufs??null:null},
    dispose(){}}}

function offlineSource(snap){
  const blobs=new Map();
  const cached=(key,fn)=>{if(blobs.has(key))return blobs.get(key);const p=Promise.resolve().then(fn).then(u=>{blobs.set(key,u);return u},()=>{blobs.set(key,'');return''});blobs.set(key,p);return p};
  return{kind:'offline',label:'Offline downloads',usesCors:false,directStream:false,supportsDirectAudio:true,hasPlayerDir:false,transcodes:false,
    audioUrl:s=>s.al&&!s.gone&&HD.offline?.has(s.i)?'offline:'+s.i:'',
    sheetUrl:n=>cached('sh:'+n,()=>HD.offline.sheetUrl(n)),
    coverUrl:a=>!a?.c?'':cached('cv:'+a.p,()=>HD.offline.coverUrl(a)),
    async openBytes(s){const b=await HD.offline.getBlob(s.i);if(!b)throw Object.assign(Error('Not downloaded'),{name:'NotFoundError'});return b},
    async openCover(al){return HD.offline.getCoverBlob(al)},
    async loadLyrics(){return snap.lyrics||{}},
    async loadStory(){return snap.story||{}},
    async checkAvailable(){return true},
    dispose(){for(const v of blobs.values())if(typeof v==='string'&&v.startsWith('blob:'))URL.revokeObjectURL(v);blobs.clear()}}}

HD.source=fileSource();
/* the library that opens now is the one that was asked for last, so no scan may come after it */
HD.setSourceBackend=next=>{HD.stopScan();stopCall();HD.source?.dispose?.();HD.source=next;HD.onSourceChange?.(next)};

/* ---- connecting to a library in online / static web mode ---- */
const sourceCfg=()=>HD.store.get('source',null),saveSourceCfg=c=>HD.store.put('source',c);

/* ---- the folders and servers that were opened ---- the last one first. The list is plain data, and the handle of a folder is saved once, beside it, as dir:<id>. The folder of last time is the one that lastdir names.
   Handles are read and written as little as can be: Chrome 159 for Linux ends, with all its windows, when a page closes while it is at that.
   Files from the file window can't be opened again, so they are not here */
const SOURCES=6,recentAll=()=>{const l=HD.store.get('sources',[]);return Array.isArray(l)?l:[]},sameSource=(a,b)=>a.kind===b.kind&&(a.kind==='http'?a.base===b.base:a.id===b.id);
const keepSources=all=>{const last=HD.store.get('lastdir',''),l=all.filter((r,i)=>i<SOURCES||r.id===last);for(const r of recentAll())if(r.id&&!l.some(k=>k.id===r.id))handleStore('dir:'+r.id,null).catch(()=>{});HD.store.put('sources',l)};
const forgetSource=one=>keepSources(recentAll().filter(r=>!sameSource(r,one)));
const rememberSource=one=>keepSources([{...one,at:Date.now()},...recentAll().filter(r=>!sameSource(r,one))]);
/* the ID of a folder that came from the list, or that is the one of last time. Another one is compared with those of the same name.
   One that has just opened may still be on its way into the browser's database, so lastFolder waits for it */
const dirIds=new WeakMap(),lastFolder=async()=>{await recentSaved;const id=HD.store.get('lastdir',''),h=id&&await handleStore('dir:'+id)||await folderStore();if(h)dirIds.set(h,id);return h};
/* a folder that only the sound tools read is not in the list */
const saveFolder=h=>{if(IS_FILE)return folderStore(h);if(h===recentFolder)return recentSaved;HD.store.put('lastdir','');return folderStore(h)};
let recentFolder=null,recentSaved=null;async function rememberFolder(h,songs){recentFolder=h;let id=dirIds.get(h);
  if(!recentAll().some(r=>r.id===id&&r.name===h.name)){id='';
    for(const r of recentAll())if(!id&&r.kind==='folder'&&r.name===h.name&&await handleStore('dir:'+r.id).then(k=>k?.isSameEntry(h)).catch(()=>false))id=r.id;
    if(!id){id=crypto.randomUUID();try{await handleStore('dir:'+id,h)}catch(e){return}}}
  dirIds.set(h,id);HD.store.put('lastdir',id);rememberSource({kind:'folder',id,name:h.name,songs})}

/* another person's data, because another library opens that has a profile of its own, or none. What plays now stops first, or it would be noted down for the wrong one */
async function switchTo(id){if(PROFILE===id)return;note();if(saveTimer)saveQueue();savePlace();for(const a of A)a.pause();cur=null;queue=[];base=[];pos=-1;want=false;flushUI();await logs.saved;PROFILE=id;HD.sync.ready=false;HD.relook();await logs.load();for(const k of KEEP)watchers.forEach(f=>f(k));HD.paintWho?.()}

/* A server in another network, such as the one at home while you are away, doesn't refuse: it says nothing, and the browser would wait for minutes. So its first answers may take HD.patience ms.
   Whatever is opened meanwhile was asked for later, so it ends the asking */
HD.patience=15e3;let calling=null;const stopCall=()=>{calling?.abort();calling=null};
async function probeServer(base,token,ctl){
  const root=cleanBase(base),{signal}=ctl;let meta={};
  const none=()=>Object.assign(Error('No answer from '+(root||'this server')+'. Is it on, and is this device in the same network?'),{away:true});
  const ask=async(u,headers)=>{const t=setTimeout(()=>ctl.abort(none()),HD.patience);try{return await fetch(u,{headers,signal})}catch(e){throw e instanceof TypeError?none():e}finally{clearTimeout(t)}};
  try{const r=await ask(withToken((root?root:'')+'/api/meta',token),fetchHeaders(token,keyAt(root)));if(r.ok)meta=await r.json()}catch(e){}
  const get=async p=>{const r=await ask(withToken((root?root+'/':'')+p,token),fetchHeaders(token));if(!r.ok)throw Error('Could not load '+p+' (HTTP '+r.status+')');return parseAssign(await r.text())};
  const library=await get('_Player/library.js');let infoObj={};
  try{infoObj=(await get('_Player/info.js'))||{}}catch(e){}
  /* the plays from before Oli are the owner's, and nobody else gets them */
  if(meta.owner)try{const r=await fetch(withToken((root?root:'')+'/api/heard',token),{headers:fetchHeaders(token,keyAt(root)),signal});if(r.ok)Object.assign(infoObj,await r.json())}catch(e){}
  signal.throwIfAborted();return{library,infoObj,meta}}

HD.connectServer=async(base,token='',quiet=false)=>{
  const root=cleanBase(base);
  stopCall();const{library,infoObj,meta}=await probeServer(root,token,calling=new AbortController());
  const src=httpSource(root,{token,transcodes:!!meta.transcode,canScan:!!meta.can_scan,profiles:meta.profiles,owner:meta.owner,agents:meta.agents===true,me:meta.me,libraryId:meta.library,sung:!!meta.sung,kinds:meta.kinds});
  HD.setSourceBackend(src);
  saveSourceCfg({kind:'http',base:root,token});await switchTo(whoAt(sourceCfg()));
  HD.mountLibrary(library,infoObj);HD.welcome();
  HD.offline?.saveSnapshot?.(library,infoObj);if(root)rememberSource({kind:'http',base:root,token,songs:HD.songs.length});
  if(!quiet)HD.say('Connected to '+(root||'this server')+(meta.transcode?' (transcoding ready)':'')+'.');
  return src};

const opened=(name,scanned)=>{const out=scanned?.others;return'Opened '+name+' ('+many(HD.songs.length,'song')+').'+(out?.size?' '+saidOthers(out)+(howMany(out)>1?' were':' was')+' left out: Oli plays '+PLAYS+'.':'')};
HD.connectFolder=async(handle,quiet)=>{
  if(!handle){if(!window.showDirectoryPicker)throw Error('Your browser does not support folder picking. Use a server instead.');
    handle=await showDirectoryPicker({id:'music',mode:'read'})}
  let library=null,infoObj={},scanned=null;
  try{const p=await handle.getDirectoryHandle('_Player');
    const lf=await(await p.getFileHandle('library.js')).getFile();library=parseAssign(await lf.text());
    try{const inf=await(await p.getFileHandle('info.js')).getFile();infoObj=parseAssign(await inf.text())||{}}catch(e){}}
  catch(e){scanned=await HD.scanFolder(handle);library=scanned.library;infoObj={}}
  const src=folderSource(handle,scanned);
  HD.setSourceBackend(src);
  saveSourceCfg({kind:'folder',name:handle.name});await switchTo('');
  HD.mountLibrary(library,infoObj);recentSaved=rememberFolder(handle,HD.songs.length);
  if(typeof snd!=='undefined')await snd.connect(handle,true);
  if(!quiet)HD.say(opened(handle.name,scanned));
  return src};

HD.connectFiles=async fileList=>{
  const files=[...fileList];if(!files.length)return;
  const first=files[0].webkitRelativePath||files[0].name,top=first.includes('/')?first.split('/')[0]:'';
  const map=new Map();for(const f of files){const p=(f.webkitRelativePath||f.name);const rel=top&&p.startsWith(top+'/')?p.slice(top.length+1):p;map.set(rel,f)}
  let library=null,infoObj={},scanned=null;
  const libFile=map.get('_Player/library.js');
  if(libFile){library=parseAssign(await libFile.text());const inf=map.get('_Player/info.js');if(inf)try{infoObj=parseAssign(await inf.text())||{}}catch(e){}}
  else{scanned=await HD.scanFileMap(map,top||'this folder');library=scanned.library;infoObj={}}
  const src=filesSource(map,top||'Selected folder',scanned);
  HD.setSourceBackend(src);await switchTo('');
  HD.mountLibrary(library,infoObj);
  HD.say(opened(top||'folder',scanned));
  return src};

/* quiet: a line on the page tells about it already */
HD.connectOffline=async quiet=>{
  const snap=await HD.offline?.loadSnapshot?.();
  if(!snap?.library)throw Error('No offline downloads saved in this browser.');
  const have=new Set(HD.offline.ids());
  const albums=snap.library.albums.map(a=>({...a,s:a.s.filter(s=>have.has(s.i))})).filter(a=>a.s.length);
  if(!albums.length)throw Error('No downloaded songs are available offline.');
  const src=offlineSource(snap);
  HD.setSourceBackend(src);
  HD.mountLibrary({...snap.library,albums},snap.info||{});
  if(!quiet)HD.say('Opened offline library ('+many(HD.songs.length,'song')+').');
  return src};
