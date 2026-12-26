/* ---- in-browser music scanner ---- lets the hosted static app open any local music folder even if build_player.py was never run.
   Reads FLAC STREAMINFO + VORBIS_COMMENT tags (and basic M4A fallback) directly in the browser, with an IndexedDB cache */
const SCAN_AUDIO=/\.(flac|m4a)$/i,SCAN_COVER=/^(cover|folder)\.(jpe?g|png|webp)$/i,SCAN_NUM=/^(?:\d+-)?\d{1,3}(?:\s*-\s+|\.\s+)(?=\S)/,SCAN_SKIP=new Set(['db','docs','scripts','tamildb','logs','_player']);

const scanDb=(mode,work)=>new Promise((done,no)=>{const q=indexedDB.open('hdscan',1);q.onupgradeneeded=()=>q.result.createObjectStore('files');q.onerror=()=>no(q.error);
  q.onsuccess=()=>{const t=q.result.transaction('files',mode);let r;t.oncomplete=()=>{done(r?.result);q.result.close()};t.onabort=t.onerror=()=>{no(t.error);q.result.close()};try{r=work(t.objectStore('files'))}catch(e){no(e);q.result.close()}}});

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

async function readAudioTag(file,relPath){
  const stem=relPath.split('/').pop().replace(/\.[^.]+$/,'');
  const rec={path:relPath,title:stem.replace(SCAN_NUM,''),album:'',albumartist:[],artist:[],composer:[],lyricist:[],genre:[],year:'',label:'',track:0,disc:1,seconds:0,bits:0,rate:0,gain_track:0,gain_album:0,bpm:0,lyrics:'',id:'',ok:false,added:Math.floor((file.lastModified||Date.now())/1000)};
  try{
    const headBuf=new Uint8Array(await file.slice(0,Math.min(file.size,262144)).arrayBuffer());
    let p=0;
    if(headBuf.length>=10&&headBuf[0]===73&&headBuf[1]===68&&headBuf[2]===51)p=10+((headBuf[6]&127)<<21|(headBuf[7]&127)<<14|(headBuf[8]&127)<<7|(headBuf[9]&127));
    if(p+4>headBuf.length||headBuf[p]!==102||headBuf[p+1]!==76||headBuf[p+2]!==97||headBuf[p+3]!==67)throw Error('not flac');
    p+=4;let info=null,tags={};
    for(let last=0;!last;){
      if(p+4>headBuf.length)break;
      const b0=headBuf[p],kind=b0&127,size=(headBuf[p+1]<<16)|(headBuf[p+2]<<8)|headBuf[p+3];last=b0&128;p+=4;
      let block;
      if(p+size<=headBuf.length)block=headBuf.subarray(p,p+size);
      else if(kind===0||kind===4)block=new Uint8Array(await file.slice(p,p+size).arrayBuffer());
      if(kind===0&&block&&block.length>=34)info=block;
      else if(kind===4&&block)tags=parseVorbis(block);
      p+=size}
    if(!info)throw Error('no streaminfo');
    const dv=new DataView(info.buffer,info.byteOffset,info.byteLength);
    const x=dv.getUint32(10),rate=x>>>12,bits=((x>>>4)&31)+1,samples=(x&15)*2**32+dv.getUint32(14);
    const md5=info.subarray(18,34);
    if(md5.some(b=>b!==0))rec.id=[...md5].map(b=>b.toString(16).padStart(2,'0')).join('').slice(0,16);
    else rec.id=await sha1Hex([new TextEncoder().encode(samples+' '+rate),new Uint8Array(await file.slice(p,p+65536).arrayBuffer())]);
    rec.albumartist=parseNames(tags.albumartist);rec.artist=parseNames(tags.artist);rec.composer=parseNames(tags.composer);rec.lyricist=parseNames(tags.lyricist);rec.genre=parseNames(tags.genre);
    const yr=/\d{4}/.exec(firstTag(tags,'date')||firstTag(tags,'year'));
    rec.title=firstTag(tags,'title')||rec.title;rec.album=firstTag(tags,'album');rec.year=yr?yr[0]:'';
    rec.label=firstTag(tags,'organization')||firstTag(tags,'label');rec.track=intTag(firstTag(tags,'tracknumber'));rec.disc=intTag(firstTag(tags,'discnumber'))||1;
    rec.seconds=rate?Math.round(samples/rate):0;rec.bits=bits;rec.rate=rate;
    rec.gain_track=gainTag(firstTag(tags,'replaygain_track_gain'));rec.gain_album=gainTag(firstTag(tags,'replaygain_album_gain'));
    rec.bpm=bpmTag([...(tags.bpm||[]),...(tags.tbpm||[])]);rec.lyrics=firstTag(tags,'lyrics')||firstTag(tags,'unsyncedlyrics');rec.ok=true;
  }catch(e){
    rec.id=await sha1Hex([new TextEncoder().encode(String(file.size)),new Uint8Array(await file.slice(0,65536).arrayBuffer())])}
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

async function buildScanned(entries,coverFiles,cachePrefix,onProgress){
  const lyrics={},folders=new Map();let n=0;
  for(const[path,getFile]of entries){
    const file=await getFile();const key=cachePrefix+':'+path;
    let rec=await scanDb('readonly',o=>o.get(key)).catch(()=>null);
    if(!rec||rec.size!==file.size||rec.mtime!==file.lastModified){
      const song=await readAudioTag(file,path);rec={size:file.size,mtime:file.lastModified,song};
      scanDb('readwrite',o=>o.put(rec,key)).catch(()=>{})}
    const s={...rec.song,path};if(s.lyrics)lyrics[s.id]=s.lyrics;
    const dir=path.includes('/')?path.slice(0,path.lastIndexOf('/')):'';
    (folders.get(dir)??(folders.set(dir,[]),folders.get(dir))).push(s);
    if(++n%25===0||n===entries.length)onProgress?.('Scanning '+n+' of '+entries.length+' songs…')}
  const albums=[],covers=new Map();
  for(const[folder,recs]of folders){
    recs.sort((a,b)=>a.disc-b.disc||a.track-b.track||compare(a.path,b.path));
    const fmts=new Set(recs.filter(r=>r.ok).map(r=>r.bits+'-'+(r.rate/1000)));
    const by=commonOf(recs.map(r=>r.albumartist))||commonOf(recs.map(r=>r.composer))||[];
    const cov=coverFiles.get(folder);let hue=0;
    if(cov){const f=await cov.get();covers.set(folder,f);hue=await coverHue(f)}
    const al={p:folder,t:commonOf(recs.map(r=>r.album))||folder.split('/').pop()||'Loose songs',y:commonOf(recs.map(r=>r.year)),o:commonOf(recs.map(r=>r.label)),by:Array.isArray(by)?by:[],c:cov?.name||'',h:hue||0,q:fmts.size>1?'Mixed':[...fmts][0]||'',m:Math.max(...recs.map(r=>r.added||0)),
      s:recs.map(r=>{const o={i:r.id,f:r.path.split('/').pop(),t:r.title,a:r.artist,c:r.composer,l:r.lyricist,g:r.genre,n:r.track,k:r.disc!==1?r.disc:0,d:r.seconds,rt:r.gain_track,ra:r.gain_album,b:r.bpm,m:r.added,ly:r.lyrics?1:0,x:r.ok?0:1};for(const k in o)if(!o[k]||(Array.isArray(o[k])&&!o[k].length))delete o[k];return o})};
    for(const k in al)if(!al[k]||(Array.isArray(al[k])&&!al[k].length))delete al[k];
    albums.push(al)}
  return{library:{v:1,built:new Date().toISOString().slice(0,19),albums},lyrics,covers,sheets:new Map()}}

HD.scanFolder=async(handle,onProgress)=>{
  const entries=[],coverFiles=new Map();
  const walk=async(dir,rel)=>{for await(const[name,h]of dir.entries()){
    if(name.startsWith('.'))continue;
    if(h.kind==='directory'){if(!rel&&SCAN_SKIP.has(name.toLowerCase()))continue;await walk(h,rel?rel+'/'+name:name)}
    else if(SCAN_AUDIO.test(name))entries.push([rel?rel+'/'+name:name,()=>h.getFile()]);
    else if(SCAN_COVER.test(name)&&!coverFiles.has(rel))coverFiles.set(rel,{name,get:()=>h.getFile()})}};
  onProgress?.('Listing folder…');await walk(handle,'');entries.sort((a,b)=>compare(a[0],b[0]));
  return buildScanned(entries,coverFiles,'dir:'+handle.name,onProgress)};

HD.scanFileMap=async(map,onProgress)=>{
  const entries=[],coverFiles=new Map();
  for(const[rel,f]of map){const parts=rel.split('/'),name=parts.pop(),dir=parts.join('/');
    if(parts[0]&&SCAN_SKIP.has(parts[0].toLowerCase()))continue;
    if(SCAN_AUDIO.test(name))entries.push([rel,async()=>f]);
    else if(SCAN_COVER.test(name)&&!coverFiles.has(dir))coverFiles.set(dir,{name,get:async()=>f})}
  entries.sort((a,b)=>compare(a[0],b[0]));
  return buildScanned(entries,coverFiles,'files',onProgress)};
