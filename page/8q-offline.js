/* ---- offline downloads ---- caches chosen albums or playlists in IndexedDB so the PWA plays completely offline on mobile or desktop */
const OFFLINE_DB='hdoffline',OFFLINE_VER=1;
const offDb=(stores,mode,work)=>new Promise((done,no)=>{const q=indexedDB.open(OFFLINE_DB,OFFLINE_VER);
  q.onupgradeneeded=()=>{const db=q.result;for(const n of['songs','covers','meta'])if(!db.objectStoreNames.contains(n))db.createObjectStore(n)};
  q.onerror=()=>no(q.error);
  q.onsuccess=()=>{const t=q.result.transaction(stores,mode);let r;t.oncomplete=()=>{done(r?.result);q.result.close()};t.onabort=t.onerror=()=>{no(t.error);q.result.close()};try{r=work(t)}catch(e){no(e);q.result.close()}}});

const offIndex=new Map(); // songId -> {bytes, fmt, at, auto}. auto: it came with a playlist that is kept here, see 8qa-keeping.js
let dlJob=null;

const fmtBytes=n=>{if(!n)return'0 MB';if(n<1024*1024)return Math.max(1,Math.round(n/1024))+' KB';if(n<1024**3)return(n/1024**2).toFixed(1)+' MB';return(n/1024**3).toFixed(2)+' GB'};

const offline=HD.offline={
  ready:false,kept:[],
  has:id=>offIndex.has(id),
  ids:()=>[...offIndex.keys()],
  count:()=>offIndex.size,
  /* without a secure address Oli itself can't open away from its server, and then nobody gets to the songs */
  can:()=>!IS_FILE&&!PLAIN_HTTP&&HD.source.kind!=='offline',
  totalBytes:()=>{let n=0;for(const v of offIndex.values())n+=v.bytes||0;return n},
  async init(){
    try{const idx=await offDb('meta','readonly',t=>t.objectStore('meta').get('index'));
      if(idx&&typeof idx==='object')for(const[k,v]of Object.entries(idx))offIndex.set(k,v);
      /* songs that are there but not in the index: it was once written only at the end of a download, and two tabs can each write their own */
      const lost=(await offDb('songs','readonly',t=>t.objectStore('songs').getAllKeys())).filter(id=>!offIndex.has(id));
      for(const id of lost){const rec=await offDb('songs','readonly',t=>t.objectStore('songs').get(id));if(rec?.blob)offIndex.set(id,{bytes:rec.blob.size,fmt:rec.fmt,at:rec.at})}
      if(lost.length)await this._saveIndex();
      const kept=await offDb('meta','readonly',t=>t.objectStore('meta').get('kept'));if(Array.isArray(kept))this.kept=kept}catch(e){}
    this.ready=true;this.paint?.()},
  async _saveIndex(){await offDb('meta','readwrite',t=>t.objectStore('meta').put(Object.fromEntries(offIndex),'index')).catch(()=>{})},
  /* the words of these songs, once the lyrics are read */
  async _saveLyrics(ids){if(!window.LYRICS)await new Promise(r=>withLyrics(r));const sub={};for(const id of ids)if(window.LYRICS[id])sub[id]=window.LYRICS[id];
    await offDb('meta','readwrite',t=>t.objectStore('meta').put(sub,'lyrics')).catch(()=>{})},
  async saveSnapshot(library,infoObj){if(IS_FILE||!library)return;
    const slim={v:library.v,built:library.built,albums:library.albums.map(a=>({p:a.p,t:a.t,y:a.y,o:a.o,by:a.by,c:a.c,v:a.v,h:a.h,q:a.q,m:a.m,s:a.s.map(s=>({i:s.i,f:s.f,t:s.t,a:s.a,c:s.c,l:s.l,g:s.g,n:s.n,k:s.k,d:s.d,rt:s.rt,ra:s.ra,b:s.b,m:s.m,ly:s.ly,x:s.x}))}))};
    await offDb('meta','readwrite',t=>t.objectStore('meta').put({library:slim,info:{...infoObj,heard:undefined,lost:undefined}},'snapshot')).catch(()=>{})},
  async loadSnapshot(){try{const snap=await offDb('meta','readonly',t=>t.objectStore('meta').get('snapshot'));
    const lyr=await offDb('meta','readonly',t=>t.objectStore('meta').get('lyrics')).catch(()=>null);
    return snap?{...snap,lyrics:lyr||{}}:null}catch(e){return null}},
  async getBlob(id){try{const rec=await offDb('songs','readonly',t=>t.objectStore('songs').get(id));return rec?.blob||null}catch(e){return null}},
  async sheetUrl(n){try{const b=await offDb('covers','readonly',t=>t.objectStore('covers').get('sh:'+n));return b?URL.createObjectURL(b):''}catch(e){return''}},
  async getCoverBlob(al){if(!al)return null;try{return await offDb('covers','readonly',t=>t.objectStore('covers').get('cv:'+al.p))||null}catch(e){return null}},
  async coverUrl(al){const b=await this.getCoverBlob(al);return b?URL.createObjectURL(b):''},
  async _cacheCover(al){if(!al)return;
    try{if(al.v){const sh=Math.floor((al.v-1)/64),has=await offDb('covers','readonly',t=>t.objectStore('covers').get('sh:'+sh));
        if(!has){const u=await HD.source.sheetUrl(sh,LIB?.built);if(u){const r=await fetch(u);if(r.ok){const b=await r.blob();await offDb('covers','readwrite',t=>t.objectStore('covers').put(b,'sh:'+sh))}}}}
      if(al.c){const has=await offDb('covers','readonly',t=>t.objectStore('covers').get('cv:'+al.p));
        if(!has){const b=await HD.source.openCover(al);if(b)await offDb('covers','readwrite',t=>t.objectStore('covers').put(b,'cv:'+al.p))}}}catch(e){}},
  async download(songs,label){
    /* what is asked for by hand stays, also if it leaves a playlist that is kept */
    const ids=new Set(songs.map(s=>s?.i));let mine=false;for(const e of this.kept)e.skip=e.skip.filter(i=>!ids.has(i)||(mine=true,false));if(mine)await this._saveKept();
    mine=false;for(const i of ids)if(offIndex.get(i)?.auto){delete offIndex.get(i).auto;mine=true}if(mine)await this._saveIndex();
    const todo=songs.filter(s=>s&&!s.gone&&!offIndex.has(s.i));
    if(!todo.length)return HD.say('Already downloaded for offline playback.');
    if(PLAIN_HTTP)return HD.say('Downloads need a secure address (https). From this one, Oli can’t open without its server.');
    if(dlJob)return HD.say('A download is already running.');
    const{saved,failed,cancel}=await this._fetch(todo,label);
    HD.say(cancel?'Download cancelled. Kept '+many(saved,'song')+'.':'Downloaded '+many(saved,'song')+' for offline playback'+(failed?' ('+failed+' failed)':'')+'.')},
  /* gets these songs one after another. With auto, no more than there is room for */
  async _fetch(todo,label,auto=false){
    const fmt=setting('offlineFmt','opus-160');
    const job=dlJob={cancel:false,done:0,total:todo.length,ids:new Set(todo.map(s=>s.i))};
    const update=()=>{HD.notice('dl','Downloading '+(label||many(job.total,'song'))+': '+job.done+' of '+job.total+'…',['Cancel',()=>{job.cancel=true;paintMdown()}]);paintMdown()};
    update();
    if(LIB)await this.saveSnapshot(LIB,window.INFO||{});
    /* the words come first and each song is noted with its file, so that a page that closes halfway keeps what it has */
    const words=todo.some(s=>s.ly)?this._saveLyrics([...offIndex.keys(),...job.ids]):null;
    let saved=0,failed=0,full=false,inRow=0;const max=auto?this.max():1/0,albumsDone=new Set();
    for(const s of todo){
      if(job.cancel)break;
      try{
        let blob;
        if(HD.source.kind==='http'){
          const r=await fetch(HD.source.streamUrl(s,fmt),{headers:fetchHeaders(HD.source.token)});if(!r.ok)throw Error('HTTP '+r.status);
          if(this.totalBytes()+(+r.headers.get('content-length')||0)>max){r.body?.cancel();full=true;break}
          blob=await r.blob()}
        else{const f=await HD.source.openBytes(s);blob=new Blob([await f.arrayBuffer()],{type:f.type||mimeOf(s)})}
        if(this.totalBytes()+blob.size>max){full=true;break}
        const at=Date.now(),note={bytes:blob.size,fmt,at,...auto?{auto:1}:{}};
        await offDb(['songs','meta'],'readwrite',t=>{t.objectStore('songs').put({blob,fmt,at},s.i);t.objectStore('meta').put({...Object.fromEntries(offIndex),[s.i]:note},'index')});
        offIndex.set(s.i,note);saved++;inRow=0;
        if(s.al&&!albumsDone.has(s.al.p)){albumsDone.add(s.al.p);await this._cacheCover(s.al)}
      }catch(e){failed++;if(auto){if(e?.name==='QuotaExceededError'){full=true;break}if(++inRow>2)break}}
      job.done++;update()}
    await words;if(window.LYRICS)await this._saveLyrics(offIndex.keys());
    await this._saveIndex();
    dlJob=null;HD.notice('dl','');paintMdown();
    this.paint?.();HD.refresh('lists','songs','albums','details');
    return{saved,failed,full,cancel:job.cancel}},
  async remove(songs){
    const ids=songs.map(s=>s.i).filter(id=>offIndex.has(id));if(!ids.length)return;
    const set=new Set(ids);for(const e of this.kept)e.skip=[...new Set([...e.skip,...e.ids.filter(i=>set.has(i))])];if(this.kept.length)await this._saveKept();
    await this._drop(ids);
    HD.say('Removed '+many(ids.length,'song')+' from offline storage.')},
  async _drop(ids){
    await offDb('songs','readwrite',t=>{const o=t.objectStore('songs');for(const id of ids)o.delete(id)}).catch(()=>{});
    for(const id of ids)offIndex.delete(id);
    await this._saveIndex();this.paint?.();HD.refresh('lists','songs','albums','details')},
  async clearAll(){
    await offDb(['songs','covers','meta'],'readwrite',t=>{t.objectStore('songs').clear();t.objectStore('covers').clear();t.objectStore('meta').clear()}).catch(()=>{});
    offIndex.clear();this.kept=[];this.paint?.();HD.refresh('lists','songs','albums','details');
    HD.say('Cleared all offline downloads.')},
  paint(){const box=$('offbox');if(!box)return;box.replaceChildren();
    const n=offIndex.size,b=this.totalBytes();
    el('p',n?many(n,'song')+' saved offline ('+fmtBytes(b)+').':PLAIN_HTTP?'Downloads need a secure address (https). From this one, Oli can’t open without its server.':'No songs downloaded yet. Open any album or playlist menu to download it for offline playback.',box);
    this.paintKept(box);const row=el('div',null,box,'row');
    if(n)el('button','Clear downloads',row,'btn').onclick=async()=>{if(await dialog('Remove all '+many(n,'downloaded song')+'?'+(this.kept.length?' Oli then keeps no playlist or album on this device.':''),null,['Remove']))this.clearAll()};
    if(navigator.storage?.estimate)navigator.storage.estimate().then(({usage,quota})=>{if(usage!=null&&quota&&row.isConnected)el('span','Browser storage: '+fmtBytes(usage)+' of '+fmtBytes(quota),box,'m s')}).catch(()=>{})}};

offline.readyPromise=offline.init();
