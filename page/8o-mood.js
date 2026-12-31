/* ---- calm or lively ---- 40 seconds of a song, from one minute in, tell how much happens in it ("rush": how much the spectrum grows from one moment to the next) and how bright it sounds. "mood" holds both for each song.
   What counts as calm depends on your music: it is the lowest third of what was measured */
const EXCERPT=40,MOODRATE=11025,MOODS=['Calm','In between','Lively'];let moods=HD.store.get('mood',{}),moodRanks=null;
function MOOD_WORKER(){const f=DSP.fft(1024),w=Float64Array.from({length:1024},(_,i)=>.5-.5*Math.cos(2*Math.PI*i/1023));
  onmessage=({data:x})=>{const n=Math.floor((x.length-1024)/256),K=513,F=new Float32Array(Math.max(0,n)*K);let sum=0,p=0,pf=0;for(let t=0;t<n;t++){for(let i=0;i<1024;i++){const k=f.at[i];f.re[k]=x[t*256+i]*w[i];f.im[k]=0}f.run();for(let k=0;k<K;k++){const m=Math.hypot(f.re[k],f.im[k]);F[t*K+k]=m;sum+=m;p+=m*m;pf+=m*m*k}}
    const mean=sum/F.length;if(n<400||!(mean>1e-7))return postMessage(null);for(let i=0;i<F.length;i++)F[i]=Math.log1p(100*F[i]/mean);let up=0;for(let i=K;i<F.length;i++){const d=F[i]-F[i-K];if(d>0)up+=d}
    postMessage([Math.round(up/(F.length-K)*1e4),Math.round(pf/p*11025/1024)])}}
/* where the sound ends: [the last frequency with something in it in steps of 100 Hz], or 0 when it does not end like cut off. A FLAC file made from an MP3 has nothing above 16 kHz or so, where a disc goes to 20 and more.
   "tops" holds it for each song. An old recording that only gets softer towards the top is not cut off */
const TOPSECS=8,CUTLINE=170;let soundEnds=HD.store.get('tops',{});
function TOP_WORKER(){const N=4096,f=DSP.fft(N),w=Float64Array.from({length:N},(_,i)=>.5-.5*Math.cos(2*Math.PI*i/(N-1)));
  onmessage=({data:{x,rate}})=>{const n=Math.floor((x.length-N)/N),K=N/2,sum=new Float64Array(K);if(n<20)return postMessage(null);for(let t=0;t<n;t++){for(let i=0;i<N;i++){const k=f.at[i];f.re[k]=x[t*N+i]*w[i];f.im[k]=0}f.run();for(let k=0;k<K;k++)sum[k]+=f.re[k]*f.re[k]+f.im[k]*f.im[k]}
    /* dB of each 200 Hz. The least that 16 bits can say is near -125 here */
    const wide=200,of=N/rate*wide,bands=[];for(let b=0;(b+1)*of<=K&&b*wide<22000;b++){let s=0,c=0;for(let k=Math.floor(b*of);k<(b+1)*of;k++){s+=sum[k];c++}bands.push(10*Math.log10(s/c/n/(N*N/16)+1e-15))}
    let loud=-150;for(const v of bands)loud=Math.max(loud,v);if(loud<-70)return postMessage(null);let top=bands.length-1;while(top>0&&bands[top]<-112)top--;
    const mean=(a,b)=>{let s=0,c=0;for(let i=Math.max(0,a);i<Math.min(bands.length,b);i++){s+=bands[i];c++}return c?s/c:0},cliff=mean(top-5,top-1)-mean(top+3,top+7);if(top<bands.length-5&&cliff>12)return postMessage((top+1)*2);
    /* a loud song is clipped, which leaves something above the edge. The edge is then a steep fall that nothing follows */
    let at=0,fall=0;for(let b=20;b<bands.length-8;b++){const d=mean(b-3,b+1)-mean(b+3,b+7);if(d>fall){fall=d;at=b}}postMessage(fall>22&&mean(at+3,bands.length)<bands[at-1]-20?(at+2)*2:0)}}
const endOf_=s=>soundEnds[s.i]||0,cutShort=()=>HD.songs.filter(s=>{const t=endOf_(s);return t>0&&t<=CUTLINE}).sort(inOrder);
watchers.push(k=>{if(k!=='tops')return;soundEnds=HD.store.get('tops',{});seen=null;HD.refresh('details');paintMood()});

/* places from 0 to 1 among all songs that are measured */
const ranksOf=()=>moodRanks??=(()=>{const ids=Object.keys(moods).filter(i=>HD.byId.has(i)),m=new Map(),n=Math.max(1,ids.length-1);for(const at of[0,1])[...ids].sort((p,q)=>moods[p][at]-moods[q][at]).forEach((i,k)=>{const r=m.get(i)||[];r[at]=k/n;m.set(i,r)});return m})();
const rushOf=s=>ranksOf().get(s.i)?.[0],moodOf=s=>{const r=rushOf(s);return r==null?'Not measured':MOODS[Math.min(2,Math.floor(r*3))]};
watchers.push(k=>{if(k!=='mood')return;moods=HD.store.get('mood',{});moodRanks=null;delete groupCache.mood;asked_={};if(uses('mood')){seen=null;HD.refresh('songs','albums')}HD.refresh('filter');paintMood()});

/* the excerpt as the sound of one channel. A FLAC file can be entered at any frame, so only that part is read */
async function excerptOf(s,long_=EXCERPT,own=false){const file=await openSong(s),h=await openFlac(file),secs=h.total/h.rate||s.d,from=Math.max(0,Math.min(60,secs-long_-5)),per=(file.size-h.start)/secs,b=await bytes(file,h.start+Math.floor(from*per),h.start+Math.ceil((from+long_+2)*per)),rate_=own?h.rate:MOODRATE;let i=0;
  for(;i+16<b.length;i++){const f=b[i]===255&&frameAt(b,i);if(!f)continue;let j=i+f.len;for(;j+16<b.length;j++){const g=b[j]===255&&frameAt(b,j);if(g&&startOf(h,g)===startOf(h,f)+f.size)break}if(j+16<b.length)break}if(i+16>=b.length)throw Error('no frame');
  const head=h.config.description.slice();head[21]&=240;head.fill(0,22,42); // how long it is and its checksum no longer hold
  const x=await new OfflineAudioContext(1,1,rate_).decodeAudioData(await new Blob([head,b.subarray(i)]).arrayBuffer()),n=Math.min(x.length,long_*rate_),out=new Float32Array(n),one=new Float32Array(n);for(let c=0;c<x.numberOfChannels;c++){x.copyFromChannel(one,c);for(let k=0;k<n;k++)out[k]+=one[k]/x.numberOfChannels}return own?{x:out,rate:rate_}:out}
const isMeasured=s=>!!moods[s.i]&&s.i in soundEnds,answerOf=(w,x,give)=>new Promise((done,no)=>{w.onmessage=e=>done(e.data);w.onerror=no;w.postMessage(x,give)});
HD.soundEnd=async(s,w)=>{const own=w||makeWorker(TOP_WORKER);try{const e=await excerptOf(s,TOPSECS,true);return await answerOf(own,e,[e.x.buffer])||0}finally{if(!w)own.done()}};
const canMeasure=()=>HD.songs.filter(s=>!s.al.under&&/\.flac$/i.test(s.f)&&s.d>=30);
/* the songs come by chance, so that the thirds fit your whole library from the start */
const scanMood=HD.moodScan={on:false,done:0,left:0,per:0,failed:0,
  async start(most=1/0){if(scanMood.on)return;if(!snd.on&&!await snd.ask())return;const skipped_=scanMood.bad??=new Set(),todo=mixed(canMeasure().filter(s=>!isMeasured(s)&&!skipped_.has(s.i))).slice(0,most);if(!todo.length)return paintMood();
    Object.assign(scanMood,{on:true,done:0,left:todo.length,failed:0});const mine=scanMood.turn={},found={},ends={},began=performance.now();let saved=began,row=0;paintMood();
    const save=()=>{for(const[name,o]of[['tops',ends],['mood',found]]){if(!Object.keys(o).length)continue;const f={...o};for(const k in f)delete o[k];HD.store.change(name,m=>({...m,...f}),{})}saved=performance.now()};scanMood.save=save;
    const one=async()=>{const w=makeWorker(MOOD_WORKER),w2=makeWorker(TOP_WORKER);try{while(scanMood.turn===mine&&todo.length){const s=todo.pop();try{if(!(s.i in soundEnds))ends[s.i]=await HD.soundEnd(s,w2);if(!moods[s.i]){const x=await excerptOf(s),r=await answerOf(w,x,[x.buffer]);if(r)found[s.i]=r;else skipped_.add(s.i)}row=0}
          catch(e){if(e.name==='NotAllowedError'||!snd.on||(++row>4||e.name==='NotFoundError')&&await HD.driveGone()){if(scanMood.turn===mine){scanMood.stop();HD.say('Measuring stopped, because the music folder can’t be read now. What was measured is kept.')}return}scanMood.failed++;skipped_.add(s.i)}
          scanMood.done++;scanMood.left=todo.length;scanMood.per=(performance.now()-began)/scanMood.done/1000;if(performance.now()-saved>20000)save();else if(scanMood.done%5===0)paintMood();
          /* the music comes first */
          if(sounding())await new Promise(r=>setTimeout(r,300))}}finally{w.done();w2.done()}};
    await Promise.all([one(),one()]);if(scanMood.turn===mine){scanMood.on=false;save();paintMood();HD.say('Measured '+many(scanMood.done,'song')+'.')}},
  stop(){if(!scanMood.on)return;scanMood.on=false;scanMood.turn=null;scanMood.save();paintMood()}};
addEventListener('pagehide',()=>scanMood.on&&scanMood.save());HD.on('tools',()=>{if(!snd.on)scanMood.stop();paintMood()});
const paintMood=()=>{const all=canMeasure().length,had=canMeasure().filter(isMeasured).length,h=scanMood.left*scanMood.per/60;for(const box of document.querySelectorAll('.moodbox')){box.querySelector('.txt').textContent=(had?count(had)+' of '+many(all,'song')+' measured. ':'Oli listens to '+EXCERPT+' seconds of each song. ')+(scanMood.on?scanMood.done<10?'Measuring…':'Measuring, about '+(h<90?many(Math.max(1,Math.round(h)),'minute'):(h/60).toFixed(1)+' hours')+' left.':all&&had>=all?'All done.':'Start and stop when you like: it goes on where it was, while Oli is open.');
    const b=box.querySelector('button');b.textContent=scanMood.on?'Stop':had?'Go on':'Start';b.hidden=!!all&&had>=all;b.onclick=()=>scanMood.on?scanMood.stop():scanMood.start()}if($('mood').open)drawMood()};

/* ---- the map ---- calm on the left, lively on the right, bright at the top. A click plays the song and then those nearest to it */
let moodDots=[],moodOn=null;const moodDialog=$('mood'),moodPlot=moodDialog.querySelector('canvas'),moodTip=moodDialog.querySelector('.tip');
const drawMood=()=>{const W=moodPlot.clientWidth,H=moodPlot.clientHeight,r=devicePixelRatio,x=moodPlot.getContext('2d'),R=ranksOf();moodPlot.width=W*r;moodPlot.height=H*r;x.scale(r,r);const css=getComputedStyle(moodPlot);moodDots=[...R].map(([i,[a,b]])=>[8+a*(W-16),H-8-b*(H-16),HD.byId.get(i)]).filter(d=>!d[2].al.under);
    moodDialog.querySelector('.have').hidden=!moodDots.length;const size=moodDots.length>4000?1.3:moodDots.length>800?2:3.5;x.fillStyle=css.borderColor;for(const f of[1/3,2/3])x.fillRect(8+f*(W-16),0,1,H);x.fillStyle=css.color;x.globalAlpha=moodDots.length>4000?.6:.8;for(const[p,q]of moodDots){x.beginPath();x.arc(p,q,size,0,7);x.fill()}x.globalAlpha=1;
    const d=moodDots.find(d=>d[2]===(moodOn||cur));if(d){x.fillStyle=css.backgroundColor;x.strokeStyle=css.color;x.lineWidth=2;x.beginPath();x.arc(d[0],d[1],6,0,7);x.fill();x.stroke()}},
  nearest=(x,y)=>{let best=null,far=24**2;for(const d of moodDots){const q=(d[0]-x)**2+(d[1]-y)**2;if(q<far){far=q;best=d}}return best};
moodPlot.onpointermove=e=>{const d=nearest(e.offsetX,e.offsetY),s=d?.[2]||null;moodTip.hidden=!s;if(s!==moodOn){moodOn=s;drawMood()}if(!s)return;moodTip.textContent=s.t+' · '+s.al.t;moodTip.style.left=Math.max(0,Math.min(moodPlot.clientWidth-moodTip.offsetWidth,d[0]-moodTip.offsetWidth/2))+'px';moodTip.style.top=(d[1]>40?d[1]-34:d[1]+12)+'px'};
moodPlot.onpointerleave=()=>{moodOn=null;moodTip.hidden=true;drawMood()};
HD.moodMix=s=>{const R=ranksOf(),a=R.get(s.i),ok=speaks([s]),had=new Set([bare(s.t)]),near=choice().all.filter(q=>q!==s&&R.has(q.i)&&ok(q)).map(q=>{const b=R.get(q.i);return[Math.hypot(a[0]-b[0],(a[1]-b[1])*.6)/chanceOf(q),q]}).sort((p,q)=>p[0]-q[0]),out=[];for(const[,q]of near){const t=bare(q.t);if(had.has(t))continue;had.add(t);out.push({s:q});if(out.length===30)break}lineUp([{s},...spread(out,[{s}])]);HD.say('Songs with the mood of '+s.t+'.')};
moodPlot.onclick=e=>{const d=nearest(e.offsetX,e.offsetY);if(d){HD.moodMix(d[2]);drawMood()}};
HD.playMood=m=>{const l=choice().all.filter(s=>moodOf(s)===m),lang=cur?.al?speaks([cur]):()=>true,ss=l.filter(lang).length>=20?l.filter(lang):l;if(!ss.length)return HD.say('No songs are measured yet.');setMode('songs');HD.play(ss,Math.floor(Math.random()*ss.length));HD.say(m+' songs.')};
{const r=moodDialog.querySelector('.plays');for(const m of MOODS)el('button',m,r,'btn').onclick=()=>{moodDialog.close();HD.playMood(m)}}
HD.openMood=()=>{moodOn=null;moodDialog.showModal();paintMood()};new ResizeObserver(()=>moodDialog.open&&drawMood()).observe(moodPlot);
