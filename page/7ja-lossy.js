/* ---- joining MP3, AAC and Opus ---- an encoder puts some silence before a song and some after it, and writes down how much: LAME in the first frame of an MP3, iTunes and others in the .m4a, and Opus always.
   Without those figures nothing can be joined exactly, so such a file goes to the ordinary player, as FLAC files do that can't be read.
   Each opener gives what openFlac gives, and from(sample): the packets from a little before that sample on, as {data, n: first sample, size}. "skip" is what lies before the song. */
const NOTHERE='This song does not say where it begins.',WARM=12; // frames of an MP3 that are read before the place: one may use up to 511 bytes of those before it
/* a frame of an MP3: how long it is in bytes and in samples */
const MP3KBPS=[[0,32,40,48,56,64,80,96,112,128,160,192,224,256,320],[0,8,16,24,32,40,48,56,64,80,96,112,128,144,160]];
function mp3At(b,i){if(b[i]!==255||(b[i+1]&230)!==226)return null;const v=b[i+1]>>3&3,k=b[i+2]>>4,r=b[i+2]>>2&3;if(v===1||!k||k===15||r===3)return null;const rate=[44100,48000,32000][r]>>(v===3?0:v===2?1:2),size=v===3?1152:576;
  return{rate,size,channels:b[i+3]>>6===3?1:2,len:Math.floor(size/8*MP3KBPS[v===3?0:1][k]*1000/rate)+(b[i+2]>>1&1),side:v===3?(b[i+3]>>6===3?17:32):b[i+3]>>6===3?9:17}}
async function openMp3(file,start){const b=await bytes(file,start,start+16384);let i=0,h=null;for(;i+4<b.length;i++){h=mp3At(b,i);if(h&&(i+h.len+4>b.length||mp3At(b,i+h.len)))break;h=null}if(!h)throw Error(NOTHERE);
  const at=i+4+h.side,name=boxName(b,at),flags=b[at+7];if(name!=='Info'&&name!=='Xing'||!(flags&1))throw Error(NOTHERE);
  const count=mp4Uint(b,at+8,4),lame=at+8+4+(flags&2?4:0)+(flags&4?100:0)+(flags&8?4:0),delay=b[lame+21]<<4|b[lame+22]>>4,padding=(b[lame+22]&15)<<8|b[lame+23];
  if(!/^(LAME|Lavc|Lavf|GOGO|L3\.9)/.test(String.fromCharCode(...b.subarray(lame,lame+4)))||!delay&&!padding)throw Error(NOTHERE);
  /* a decoder is 529 samples late by itself */
  const s={file,rate:h.rate,channels:h.channels,skip:delay+529,total:count*h.size-delay-padding,config:{codec:'mp3',sampleRate:h.rate,numberOfChannels:h.channels},places:[start+i+h.len]}; // where each frame begins that was seen so far
  s.from=async function*(sample){let n=Math.max(0,Math.floor(sample/h.size)-WARM),off,have=new Uint8Array(0),over=false;const all=s.places;if(n<all.length)off=all[n];else{n=all.length-1;off=all[n]}const first=Math.max(0,Math.floor(sample/h.size)-WARM);let i=0;
    for(;;){if(!over&&have.length-i<2048){const more=await bytes(file,off+have.length,off+have.length+262144);if(more.length){const j=new Uint8Array(have.length-i+more.length);j.set(have.subarray(i));j.set(more,have.length-i);off+=i;have=j;i=0}else over=true}
      if(i+4>have.length)return;const f=mp3At(have,i);if(!f||f.rate!==h.rate){i++;continue}if(i+f.len>have.length)return;all[n]??=off+i;if(n>=first)yield{data:have.slice(i,i+f.len),n:n*h.size,size:h.size};n++;i+=f.len}};
  return s}

/* the tables of an .m4a say where each packet is */
async function openM4a(file){let moov=null;for(let p=0;p+8<=file.size;){const h=await bytes(file,p,p+16);let size=mp4Uint(h,0,4),from=8;if(size===1){size=mp4Uint(h,8,8);from=16}size||=file.size-p;if(size<from)break;if(boxName(h,4)==='moov'){moov=await bytes(file,p+from,p+size);break}p+=size}
  const need_=x=>{if(!x)throw Error(NOTHERE);return x},inside=(path,a=0,z=moov.length)=>[...mp4Inside(moov,path,a,z)],one=(path,a,z)=>inside(path,a,z)[0];need_(moov);
  const trak=need_(inside(['trak']).find(([a,z])=>one(['mdia','minf','smhd'],a,z))),[t0,t1]=trak,u=(at,n=4)=>mp4Uint(moov,at,n),box=(...path)=>need_(one(path,t0,t1))[0];
  const stbl=['mdia','minf','stbl'],entry=box(...stbl,'stsd')+8;if(boxName(moov,entry+4)!=='mp4a')throw Error(NOTHERE);
  /* the entry for mp4a holds esds, and in that descriptor 5 is what the decoder needs */
  let e=-1;for(let i=entry+8;i<entry+u(entry)-4;i++)if(boxName(moov,i)==='esds'){e=i+8;break}need_(e>0);const end_=entry+u(entry);let config=null;
  const walk=(i,z)=>{while(i<z&&!config){const tag=moov[i++];let n=0,c;do{c=moov[i++];n=n<<7|c&127}while(c&128);if(tag===3)walk(i+3+(moov[i+2]&128?2:0),i+n);else if(tag===4)walk(i+13,i+n);else if(tag===5)config=moov.slice(i,i+n);i+=n}};walk(e,end_);need_(config);
  const kind=config[0]>>3,ri=(config[0]&7)<<1|config[1]>>7,rate=[96000,88200,64000,48000,44100,32000,24000,22050,16000,12000,11025,8000][ri],channels=config[1]>>3&15;if(kind!==2||!rate||channels<1||channels>2)throw Error(NOTHERE);
  const mdhd=box('mdia','mdhd'),scale=u(mdhd+(moov[mdhd]?20:12));if(scale!==rate)throw Error(NOTHERE);
  const sz=box(...stbl,'stsz'),same=u(sz+4),count=u(sz+8),sizeOf=i=>same||u(sz+12+4*i),tt=box(...stbl,'stts');let long=0;for(let i=0;i<u(tt+4);i++){const n=u(tt+8+8*i),d=u(tt+12+8*i);if(d!==1024&&i<u(tt+4)-1)throw Error(NOTHERE);long+=n*d}
  const wide=!one([...stbl,'stco'],t0,t1),co=box(...stbl,wide?'co64':'stco'),sc=box(...stbl,'stsc'),runs=u(sc+4),chunks=u(co+4),place=new Float64Array(count);
  for(let c=1,r=0,i=0;c<=chunks&&i<count;c++){while(r+1<runs&&u(sc+8+12*(r+1))<=c)r++;let p=u(co+8+(wide?8:4)*(c-1),wide?8:4);for(let k=u(sc+12+12*r);k>0&&i<count;k--){place[i]=p;p+=sizeOf(i++)}}
  /* iTunes writes the figures into a comment, others into an edit list. The time of that one is coarse, so the length comes from the packets where the two agree */
  let skip=-1,total=0;const text=new TextDecoder('latin1').decode(moov),m=/iTunSMPB[\s\S]{0,40}?data[\s\S]{8}\s*[\dA-F]{8} ([\dA-F]{8}) ([\dA-F]{8}) ([\dA-F]{16})/.exec(text);
  if(m){skip=parseInt(m[1],16);total=parseInt(m[3],16)}else{const el_=one(['edts','elst'],t0,t1);if(el_){const a=el_[0],v=moov[a],n=u(a+4),w=v?8:4;let i=0;const at=k=>a+8+k*(2*w+4);while(i<n&&u(at(i)+w,w)>=2**(8*w)-1)i++;if(i===n-1&&!i){skip=u(at(i)+w,w);const mv=need_(one(['mvhd']))[0],ms=u(mv+(moov[mv]?20:12)),said=u(at(i),w)/ms*rate;total=long-skip;if(said<total-rate/ms-1)total=Math.round(said)}}}
  if(skip<=0||total<=0||total+skip>count*1024)throw Error(NOTHERE);
  const s={file,rate,channels,skip,total,config:{codec:'mp4a.40.2',sampleRate:rate,numberOfChannels:channels,description:config}};
  s.from=async function*(sample){let have=new Uint8Array(0),off=0;for(let i=Math.max(0,Math.floor(sample/1024)-3);i<count;i++){const p=place[i],n=sizeOf(i);if(p<off||p+n>off+have.length){off=p;have=await bytes(file,p,p+Math.max(n,262144))}if(have.length<n)return;yield{data:have.slice(p-off,p-off+n),n:i*1024,size:1024}}};
  return s}

/* Opus in Ogg: pages that hold packets, or parts of them, and say how many samples end there */
const opusSize=b=>{const k=b[0]>>3,one=k<12?[480,960,1920,2880][k&3]:k<16?[480,960][k&1]:120<<(k&3);return one*((b[0]&3)===0?1:(b[0]&3)<3?2:b[1]&63)};
function oggAt(b,i){if(b[i]!==79||b[i+1]!==103||b[i+2]!==103||b[i+3]!==83||b[i+4]||i+27>b.length)return null;const n=b[i+26];if(i+27+n>b.length)return null;let len=0;for(let k=0;k<n;k++)len+=b[i+27+k];const v=new DataView(b.buffer,b.byteOffset+i,27),hi=v.getUint32(10,true);
  return{goes:b[i+5]&1,at:hi===0xffffffff?-1:hi*2**32+v.getUint32(6,true),serial:v.getUint32(14,true),lace:b.subarray(i+27,i+27+n),body:i+27+n,len:27+n+len}}
async function openOpus(file){const b=await bytes(file,0,65536),p=oggAt(b,0);if(!p||String.fromCharCode(...b.subarray(p.body,p.body+8))!=='OpusHead')throw Error(NOTHERE);const head=b.slice(p.body,p.len),channels=head[9],skip=head[10]|head[11]<<8;if(head[18])throw Error(NOTHERE);
  /* Chrome would cut off what lies before the song by itself, at the start and after each jump, and then say wrong times */
  const bareHead=head.slice();bareHead[10]=bareHead[11]=0;
  /* the last page says how long it is */
  let last=-1;for(let back=65536;last<0&&back<=1<<20;back*=4){const from=Math.max(0,file.size-back),t=await bytes(file,from,file.size);for(let i=t.length-27;i>=0&&last<0;i--){const q=t[i]===79&&oggAt(t,i);if(q&&q.serial===p.serial&&q.at>=0)last=q.at}if(!from)break}
  if(last<=skip)throw Error(NOTHERE);
  const s={file,rate:48000,channels,skip,total:last-skip,config:{codec:'opus',sampleRate:48000,numberOfChannels:channels,description:bareHead}};
  /* the last page that ends before a sample, by halving the file. Gives where the next one begins, and the sample there */
  const pageAt=async sample=>{let lo=0,hi=file.size,best=null;while(hi-lo>65536){const mid=Math.floor((lo+hi)/2),t=await bytes(file,mid,mid+131072);let hit=null;for(let i=0;i+27<t.length;i++){const q=t[i]===79&&oggAt(t,i);if(q&&q.serial===p.serial&&q.at>0){hit={next:mid+i+q.len,at:q.at};break}}if(!hit||hit.at>sample)hi=mid;else{best=hit;lo=mid}}return best};
  s.from=async function*(sample){const got=sample>48000?await pageAt(sample-4800):null;let off=got?.next??0,at=got?.at??0,have=new Uint8Array(0),i=0,part=null,heads=got?0:2,lost=!!got,over=false;
    for(;;){if(!over&&have.length-i<70000){const more=await bytes(file,off+have.length,off+have.length+262144);if(more.length){const j=new Uint8Array(have.length-i+more.length);j.set(have.subarray(i));j.set(more,have.length-i);off+=i;have=j;i=0}else over=true}
      if(i+27>have.length)return;const q=oggAt(have,i);if(!q||i+q.len>have.length||q.serial!==p.serial){i++;part=null;lost=true;continue}let x=q.body,from=x;if(!q.goes)part=null;else if(!part)lost=true;
      for(let k=0;k<q.lace.length;k++){x+=q.lace[k];if(q.lace[k]===255&&k<q.lace.length-1)continue;let d=have.slice(from,x);from=x;const whole_=q.lace[k]<255;if(part){const j=new Uint8Array(part.length+d.length);j.set(part);j.set(d,part.length);d=j}
        if(!whole_){part=d;break}part=null;if(lost){lost=false;if(q.goes)continue}if(heads){heads--;continue}if(!d.length)continue;const size=opusSize(d);yield{data:d,n:at,size};at+=size}i+=q.len}};
  return s}

/* only the song itself: what the encoder put before and after it is cut off */
async function*onlySong(s,from){for await(const x of decoded(s,s.from(from+s.skip))){const t=x.t-s.skip,a=Math.max(0,-t),z=Math.min(x.n,s.total-t);if(z<=a)continue;yield{t:t+a,n:z-a,p:a||z<x.n?x.p.map(f=>f.slice(a,z)):x.p}}}
/* whatever the file is, by what is in it: a server may send another kind than the name says */
async function openSound(file){let p=0,b=await bytes(file,0,12);if(b[0]===73&&b[1]===68&&b[2]===51)p=10+((b[6]&127)<<21|(b[7]&127)<<14|(b[8]&127)<<7|b[9]&127);if(p)b=await bytes(file,p,p+12);const four=boxName(b,0);
  if(four==='fLaC')return openFlac(file);const s=four==='OggS'?await openOpus(file):boxName(b,4)==='ftyp'?await openM4a(file):await openMp3(file,p);if(!(await AudioDecoder.isConfigSupported(s.config)).supported)throw Error('The browser can’t decode this song by itself.');return s}
Object.assign(HD.flac,{openSound,bare:onlySong});
