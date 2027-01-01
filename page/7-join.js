/* ---- joining songs without a gap ----
   An <audio> element always leaves a short gap before the next one. Here the page reads the FLAC file itself, the browser
   decodes it, and the pieces are lined up on the sound clock, so the next song begins on the sample after the last. */
const crc8=(b,i,n)=>{let c=0;for(let k=i;k<i+n;k++){c^=b[k];for(let j=0;j<8;j++)c=(c&128?c<<1^7:c<<1)&255}return c};
/* the header of a FLAC frame at place i, or null when it only looks like one. n is its number, or its first sample when the sizes vary */
function frameAt(b,i){if(b[i]!==255||(b[i+1]&254)!==248)return null;const bs=b[i+2]>>4,sr=b[i+2]&15;if(!bs||sr===15||b[i+3]>>4>10||b[i+3]&1)return null;let p=i+4,x=b[p++],n=x;
  if(x&128){let k=0,m=128;while(x&m){k++;m>>=1}if(k<2||k>7)return null;n=x&m-1;for(let j=1;j<k;j++){const y=b[p++];if((y&192)!==128)return null;n=n*64+(y&63)}}
  let size=bs===1?192:bs<6?576<<bs-2:bs>7?256<<bs-8:0;if(bs===6)size=b[p++]+1;else if(bs===7){size=(b[p]<<8|b[p+1])+1;p+=2}p+=sr===12?1:sr>12?2:0;return b[p]===crc8(b,i,p-i)?{varies:b[i+1]&1,n,size,len:p-i+1}:null}
const bytes=async(file,from,to)=>new Uint8Array(await file.slice(from,to).arrayBuffer()),startOf=(s,h)=>h.varies?h.n:h.n*s.block;
/* what the file says about itself, and where its sound starts */
async function openFlac(file){let p=0,b=await bytes(file,0,10),info=null;if(b[0]===73&&b[1]===68&&b[2]===51)p=10+((b[6]&127)<<21|(b[7]&127)<<14|(b[8]&127)<<7|b[9]&127); // an ID3 tag in front
  b=await bytes(file,p,p+4);if(String.fromCharCode(...b)!=='fLaC')throw Error('This is not a FLAC file.');p+=4;
  for(let last=0;!last;){b=await bytes(file,p,p+38);if(b.length<4)throw Error('The FLAC file is cut off.');last=b[0]&128;if(!(b[0]&127))info=b.slice(4,38);p+=4+(b[1]<<16|b[2]<<8|b[3])}
  const v=new DataView(info.buffer),x=v.getUint32(10),rate=x>>>12,channels=(x>>>9&7)+1,description=new Uint8Array(42);description.set([102,76,97,67,128,0,0,34]);description.set(info,8);
  return{file,start:p,rate,channels,total:(x&15)*2**32+v.getUint32(14),block:v.getUint16(2),config:{codec:'flac',sampleRate:rate,numberOfChannels:channels,description}}}
/* the frames from byte "at" on. A frame ends where the header of the next one is, with the number that must follow */
async function*frames(s,at){let b=new Uint8Array(0),off=at,cur=-1,h=null;for(;;){const more=await bytes(s.file,off,off+262144),j=new Uint8Array(b.length+more.length);off+=more.length;j.set(b);j.set(more,b.length);let i=h?Math.max(cur+h.len,b.length-16):0;b=j;
    for(;i+16<b.length;i++){if(b[i]!==255)continue;const g=frameAt(b,i);if(!g||h&&startOf(s,g)!==startOf(s,h)+h.size)continue;if(h)yield{data:b.slice(cur,i),n:startOf(s,h),size:h.size};cur=i;h=g;i+=g.len-1}
    if(!more.length){if(h)yield{data:b.slice(cur),n:startOf(s,h),size:h.size};return}if(cur>0){b=b.slice(cur);cur=0}}}
/* the decoded sound from byte "at" on: {t: first sample, n: how many, p: one array for each channel}. It stays only a little ahead of whoever takes it */
const sound=(s,at)=>decoded(s,frames(s,at));
async function*decoded(s,packets){const out=[];let bad=null,done=false,stop=false,wake=()=>{};const nudge=()=>wake(),d=new AudioDecoder({output:x=>{out.push(x);nudge()},error:e=>{bad=e;nudge()}});d.configure(s.config);
  (async()=>{for await(const f of packets){while(!stop&&!bad&&d.decodeQueueSize+out.length>24)await new Promise(r=>setTimeout(r,20));if(stop||bad)return;d.decode(new EncodedAudioChunk({type:'key',timestamp:Math.round(f.n/s.rate*1e6),data:f.data}))}await d.flush();done=true;nudge()})().catch(e=>{bad??=e;nudge()});
  try{for(;;){while(out.length){const x=out.shift(),n=x.numberOfFrames,p=[];for(let c=0;c<x.numberOfChannels;c++){const f=new Float32Array(n);x.copyTo(f,{planeIndex:c,format:'f32-planar'});p.push(f)}const t=Math.round(x.timestamp*s.rate/1e6);x.close();yield{t,n,p}}
      if(bad)throw bad;if(done)return;await new Promise(r=>{wake=r;if(out.length||bad||done)r()})}}finally{stop=true;for(const x of out)x.close();if(d.state!=='closed')d.close()}}
/* a byte at or a little before a sample, by halving the file */
async function byteOf(s,sample){let lo=s.start,hi=s.file.size;while(hi-lo>65536){const mid=Math.floor((lo+hi)/2),b=await bytes(s.file,mid,mid+131072);let hit=null;
    for(let i=0;i+16<b.length&&!hit;i++){const h=b[i]===255&&frameAt(b,i);if(!h)continue;for(let j=i+h.len;j+16<b.length;j++){const g=b[j]===255&&frameAt(b,j);if(g&&startOf(s,g)===startOf(s,h)+h.size){hit={i,n:startOf(s,h)};break}}}
    if(!hit||hit.n>sample)hi=mid;else lo=mid+hit.i}return lo}
/* from the rate of the file to the rate of the sound card. It remembers where it was, so two songs can go through it as one */
function resampler(from,to,channels){const g=((a,b)=>{while(b)[a,b]=[b,a%b];return a})(from,to),L=to/g,M=from/g;if(L===M)return{from,channels,push:p=>p,end:()=>null};
  const top=Math.min(1,to/from),H=Math.ceil(32/top),bank=Array(L),bessel=x=>{let s=1,t=1;for(let k=1;k<30;k++){t*=(x/2/k)**2;s+=t}return s},whole=bessel(10);
  const row=q=>{const r=new Float32Array(2*H);let all=0;for(let k=0;k<2*H;k++){const x=k-H+1-q/L,w=Math.abs(x)<H?bessel(10*Math.sqrt(1-(x/H)**2))/whole:0,y=x*top*.955;all+=r[k]=(y?Math.sin(Math.PI*y)/(Math.PI*y):1)*w}for(let k=0;k<2*H;k++)r[k]/=all;return r};
  let buf=Array.from({length:channels},()=>new Float32Array(H)),i=H,q=0; // i: the sample before the place that is worked out next, q: how far after it
  const push=p=>{buf=buf.map((b,c)=>{const j=new Float32Array(b.length+p[c].length);j.set(b);j.set(p[c],b.length);return j});const size=buf[0].length,n=Math.max(0,Math.ceil(((size-H-i)*L-q)/M)),out=buf.map(()=>new Float32Array(n));
    for(let k=0;k<n;k++){const r=bank[q]??=row(q),at=i-H+1;for(let c=0;c<channels;c++){const b=buf[c];let v=0;for(let m=0;m<2*H;m++)v+=r[m]*b[at+m];out[c][k]=v}q+=M;i+=Math.floor(q/L);q%=L}
    const drop=Math.max(0,Math.min(i-H,size));buf=buf.map(b=>b.slice(drop));i-=drop;return out};
  return{from,channels,push,end:()=>push(Array.from({length:channels},()=>new Float32Array(H)))}}
HD.flac={open:openFlac,frames,sound,byteOf,resampler};

/* a player for songs that the page decodes itself. It can be used like an <audio> element */
const AHEAD=8; // seconds of sound that are lined up
function flow(){const c=snd.context,sr=c.sampleRate,out=c.createGain();out.connect(snd.input);
  let s=null,turn=0,pos=0,clock=null,next=0,nodes=new Set(),res=null,stash=[],held=0,done=false,shut=false,seeking=false,timer=null,level=1; // next: the sample of the sound clock where the next piece goes
  const fire=n=>{a['on'+n]?.();a.dispatchEvent(new Event(n))},left=()=>next/sr-c.currentTime;
  const silence=()=>{for(const n of nodes){n.onended=null;n.stop();n.disconnect()}nodes.clear();clearInterval(timer);timer=null;clock=null;res=null;shut=false};
  const line=p=>{const n=p?.[0].length;if(!n)return;const soon=Math.ceil((c.currentTime+.02)*sr);if(next<soon){clock.at+=(soon-next)/sr;next=soon} // too late, so the rest moves up
    const b=c.createBuffer(p.length,n,sr),node=c.createBufferSource();p.forEach((f,k)=>b.copyToChannel(f,k));node.buffer=b;node.connect(out);node.start(next/sr);next+=n;nodes.add(node);node.onended=()=>{nodes.delete(node);check()}};
  const pump=()=>{if(!s||a.paused&&!a.armed||!stash.length&&!done)return;if(!clock){if(!done&&held<s.rate*.1)return;
    /* the first piece of an MP3 is only a millisecond long, and the next one would be ready too late. So the first of them go as one */
    let k=0,n=0;while(k<stash.length&&n<s.rate*.1)n+=stash[k++][0].length;if(k>1)stash.splice(0,k,stash[0].map((_,c)=>{const j=new Float32Array(n);let at=0;for(const p of stash.slice(0,k)){j.set(p[c],at);at+=p[c].length}return j}));
    next=Math.ceil((c.currentTime+.04)*sr);clock={at:next/sr,pos};if(!timer)timer=setInterval(tick,200);fire('playing')}
    res??=resampler(s.rate,sr,s.channels);while(stash.length&&left()<AHEAD){const p=stash.shift();held-=p[0].length;line(res.push(p))}};
  /* the last piece waits for a song that may follow. Without one, the song ends in silence */
  const close=()=>{if(shut)return;shut=true;line(res?.end())},all=()=>done&&!stash.length;
  const check=()=>{if(!clock||a.armed||!all())return;if(!shut&&left()<.5)close();if(!shut||left()>1e-6)return;silence();pos=a.duration;a.ended=a.paused=true;fire('timeupdate');fire('pause');fire('ended')};
  const tick=()=>{pump();if(a.armed)return;fire('timeupdate');check()};
  const oops=e=>{silence();a.error=e;a.readyState=0;fire('error')};
  /* decodes from a place on */
  const fill=async()=>{const mine=++turn,from=Math.min(s.total,Math.round(pos*s.rate));stash=[];held=0;done=from>=s.total;try{if(!done)for await(const x of s.from?onlySong(s,from):sound(s,from?await byteOf(s,from):s.start)){if(mine!==turn)return;const cut=from-x.t;if(cut<x.n){stash.push(cut>0?x.p.map(f=>f.slice(cut)):x.p);held+=x.n-Math.max(0,cut);if(seeking){seeking=false;fire('seeked')}pump()}
        while(mine===turn&&held>s.rate*2)await new Promise(r=>setTimeout(r,50));if(mine!==turn)return}if(mine!==turn)return;done=true;if(seeking){seeking=false;fire('seeked')}pump();check()}catch(e){if(mine===turn)oops(e)}};
  const a=Object.assign(new EventTarget(),{flow:true,armed:false,error:null,paused:true,ended:false,readyState:0,duration:NaN,muted:false,
    async open(file){const mine=++turn;try{const x=await openSound(file);if(mine!==turn)return;if(!x.total||x.channels>2)throw Error('This song needs the ordinary player.');s=x;a.duration=s.total/s.rate;a.readyState=4;const now=turn;fire('loadedmetadata');fire('durationchange');if(turn===now)fill()}catch(e){if(mine===turn)oops(e)}},
    play(){if(a.armed){a.armed=a.paused=false;fire('play');fire('playing');check();return Promise.resolve()}if(!a.paused)return Promise.resolve();if(a.ended){a.ended=false;pos=0;if(s)fill()}a.paused=false;fire('play');pump();return Promise.resolve()},
    pause(){if(a.armed)a.disarm();if(a.paused)return;pos=a.currentTime;silence();a.paused=true;if(s)fill();fire('pause')},
    /* lines up the first sound of b right after the last sound of this song */
    join(b){if(!clock||a.paused||!all()||!b.ready())return;const same=b.kind()===a.kind()&&!shut;if(!same)close();b.follow(next,same?res:null);shut=true},
    follow(at,r){next=at;res=r;clock={at:at/sr,pos};a.armed=true;timer=setInterval(tick,200);pump()},
    disarm(){if(!a.armed)return;a.armed=false;silence();if(s)fill()},
    ready:()=>!!s&&a.paused&&!clock&&!seeking&&(stash.length>0||done),kind:()=>s.rate+'/'+s.channels,
    removeAttribute(){turn++;silence();s=null;pos=0;stash=[];done=false;Object.assign(a,{armed:false,error:null,ended:false,paused:true,readyState:0,duration:NaN})},load(){}});
  return Object.defineProperties(a,{src:{get:()=>s?'flac:':''},volume:{get:()=>level,set(v){level=v;if(clock&&!a.armed)out.gain.setTargetAtTime(v,c.currentTime,.01);else{out.gain.cancelScheduledValues(0);out.gain.value=v}}},
    currentTime:{configurable:true,get:()=>clock?Math.max(clock.pos,Math.min(a.duration,clock.pos+c.currentTime-clock.at)):pos,set(t){pos=Math.max(0,Math.min(t,s?a.duration:1/0));a.ended=false;if(!s)return;a.armed=false;silence();seeking=true;fire('seeking');fill()}}})}

/* ---- which player a song gets ---- */
let joining=setting('join',false);const ordinary=new Set(); // songs that only the ordinary player can play
const joinable=s=>joining&&!drill&&snd.on&&!!window.AudioDecoder&&/\.(flac|mp3|m4a|opus|ogg)$/i.test(s?.f||'')&&!ordinary.has(s.i)&&!HD.source.isCompact?.();
function fitting(a,s){const want=joinable(s);if(!snd.on||want===!!a.flow)return a;for(const e of EVENTS)a[e]=null;a.pause();a.removeAttribute('src');a.load();const b=want?flow():element();A[A.indexOf(a)]=b;wire(b);return b}
/* the ordinary player takes over a song that this one can't play */
function otherwise(a){ordinary.add(a.what.i);const t=a.currentTime,b=attach(a,a.u,a.what,t);b.song=a.song;volume();if(b===A[live]&&want)start(b)}
/* called while a song plays, and when the queue changes: only the song that is really next may be lined up */
function joinNext(){const a=A[live],b=A[1-live];if(!a.flow||!b.flow)return;const n=follows(),e=queue[n];
  if(want&&!fading&&!fadeFor&&repeat!=='one'&&!lastOne()&&e&&n!==pos&&b.u===url(e.s)&&a.duration-a.currentTime<3){if(!b.armed&&b.ready()){b.song=e.s;volume();a.join(b)}}else if(b.armed)b.disarm()}
/* the song that waits is read again in the new way */
HD.setJoin=v=>{joining=v;if(cur&&!fading){const b=A[1-live];b.pause();b.u=tried='';}$('join').checked=v;setSetting('join',v)};$('join').checked=joining;$('join').onchange=()=>HD.setJoin($('join').checked);
