/* ---- MP3, AAC, WAV and Ogg ---- the same as moretags.py, which has more to say about it. 1b-scan.js asks for what is neither FLAC nor MP4 */
const KBPS={13:[0,32,40,48,56,64,80,96,112,128,160,192,224,256,320],12:[0,32,48,56,64,80,96,112,128,160,192,224,256,320,384],23:[0,8,16,24,32,40,48,56,64,80,96,112,128,144,160]};KBPS[22]=KBPS[23];
const AAC_RATES=[96000,88200,64000,48000,44100,32000,24000,22050,16000,12000,11025,8000,7350];
const ID3_NAMES={TIT2:'title',TT2:'title',TALB:'album',TAL:'album',TPE1:'artist',TP1:'artist',TPE2:'albumartist',TP2:'albumartist',TCOM:'composer',TCM:'composer',TEXT:'lyricist',TXT:'lyricist',TCON:'genre',TCO:'genre',TDRC:'date',TYER:'date',TYE:'date',TDRL:'year',TRCK:'tracknumber',TRK:'tracknumber',TPOS:'discnumber',TPA:'discnumber',TPUB:'organization',TPB:'organization',TBPM:'bpm',TBP:'bpm'};
const OTHER_NAMES={'album artist':'albumartist',year:'date',track:'tracknumber',disc:'discnumber',publisher:'organization','unsynced lyrics':'lyrics'},otherName=k=>Object.hasOwn(OTHER_NAMES,k)?OTHER_NAMES[k]:k;
const WAV_NAMES={INAM:'title',IART:'artist',IPRD:'album',ICRD:'date',IGNR:'genre',ITRK:'tracknumber',IPRT:'tracknumber',IMUS:'composer',IWRI:'lyricist',IPUB:'organization'};
const ID3_GENRES=('Blues|Classic Rock|Country|Dance|Disco|Funk|Grunge|Hip-Hop|Jazz|Metal|New Age|Oldies|Other|Pop|R&B|Rap|Reggae|Rock|'+
  'Techno|Industrial|Alternative|Ska|Death Metal|Pranks|Soundtrack|Euro-Techno|Ambient|Trip-Hop|Vocal|Jazz+Funk|Fusion|'+
  'Trance|Classical|Instrumental|Acid|House|Game|Sound Clip|Gospel|Noise|Alt. Rock|Bass|Soul|Punk|Space|Meditative|'+
  'Instrumental Pop|Instrumental Rock|Ethnic|Gothic|Darkwave|Techno-Industrial|Electronic|Pop-Folk|Eurodance|Dream|'+
  'Southern Rock|Comedy|Cult|Gangsta Rap|Top 40|Christian Rap|Pop/Funk|Jungle|Native American|Cabaret|New Wave|Psychedelic|'+
  'Rave|Showtunes|Trailer|Lo-Fi|Tribal|Acid Punk|Acid Jazz|Polka|Retro|Musical|Rock & Roll|Hard Rock|Folk|Folk-Rock|'+
  'National Folk|Swing|Fast-Fusion|Bebop|Latin|Revival|Celtic|Bluegrass|Avantgarde|Gothic Rock|Progressive Rock|'+
  'Psychedelic Rock|Symphonic Rock|Slow Rock|Big Band|Chorus|Easy Listening|Acoustic|Humour|Speech|Chanson|Opera|'+
  'Chamber Music|Sonata|Symphony|Booty Bass|Primus|Porn Groove|Satire|Slow Jam|Club|Tango|Samba|Folklore|Ballad|'+
  'Power Ballad|Rhythmic Soul|Freestyle|Duet|Punk Rock|Drum Solo|A Cappella|Euro-House|Dance Hall|Goa|Drum & Bass|'+
  'Club-House|Hardcore|Terror|Indie|BritPop|Afro-Punk|Polsk Punk|Beat|Christian Gangsta Rap|Heavy Metal|Black Metal|'+
  'Crossover|Contemporary Christian|Christian Rock|Merengue|Salsa|Thrash Metal|Anime|JPop|Synthpop').split('|');
const HASHED=65536,SEARCHED=262144,safeInt=(b,at)=>(b[at]&127)<<21|(b[at+1]&127)<<14|(b[at+2]&127)<<7|b[at+3]&127,leInt=(b,at,n)=>{let v=0;for(let i=at+n-1;i>=at;i--)v=v*256+(b[i]||0);return v};
const textOf=(b,kind='utf-8')=>new TextDecoder(kind).decode(b),asBytes=t=>new TextEncoder().encode(t);
/* tags is what is known by now. An own list for each name, or a tag called "constructor" would find something */
const addTag=(tags,k,vs)=>{if(!Object.hasOwn(tags,k))tags[k]=[];tags[k].push(...vs)},anyText=vs=>(vs||[]).some(v=>v.trim()),fillTags=(tags,more)=>{for(const k in more)if(anyText(more[k])&&!(Object.hasOwn(tags,k)&&anyText(tags[k])))tags[k]=more[k]};
/* "FF 00" stands for FF in a tag that no player should take for sound */
const plainBytes=b=>{const out=new Uint8Array(b.length);let n=0;for(let i=0;i<b.length;i++){out[n++]=b[i];if(b[i]===255&&b[i+1]===0)i++}return out.subarray(0,n)};
const id3Texts=part=>{const k=part[0],b=part.subarray(1);return textOf(b,k===1||k===2?(k===2||b[0]===254&&b[1]===255?'utf-16be':'utf-16le'):k===3?'utf-8':'windows-1252').replaceAll('\ufeff','').split('\0')};
const id3Genres=t=>{const m=/^\s*((?:\(\d+\))*)\s*([^]*?)\s*$/.exec(t);if(m[2]&&!/^\d+$/.test(m[2]))return[m[2]];return((m[1]||m[2]).match(/\d+/g)||[]).map(n=>ID3_GENRES[n]).filter(Boolean)};
/* the parts of an ID3v2 tag that wanted() asks for: [name, bytes] */
function*id3Parts(b,wanted){const major=b[3],flags=b[5];let body=b.subarray(10,10+safeInt(b,6));if(![2,3,4].includes(major)||major===2&&flags&64)return;if(flags&128&&major<4)body=plainBytes(body);
  let at=flags&64?(major===3?4+mp4Uint(body,0,4):safeInt(body,0)):0;const name=major===2?3:4,head=major===2?6:10;
  while(at+head<=body.length&&body[at]){const kind=String.fromCharCode(...body.subarray(at,at+name)),start=at+head;let n=mp4Uint(body,at+name,name);
    if(major===4){const safe=safeInt(body,at+4),fits=n=>start+n===body.length||body[start+n]===0||/^[A-Z][A-Z0-9]{3}$/.test(boxName(body,start+n));if(n===safe||fits(safe)||!fits(n))n=safe}
    const how=major>2?body[at+9]:0;at=start+n;if(at>body.length)return;if(!wanted(kind))continue;let part=body.subarray(start,at);
    if(major===3){if(how&192)continue;part=part.subarray(how>>5&1)}
    else if(major===4){if(how&12)continue;part=part.subarray((how>>6&1)+4*(how&1));if(how&2||flags&128)part=plainBytes(part)}
    yield[kind,part]}}
function id3Tags(b){const tags={};for(const[kind,part]of id3Parts(b,k=>Object.hasOwn(ID3_NAMES,k)||/^(TXXX?|USLT|ULT)$/.test(k))){
    if(kind==='USLT'||kind==='ULT'){const x=new Uint8Array(Math.max(1,part.length-3));x[0]=part[0];x.set(part.subarray(4),1);const ts=id3Texts(x);addTag(tags,'lyrics',[ts.length>1?ts[1]:ts[0]]);continue}
    let texts=id3Texts(part),label=ID3_NAMES[kind];if(!label)label=otherName(texts.shift().trim().toLowerCase());else if(label==='genre')texts=texts.flatMap(id3Genres);addTag(tags,label,texts)}return tags}
function id3v1Tags(b){const t=(x,y)=>[textOf(b.subarray(x,y),'windows-1252').split('\0')[0].trim()];return{title:t(3,33),artist:t(33,63),album:t(63,93),date:t(93,97),tracknumber:!b[125]&&b[126]?[String(b[126])]:[],genre:id3Genres(String(b[127]))}}
function apeTags(b){const tags={};let at=boxName(b,0)==='APET'?32:0;while(at+8<b.length){const n=leInt(b,at,4),kind=b[at+4]>>1&3,stop=b.indexOf(0,at+8);if(stop<0||stop+1+n>b.length)break;
    const name=String.fromCharCode(...b.subarray(at+8,stop)).toLowerCase();at=stop+1+n;if(!kind)addTag(tags,otherName(name),textOf(b.subarray(stop+1,at)).split('\0'))}return tags}

/* a frame of MP3 or AAC at this place, or null. k is what all frames of a file share */
function soundFrame(b,at){if(at+7>b.length||b[at]!==255||(b[at+1]&0xE0)!==0xE0)return null;
  if((b[at+1]&0xF6)===0xF0){const r=b[at+2]>>2&15,n=(b[at+3]&3)<<11|b[at+4]<<3|b[at+5]>>5;return r<13&&n>7?{k:'aac'+AAC_RATES[r],aac:true,rate:AAC_RATES[r],n,samples:((b[at+6]&3)+1)*1024,kbps:0}:null}
  const v=b[at+1]>>3&3,layer=4-(b[at+1]>>1&3),step=b[at+2]>>4,r=b[at+2]>>2&3;if(v===1||layer!==2&&layer!==3||!step||step===15||r===3)return null;
  const first=v===3,kbps=KBPS[(first?10:20)+layer][step],rate=Math.floor([44100,48000,32000][r]/{3:1,2:2,0:4}[v]),samples=first||layer===2?1152:576;return{k:'mp3'+rate,rate,n:Math.floor(samples*125*kbps/rate)+(b[at+2]>>1&1),samples,kbps}}
function firstFrame(b){for(let at=b.indexOf(255);at>=0;at=b.indexOf(255,at+1)){let to=at,k='',n=0;for(;n<3;n++){const f=soundFrame(b,to);if(!f||k&&f.k!==k)break;k=f.k;to+=f.n}if(n===3||n>1&&to>=b.length)return at}throw Error('no sound')}
function walkFrames(b,at){const k=soundFrame(b,at).k,kbps=new Set();let samples=0;while(at>=0){const f=soundFrame(b,at);if(f?.k===k){samples+=f.samples;kbps.add(f.kbps);at+=f.n}else at=b.indexOf(255,at+1)}return{samples,kbps}}
function countedSamples(b,at,samples){const alone=b[at+3]>>6===3,p=at+4+(b[at+1]&8?(alone?17:32):(alone?9:17)),mark=boxName(b,p),has=b[p+7];
  if((mark==='Xing'||mark==='Info')&&has&1){let n=mp4Uint(b,p+8,4)*samples;const q=p+12+4*(has>>1&1)+100*(has>>2&1)+4*(has>>3&1);if(/^[A-Za-z]$/.test(String.fromCharCode(b[q]))&&b.length>=q+24)n-=(b[q+21]<<4|b[q+22]>>4)+((b[q+22]&15)<<8|b[q+23]);return Math.max(0,n)}
  return boxName(b,at+36)==='VBRI'?mp4Uint(b,at+50,4)*samples:0}

async function mpegTags(part,start,size,tags){let end=size,old={};const last=await part(Math.max(start,end-128),end);if(last.length===128&&last[0]===84&&last[1]===65&&last[2]===71){old=id3v1Tags(last);end-=128}
  const foot=await part(Math.max(start,end-32),end);if(boxName(foot,0)==='APET'&&boxName(foot,4)==='AGEX'){const n=leInt(foot,12,4);if(n>=32&&n<=end-start){fillTags(tags,apeTags(await part(end-n,end-32)));end-=n+(foot[23]&128?32:0)}}
  fillTags(tags,old);const b=await part(start,Math.min(end,start+SEARCHED)),at=firstFrame(b),f=soundFrame(b,at),sound=end-start-at,from=start+at,id=await sha1Hex([asBytes(String(sound)),await part(from,Math.min(end,from+HASHED))]);
  let n=f.aac?0:countedSamples(b,at,f.samples);
  if(!n&&!f.aac){let steady=false;try{const middle=await part(from+Math.floor(sound/2),Math.min(end,from+Math.floor(sound/2)+HASHED)),all=new Set([...walkFrames(b.subarray(at,at+HASHED),0).kbps,...walkFrames(middle,firstFrame(middle)).kbps]);steady=all.size===1&&all.has(f.kbps)}catch(e){}
    if(steady)return{id,seconds:sound/125/f.kbps,rate:f.rate,bits:0,sound,tags}}
  n||=walkFrames(await part(from,end),0).samples;return{id,seconds:n/f.rate,rate:f.rate,bits:0,sound,tags}}

async function wavTags(part,start,size,tags){let fmt=null,sound=null,where=0;const listed={};
  for(let at=start+12;at+8<=size;){const h=await part(at,at+8),kind=boxName(h,0),from=at+8;let n=leInt(h,4,4);
    if(kind==='data'&&sound===null){if(!n||from+n>size)n=size-from;sound=n;where=from}
    else if(kind==='fmt ')fmt=await part(from,from+Math.min(n,64));
    else if(/^id3 $/i.test(kind)){const b=await part(from,from+n);if(b.length>10&&b[0]===73&&b[1]===68&&b[2]===51)fillTags(tags,id3Tags(b))}
    else if(kind==='LIST'){const b=await part(from,from+n);if(boxName(b,0)==='INFO')for(let p=4;p+8<=b.length;){const k=boxName(b,p),l=leInt(b,p+4,4);if(Object.hasOwn(WAV_NAMES,k)){let x=b.subarray(p+8,p+8+l),t;const stop=x.indexOf(0);if(stop>=0)x=x.subarray(0,stop);try{t=new TextDecoder('utf-8',{fatal:true}).decode(x)}catch(e){t=textOf(x,'windows-1252')}addTag(listed,WAV_NAMES[k],[t])}p+=8+l+(l&1)}}
    at=from+n+(n&1)}
  if(!fmt||fmt.length<16||sound===null)throw Error('no sound');fillTags(tags,listed);let kind=leInt(fmt,0,2),bits=leInt(fmt,14,2);const rate=leInt(fmt,4,4),flow=leInt(fmt,8,4);
  if(kind===0xFFFE&&fmt.length>=26){kind=leInt(fmt,24,2);bits=leInt(fmt,18,2)||bits}if(!rate||!flow)throw Error('no sound');
  return{id:await sha1Hex([asBytes(String(sound)),await part(where,where+Math.min(HASHED,sound))]),seconds:sound/flow,rate,bits:kind===1||kind===3?bits:0,sound,tags}}

async function*oggPages(part,at){for(;;){const h=await part(at,at+27);if(h.length<27||boxName(h,0)!=='OggS')return;const lengths=await part(at+27,at+27+h[26]),n=lengths.reduce((x,y)=>x+y,0);at+=27+h[26];const body=await part(at,at+n);at+=body.length;yield{who:leInt(h,14,4),begins:h[5]&2,lengths,body,at}}}
const joined=parts=>{const out=new Uint8Array(parts.reduce((n,p)=>n+p.length,0));let at=0;for(const p of parts){out.set(p,at);at+=p.length}return out};
/* the packets in front of the sound, whose they are, and where the sound starts */
async function oggHead(part,start){let who=null,need=1,at=start,open=[];const packets=[];
  for await(const g of oggPages(part,start)){const b=g.body;if(who===null){if(b[0]===1&&textOf(b.subarray(1,7))==='vorbis'&&b.length>=16)need=3;else if(textOf(b.subarray(0,8))==='OpusHead'&&b.length>=16)need=2;else if(b[0]===127&&boxName(b,1)==='FLAC'&&b.length>=51)need=1+Math.max(1,mp4Uint(b,7,2));else if(g.begins)continue;else break;who=g.who}
    if(g.who!==who)continue;at=g.at;let p=0;for(const n of g.lengths){open.push(b.subarray(p,p+n));p+=n;if(n<255){packets.push(joined(open));open=[]}}if(packets.length>=need)break}
  if(who===null||packets.length<need)throw Error('no sound');const h=packets[0];
  return{who,at,head:h,tags:h[0]===1?parseVorbis(packets[1].subarray(7)):h[0]===79?parseVorbis(packets[1].subarray(8)):(p=>p?parseVorbis(p.subarray(4)):{})(packets.slice(1).find(p=>(p[0]&127)===4))}}
async function oggTags(part,start,size){const{who,at,head:h,tags}=await oggHead(part,start);let rate,bits=0,skip=0;
  if(h[0]===1)rate=leInt(h,12,4);else if(h[0]===79){rate=48000;skip=leInt(h,10,2);const g=/^\s*(-?\d+)/.exec(tags.r128_track_gain?.[0]||'');if(g&&!tags.replaygain_track_gain)tags.replaygain_track_gain=[(g[1]/256+5).toFixed(2)]}
  else{rate=h[27]<<12|h[28]<<4|h[29]>>4;bits=((h[29]&1)<<4|h[30]>>4)+1}
  if(!rate)throw Error('no sound');const end=await part(Math.max(at,size-2*HASHED),size);let last=0;
  for(let p=end.length-27;p>=0;p--)if(end[p]===79&&boxName(end,p)==='OggS'&&leInt(end,p+14,4)===who&&end.subarray(p+6,p+14).some(x=>x!==255)){last=leInt(end,p+6,8);break}
  const sound=[];let n=0;for await(const g of oggPages(part,at)){if(g.who===who){sound.push(g.body);n+=g.body.length}if(n>=HASHED)break}
  return{id:await sha1Hex([asBytes(last+' '+rate),joined(sound).subarray(0,HASHED)]),seconds:Math.max(0,last-skip)/rate,rate,bits,sound:size-at,tags}}

/* head: the start of the file, that was read already */
async function readOther(file,head=new Uint8Array()){const part=async(a,b)=>b<=head.length?head.subarray(a,b):new Uint8Array(await file.slice(a,b).arrayBuffer()),tags={};let start=0,h;
  for(;;){h=await part(start,start+12);if(h.length<12||h[0]!==73||h[1]!==68||h[2]!==51)break;const n=10+safeInt(h,6)+(h[5]&16?10:0);fillTags(tags,id3Tags(await part(start,start+n)));start+=n}
  const kind=boxName(h,0);if(kind==='OggS')return oggTags(part,start,file.size);if((kind==='RIFF'||kind==='RF64')&&boxName(h,8)==='WAVE')return wavTags(part,start,file.size,tags);
  if(kind==='fLaC'||boxName(h,4)==='ftyp')throw Error('damaged');return mpegTags(part,start,file.size,tags)}

/* the picture of a FLAC file, or of the comments of an Ogg file */
const flacPicture=b=>{let i=4;const n=mp4Uint(b,i,4),kind=textOf(b.subarray(i+4,i+=4+n));i+=4+mp4Uint(b,i,4)+16;return new Blob([b.subarray(i+4,i+4+mp4Uint(b,i,4))],{type:kind})};
const id3Picture=b=>{for(const[kind,p]of id3Parts(b,k=>k==='APIC'||k==='PIC')){let i=1,type='';if(kind==='PIC'){type=textOf(p.subarray(1,4)).toUpperCase()==='PNG'?'image/png':'image/jpeg';i=4}else{const stop=p.indexOf(0,1);type=textOf(p.subarray(1,stop));i=stop+1;if(!type.includes('/'))type='image/'+(/png/i.test(type)?'png':'jpeg')}
    i++;if(p[0]===1||p[0]===2){while(i+1<p.length&&(p[i]||p[i+1]))i+=2;i+=2}else i=p.indexOf(0,i)+1;return new Blob([p.subarray(i)],{type})}return null};
async function otherPicture(file){const part=async(a,b)=>new Uint8Array(await file.slice(a,b).arrayBuffer()),h=await part(0,12);
  if(boxName(h,0).startsWith('ID3'))return id3Picture(await part(0,10+safeInt(h,6)));
  if(boxName(h,0)==='OggS'){const t=(await oggHead(part,0)).tags.metadata_block_picture?.[0];return t?flacPicture(Uint8Array.from(atob(t.trim()),c=>c.charCodeAt(0))):null}
  if(boxName(h,0)==='RIFF')for(let at=12;at+8<=file.size;){const c=await part(at,at+8),n=leInt(c,4,4);if(/^id3 $/i.test(boxName(c,0)))return id3Picture(await part(at+8,at+8+n));at+=8+n+(n&1)}
  return null}
