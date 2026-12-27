/* ---- in-browser music scanner ---- lets the hosted static app open any local music folder even if build_player.py was never run.
   Reads the tags of FLAC and MP4/M4A (ALAC/AAC) here, and of the other kinds in 1c-kinds.js, directly in the browser, with a pooled IndexedDB cache */
const SCAN_AUDIO=/\.(flac|m4a|mp3|aac|wav|ogg|oga|opus)$/i,PLAYS='FLAC, M4A, MP3, AAC, WAV, Ogg and Opus',SCAN_READER=3,SCAN_COVER=/^(cover|folder)\.(jpe?g|png|webp)$/i,SCAN_NUM=/^(?:\d+-)?\d{1,3}(?:\s*-\s+|\.\s+)(?=\S)/,SCAN_SKIP=new Set(['db','docs','scripts','tamildb','logs','_player']);
/* sound that Oli leaves out for now, so that it can say so */
const SCAN_OTHER=/\.(wma|aiff?|ape|wv|alac|dsf|dff)$/i,otherKind=(m,name)=>{const k=SCAN_OTHER.exec(name)?.[1].toUpperCase();if(k)m.set(k,(m.get(k)||0)+1)};
const howMany=m=>[...m.values()].reduce((x,y)=>x+y,0),saidOthers=m=>{const all=[...m].sort((p,q)=>q[1]-p[1]||compare(p[0],q[0])).map(([k,n])=>n.toLocaleString('en')+' '+k);return[all.slice(0,-1).join(', '),all.at(-1)].filter(Boolean).join(' and ')+(howMany(m)>1?' files':' file')};
/* a folder with nothing in it for Oli is not opened, and the reason is said */
const nothingIn=(name,others)=>Error(others.size?'Oli can’t play the songs in “'+name+'”. It plays '+PLAYS+', and this folder has '+saidOthers(others)+'.':'There are no songs in “'+name+'”. Choose the folder that has your music. Oli plays '+PLAYS+'.');
const SCAN_CONC=8,MP4_TAGS={'\xa9nam':'title','\xa9alb':'album','\xa9ART':'artist',aART:'albumartist','\xa9wrt':'composer','\xa9gen':'genre','\xa9day':'date','\xa9lyr':'lyrics','\xa9pub':'organization'},MP4_NUMBERS={trkn:['tracknumber',2],disk:['discnumber',2],tmpo:['bpm',0]};

const openScanDb=()=>new Promise((done,no)=>{const q=indexedDB.open('hdscan',1);q.onupgradeneeded=()=>q.result.createObjectStore('files');q.onerror=()=>no(q.error);q.onsuccess=()=>done(q.result)});
const scanBatch=(db,mode,work)=>new Promise((done,no)=>{const t=db.transaction('files',mode);t.oncomplete=()=>done();t.onabort=t.onerror=()=>no(t.error);try{work(t.objectStore('files'))}catch(e){no(e)}});

async function sha1Hex(parts){
  const total=parts.reduce((n,p)=>n+p.byteLength,0)+Math.max(0,parts.length-1),buf=new Uint8Array(total);let o=0;
  parts.forEach((p,i)=>{if(i)buf[o++]=0;buf.set(p,o);o+=p.byteLength});
  if(crypto?.subtle){const h=new Uint8Array(await crypto.subtle.digest('SHA-1',buf));return'f'+[...h].map(b=>b.toString(16).padStart(2,'0')).join('').slice(0,15)}
  let x=2166136261;for(const b of buf){x^=b;x=Math.imul(x,16777619)}return'f'+(x>>>0).toString(16).padStart(15,'0')}

function parseVorbis(u8){
  const dv=new DataView(u8.buffer,u8.byteOffset,u8.byteLength),dec=new TextDecoder('utf-8');let p=0;
  const u32=()=>{if(p+4>u8.length)throw Error('eof');const v=dv.getUint32(p,true);p+=4;return v};
  const vlen=u32();p+=vlen;const count=u32(),tags={};
  for(let i=0;i<count;i++){const len=u32();if(p+len>u8.length)throw Error('eof');const str=dec.decode(u8.subarray(p,p+len));p+=len;
    const eq=str.indexOf('=');if(eq>0)(tags[str.slice(0,eq).toLowerCase()]??=[]).push(str.slice(eq+1))}
  return tags}

function parseNames(vals){const seen=new Map();for(const raw of(vals||[]).join(';').split(';')){const t=raw.trim();if(t&&!seen.has(t.toLowerCase()))seen.set(t.toLowerCase(),t)}return[...seen.values()]}
const firstTag=(tags,k)=>(tags[k]||[]).map(v=>v.trim()).find(Boolean)||'';
const intTag=t=>{const m=/^\s*(\d+)/.exec(t||'');return m?+m[1]:0};
const gainTag=t=>{const m=/^\s*([-+]?\d+(?:\.\d+)?)/.exec(t||'');return m?+m[1]:0};
const bpmTag=vals=>{for(const v of vals||[]){const m=/^\s*(\d+(?:[.,]\d+)?)/.exec(v);if(m){const n=+m[1].replace(',','.');if(n>=20&&n<=400)return Math.round(n)}}return 0};
/* the boxes in a part of an MP4 file: [kind, start, end] */
const mp4Uint=(b,at,n)=>{let v=0;for(let i=at;i<at+n;i++)v=v*256+(b[i]||0);return v},boxName=(b,at)=>String.fromCharCode(...b.subarray(at,at+4));
function*mp4Boxes(b,at,end){while(at+8<=end){let n=mp4Uint(b,at,4),from=8;if(n===1){n=mp4Uint(b,at+8,8);from=16}n||=end-at;if(n<from||at+n>end)return;yield[boxName(b,at+4),at+from,at+n];at+=n}}
/* [start, end] of each box at the end of a path of names */
function*mp4Inside(b,[name,...more],from=0,to=b.length){for(const[k,x,y]of mp4Boxes(b,from,to))if(k===name)if(more.length)yield*mp4Inside(b,more,x,y);else yield[x,y]}

/* length, format and tags of an MP4 file, such as .m4a. The same as _mp4 in flactags.py. Lossy sound has no bits */
async function parseMp4(file){
  let moov=null,sound=0;
  for(let at=0;at+8<=file.size;){
    const h=new Uint8Array(await file.slice(at,at+16).arrayBuffer()),k=boxName(h,4);let n=mp4Uint(h,0,4),from=8;if(n===1){n=mp4Uint(h,8,8);from=16}n||=file.size-at;
    if(!at&&k!=='ftyp'||n<from)throw Error('not mp4');
    if(k==='moov')moov=new Uint8Array(await file.slice(at+from,at+n).arrayBuffer());else if(k==='mdat')sound+=Math.min(n,file.size-at)-from;
    at+=n}
  const track=moov&&[...mp4Inside(moov,['trak','mdia'])].find(([x,y])=>[...mp4Inside(moov,['hdlr'],x,y)].some(([h])=>boxName(moov,h+8)==='soun'));if(!track)throw Error('no sound');
  let rate=0,seconds=0,bits=0;
  for(const[x]of mp4Inside(moov,['mdhd'],...track)){const wide=moov[x]===1;rate=mp4Uint(moov,x+(wide?20:12),4);seconds=rate?mp4Uint(moov,x+(wide?24:16),wide?8:4)/rate:0}
  for(const[x,y]of mp4Inside(moov,['minf','stbl','stsd'],...track))for(const[c,d]of mp4Inside(moov,['alac'],x+8,y))for(const[e]of mp4Inside(moov,['alac'],c+28,d)){bits=moov[e+9]||0;rate=mp4Uint(moov,e+24,4)||rate}
  if(!rate)throw Error('no rate');
  const tags={},dec=new TextDecoder(),add=(k,vs)=>(tags[k]??=[]).push(...vs);
  for(const[u,v]of mp4Inside(moov,['udta','meta']))for(const[x,y]of mp4Inside(moov,['ilst'],u+4,v))for(const[k,c,d]of mp4Boxes(moov,x,y)){
    const values=[...mp4Inside(moov,['data'],c,d)].map(([p,q])=>moov.subarray(p+8,q));
    if(k==='----'){const[n]=mp4Inside(moov,['name'],c,d);add(n?dec.decode(moov.subarray(n[0]+4,n[1])).toLowerCase():'',values.map(v=>dec.decode(v)))} // any other name, such as LYRICIST
    else if(MP4_TAGS[k])add(MP4_TAGS[k],values.map(v=>dec.decode(v)));
    else if(MP4_NUMBERS[k]){const[name,at]=MP4_NUMBERS[k];add(name,values.map(v=>String(mp4Uint(v,at,2))))}}
  return{seconds:Math.round(seconds),rate,bits,sound,tags}}

async function readAudioTag(file,relPath){
  const stem=relPath.split('/').pop().replace(/\.[^.]+$/,'');
  const rec={path:relPath,t:stem.replace(SCAN_NUM,''),album:'',albumartist:[],artist:[],composer:[],lyricist:[],genre:[],year:'',label:'',track:0,disc:1,seconds:0,bits:0,rate:0,gain_track:0,gain_album:0,bpm:0,lyrics:'',id:'',size:file.size||0,sound:0,ok:false,added:Math.floor((file.lastModified||Date.now())/1000)};
  let tags=null,head;
  try{
    const headBuf=head=new Uint8Array(await file.slice(0,Math.min(file.size,262144)).arrayBuffer());
    const readAt=async(off,len)=>off+len<=headBuf.length?headBuf.subarray(off,off+len):new Uint8Array(await file.slice(off,off+len).arrayBuffer());
    let p=0;
    if(headBuf.length>=10&&headBuf[0]===73&&headBuf[1]===68&&headBuf[2]===51)p=10+((headBuf[6]&127)<<21|(headBuf[7]&127)<<14|(headBuf[8]&127)<<7|(headBuf[9]&127));
    const sig=await readAt(p,4);
    if(sig.length<4||sig[0]!==102||sig[1]!==76||sig[2]!==97||sig[3]!==67)throw Error('not flac');
    p+=4;let info=null;tags={};
    for(let last=0;!last;){
      if(p+4>file.size)break;
      const bh=await readAt(p,4);if(bh.length<4)break;
      const b0=bh[0],kind=b0&127,size=(bh[1]<<16)|(bh[2]<<8)|bh[3];last=b0&128;p+=4;
      if(kind===0||kind===4){const block=await readAt(p,size);if(kind===0&&block.length>=34)info=block;else if(kind===4&&block.length===size)tags=parseVorbis(block)}
      p+=size}
    if(!info)throw Error('no streaminfo');
    const dv=new DataView(info.buffer,info.byteOffset,info.byteLength);
    const x=dv.getUint32(10),rate=x>>>12,bits=((x>>>4)&31)+1,samples=(x&15)*2**32+dv.getUint32(14);
    const md5=info.subarray(18,34);
    if(md5.some(b=>b!==0))rec.id=[...md5].map(b=>b.toString(16).padStart(2,'0')).join('').slice(0,16);
    else rec.id=await sha1Hex([new TextEncoder().encode(samples+' '+rate),new Uint8Array(await file.slice(p,p+65536).arrayBuffer())]);
    rec.seconds=rate?Math.round(samples/rate):0;rec.bits=bits;rec.rate=rate;rec.sound=Math.max(0,file.size-p);rec.ok=true;
  }catch(e){
    rec.id=await sha1Hex([new TextEncoder().encode(String(file.size)),new Uint8Array(await file.slice(0,65536).arrayBuffer())]); // other tags give an MP4 file another ID, as in flactags.py
    try{const m=await parseMp4(file);rec.seconds=m.seconds;rec.bits=m.bits;rec.rate=m.rate;rec.sound=m.sound;rec.ok=true;tags=m.tags}catch(e2){
      try{const m=await readOther(file,head);for(const k of['id','seconds','bits','rate','sound'])rec[k]=m[k];rec.seconds=Math.round(m.seconds);rec.ok=true;tags=m.tags}catch(e3){return rec}}}
  rec.albumartist=parseNames(tags.albumartist);rec.artist=parseNames(tags.artist);rec.composer=parseNames(tags.composer);rec.lyricist=parseNames(tags.lyricist);rec.genre=parseNames(tags.genre);
  const yr=/\d{4}/.exec(firstTag(tags,'date')||firstTag(tags,'year'));
  rec.t=firstTag(tags,'title')||rec.t;rec.album=firstTag(tags,'album');rec.year=yr?yr[0]:'';
  rec.label=firstTag(tags,'organization')||firstTag(tags,'label');rec.track=intTag(firstTag(tags,'tracknumber'));rec.disc=intTag(firstTag(tags,'discnumber'))||1;
  rec.gain_track=gainTag(firstTag(tags,'replaygain_track_gain'));rec.gain_album=gainTag(firstTag(tags,'replaygain_album_gain'));
  rec.bpm=bpmTag([...(tags.bpm||[]),...(tags.tbpm||[])]);rec.lyrics=firstTag(tags,'lyrics')||firstTag(tags,'unsyncedlyrics');
  return rec}

async function coverHue(blob){
  try{const bmp=await createImageBitmap(blob,{resizeWidth:32,resizeHeight:32,resizeQuality:'low'});
    const c=typeof OffscreenCanvas!=='undefined'?new OffscreenCanvas(32,32):Object.assign(document.createElement('canvas'),{width:32,height:32});
    const g=c.getContext('2d');g.drawImage(bmp,0,0,32,32);bmp.close?.();
    const d=g.getImageData(0,0,32,32).data,bins=Array.from({length:24},()=>[0,0,0]);let total=0;
    for(let i=0;i<d.length;i+=4){
      const lin=v=>v>10?((v/255+.055)/1.055)**2.4:v/255/12.92;
      const r=lin(d[i]),gr=lin(d[i+1]),b=lin(d[i+2]);
      const k=Math.cbrt(.4122*r+.5363*gr+.0515*b),m=Math.cbrt(.2119*r+.6807*gr+.1074*b),s=Math.cbrt(.0883*r+.2817*gr+.63*b);
      const a=1.978*k-2.4286*m+.4506*s,bb=.0259*k+.7828*m-.8087*s,st=a*a+bb*bb,rt=Math.sqrt(st);total+=rt;
      const bi=Math.floor(((Math.atan2(bb,a)*180/Math.PI+360)%360)/15);bins[bi][0]+=st;bins[bi][1]+=a*rt;bins[bi][2]+=bb*rt}
    if(total/(d.length/4)<.02)return 0;
    const best=bins.reduce((p,q)=>q[0]>p[0]?q:p);return Math.round(((Math.atan2(best[2],best[1])*180/Math.PI)+360)%360)||360}
  catch(e){return 0}}

const commonOf=vals=>{const c=new Map();for(const v of vals){if(!v)continue;const k=Array.isArray(v)?JSON.stringify(v):v;if(Array.isArray(v)&&!v.length)continue;const e=c.get(k)||[0,v];e[0]++;c.set(k,e)}let best=null;for(const e of c.values())if(!best||e[0]>best[0])best=e;return best?best[1]:''};

/* ---- a scan that can be watched and stopped ---- there is one at a time, and a new one ends the one before. HD.onScan hears where it is, and null at its end.
   step is list, songs or covers. The total is 0 while nobody knows it, and left is in ms, or null until there is something to go by */
let scan_=null;
const scanOver=()=>new DOMException('The scan was stopped','AbortError');
const beginScan=name=>{HD.stopScan();const j=scan_={name,step:'list',done:0,total:0,left:null,over:false,marks:[],soon:0};HD.onScan?.(j);return j};
const endScan=j=>{clearTimeout(j.soon);if(scan_===j){scan_=null;HD.onScan?.(null)}};
HD.stopScan=()=>{const j=scan_;if(j){j.over=true;endScan(j)}return!!j};
/* told ten times a second at most, and the last figure always, also when the drive then stops */
function scanAt(j,step,done,total){if(!j)return;if(j.over)throw scanOver();const fresh=step!==j.step;if(fresh)j.marks=[];Object.assign(j,{step,done,total});
  if(fresh||total&&done===total){clearTimeout(j.soon);j.soon=0;scanSaid(j)}else j.soon||=setTimeout(()=>{j.soon=0;scanSaid(j)},100)}
/* the speed is that of the last seconds, since the songs that are known already go by in no time */
function scanSaid(j){const now=performance.now(),m=j.marks;m.push([now,j.done]);while(m.length>2&&now-m[1][0]>4000)m.shift();
  const ms=now-m[0][0],n=j.done-m[0][1];j.left=j.total&&ms>1500&&n>0?(j.total-j.done)*ms/n:null;HD.onScan?.(j)}

const SCAN_KEEP=200; // songs that are saved together, so that a scan that ends early was not for nothing
async function buildScanned(entries,coverFiles,cachePrefix,job){
  const lyrics={},folders=new Map(),cached=new Map();let dirty=[];
  let db=null;try{db=await openScanDb()}catch(e){}
  if(db&&entries.length){
    await scanBatch(db,'readonly',o=>{for(const[path]of entries){const key=cachePrefix+':'+path,req=o.get(key);req.onsuccess=()=>{if(req.result)cached.set(key,req.result)}}}).catch(()=>{})}
  const results=new Array(entries.length);let nextIdx=0,done=0,failed=null;
  const keep=async()=>{const some=dirty;dirty=[];if(db&&some.length)await scanBatch(db,'readwrite',o=>{for(const[k,v]of some)o.put(v,k)}).catch(()=>{})};
  const work=async()=>{while(!failed&&nextIdx<entries.length){const idx=nextIdx++;
    const[path,getFile]=entries[idx],file=await getFile(),key=cachePrefix+':'+path;
    let rec=cached.get(key);
    if(!rec||rec.size!==file.size||rec.mtime!==file.lastModified||rec.song?.sound==null||rec.song?.t==null||!rec.song.ok&&rec.reader!==SCAN_READER){
      const song=await readAudioTag(file,path);rec={size:file.size,mtime:file.lastModified,reader:SCAN_READER,song};dirty.push([key,rec]);if(dirty.length>=SCAN_KEEP)await keep()}
    results[idx]={...rec.song,path,size:file.size||rec.song.size||0};
    scanAt(job,'songs',++done,entries.length)}};
  scanAt(job,'songs',0,entries.length);
  await Promise.all(Array.from({length:Math.min(SCAN_CONC,entries.length)},()=>work().catch(e=>{failed??=e})));
  await keep();db?.close();if(failed)throw failed;
  for(const s of results){
    if(s.lyrics)lyrics[s.id]=s.lyrics;
    const dir=s.path.includes('/')?s.path.slice(0,s.path.lastIndexOf('/')):'';
    (folders.get(dir)??(folders.set(dir,[]),folders.get(dir))).push(s)}
  const albums=[],covers=new Map(),pictures=[...folders.keys()].filter(f=>coverFiles.has(f)).length;if(pictures)scanAt(job,'covers',0,pictures);
  for(const[folder,recs]of folders){
    recs.sort((a,b)=>a.disc-b.disc||a.track-b.track||compare(a.path,b.path));
    const format=r=>(r.bits?r.bits+'-':'')+r.rate/1000,fmts=new Set(recs.filter(r=>r.ok).map(format));
    const by=commonOf(recs.map(r=>r.albumartist))||commonOf(recs.map(r=>r.composer))||[];
    const cov=coverFiles.get(folder);let hue=0;
    if(cov){const f=await cov.get();covers.set(folder,f);hue=await coverHue(f);scanAt(job,'covers',covers.size,pictures)}
    const mixed_=fmts.size>1;
    const al={p:folder,t:commonOf(recs.map(r=>r.album))||folder.split('/').pop()||'Loose songs',y:commonOf(recs.map(r=>r.year)),o:commonOf(recs.map(r=>r.label)),by:Array.isArray(by)?by:[],c:cov?.name||'',h:hue||0,q:mixed_?'Mixed':[...fmts][0]||'',m:Math.max(...recs.map(r=>r.added||0)),
      s:recs.map(r=>{const o={i:r.id,f:r.path.split('/').pop(),t:r.t,a:r.artist,c:r.composer,l:r.lyricist,g:r.genre,n:r.track,k:r.disc!==1?r.disc:0,d:r.seconds,rt:r.gain_track,ra:r.gain_album,b:r.bpm,m:r.added,z:Math.round((r.size||0)/1024),r:r.seconds&&r.sound?Math.round(r.sound/125/r.seconds):0,q:mixed_&&r.ok?format(r):'',ly:r.lyrics?1:0,x:r.ok?0:1};for(const k in o)if(!o[k]||(Array.isArray(o[k])&&!o[k].length))delete o[k];return o})};
    for(const k in al)if(!al[k]||(Array.isArray(al[k])&&!al[k].length))delete al[k];
    albums.push(al)}
  return{library:{v:1,built:new Date().toISOString().slice(0,19),albums},lyrics,covers,sheets:new Map()}}

HD.scanFolder=async handle=>{const job=beginScan(handle.name);try{
  const entries=[],coverFiles=new Map(),others=new Map();
  const walk=async(dir,rel)=>{for await(const[name,h]of dir.entries()){
    scanAt(job,'list',entries.length,0);if(name.startsWith('.'))continue;
    if(h.kind==='directory'){if(!rel&&SCAN_SKIP.has(name.toLowerCase()))continue;await walk(h,rel?rel+'/'+name:name)}
    else if(SCAN_AUDIO.test(name))entries.push([rel?rel+'/'+name:name,()=>h.getFile()]);
    else if(SCAN_COVER.test(name)&&!coverFiles.has(rel))coverFiles.set(rel,{name,get:()=>h.getFile()});else otherKind(others,name)}};
  await walk(handle,'');entries.sort((a,b)=>compare(a[0],b[0]));
  if(!entries.length)throw nothingIn(handle.name,others);
  return{...await buildScanned(entries,coverFiles,'dir:'+handle.name,job),others}}finally{endScan(job)}};

HD.scanFileMap=async(map,label='this folder')=>{const job=beginScan(label);try{
  const entries=[],coverFiles=new Map(),others=new Map();
  for(const[rel,f]of map){const parts=rel.split('/'),name=parts.pop(),dir=parts.join('/');
    if(parts[0]&&SCAN_SKIP.has(parts[0].toLowerCase()))continue;
    if(SCAN_AUDIO.test(name))entries.push([rel,async()=>f]);
    else if(SCAN_COVER.test(name)&&!coverFiles.has(dir))coverFiles.set(dir,{name,get:async()=>f});else otherKind(others,name)}
  entries.sort((a,b)=>compare(a[0],b[0]));
  if(!entries.length)throw nothingIn(label,others);
  return{...await buildScanned(entries,coverFiles,'files',job),others}}finally{endScan(job)}};
