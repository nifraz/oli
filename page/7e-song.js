/* ---- the whole song ---- a while after a song starts, the file is decoded and gone through once, in the background. That gives the
   waveform for the progress bar, the figures in Details, and the picture for "Whole song". They are kept in this browser under the
   song's id, which comes from its sound, so they also fit after the file is renamed or its tags change */
const WAVES=1000,VERSION=2,PICTURES=50,LONGEST=720,BIGGEST=3e8;
/* the axis of the saved pictures: as fine as the transform for the bass, coarser above. It serves every scale it is shown in */
const songAxis=rate=>{const top=Math.min(rate/2,24000),bin=rate/4096,low=256*bin,edges=Float64Array.from({length:1025},(_,i)=>i<=256?i*bin:low+(i-256)*(top-low)/768);return{width:1024,edges,centres:Float64Array.from({length:1024},(_,i)=>(edges[i]+edges[i+1])/2)}};
function SONG_WORKER(){let c,pass=0,at=0,peak,sum,loud,spec,beat,axis,step,next,cols,levels,flux=[],end=4096;const L=new Float32Array(1<<17),R=new Float32Array(1<<17),a=new Float64Array(1024),b=new Float64Array(1024),byte=v=>v<=-127.5?0:v>=0?255:Math.round((v+127.5)*2);
  const wave=(l,r)=>{for(let i=0;i<l.length;){const k=Math.min(c.waves-1,Math.floor((at+i)*c.waves/c.length)),to=k===c.waves-1?l.length:Math.min(l.length,Math.ceil((k+1)*c.length/c.waves)-at);let p=peak[k],s=0;const from=i;for(;i<to;i++){const x=Math.abs(l[i]),y=Math.abs(r[i]);if(x>p)p=x;if(y>p)p=y;s+=x*x+y*y}if(i===from)i++;peak[k]=p;sum[k]+=s}};
  const measure=(l,r)=>{loud.process(l,r);if(end+l.length>L.length){L.copyWithin(0,end-4096,end);R.copyWithin(0,end-4096,end);end=4096}L.set(l,end);R.set(r,end);
    for(;next<=at+l.length;next+=step){spec.compute(L,R,end+next-at,c.mode);spec.project(axis,a,b,false);const o=2048*Math.min(cols-1,Math.floor(Math.max(0,next-2048)*cols/c.length));for(let i=0;i<1024;i++){const u=byte(a[i]),v=byte(b[i]);if(u>levels[o+2*i])levels[o+2*i]=u;if(v>levels[o+2*i+1])levels[o+2*i+1]=v;if(b[i]>a[i])a[i]=b[i];if(a[i]<-80)a[i]=-80}beat.update(a);flux.push(beat.flux)}end+=l.length};
  /* three bytes for each step of the waveform: how strong bass, middle and high are, each next to its own average in this song. Without that, bass would win everywhere */
  const tinted=()=>{const all=new Float64Array(cols*3),mean=[0,0,0];for(let k=0;k<cols;k++){for(let i=0;i<1024;i++){const v=Math.max(levels[k*2048+2*i],levels[k*2048+2*i+1]),f=axis.centres[i];if(v>50)all[3*k+(f<250?0:f<2500?1:2)]+=10**((v/2-127.5)/10)}for(const b of[0,1,2])mean[b]+=all[3*k+b]/cols}
    const least=Math.max(...mean)*1e-4,out=new Uint8Array(3*c.waves);for(let k=0;k<c.waves;k++){const at=3*Math.min(cols-1,Math.floor(k*cols/c.waves)),v=mean.map((m,b)=>all[at+b]/(m+least||1)),top=Math.max(...v);if(top)for(const b of[0,1,2])out[3*k+b]=Math.round(v[b]/top*255)}return out};
  onmessage=({data:m})=>{const began=performance.now();if(m.start){c=m.start;peak=new Float32Array(c.waves);sum=new Float64Array(c.waves);return postMessage({at:0})}
    if(!pass)wave(m.l,m.r);else measure(m.l,m.r);at+=m.l.length;let from=at;
    if(at>=c.length){from=at=0;if(!pass++){const w=new Uint8Array(2*c.waves);for(let k=0;k<c.waves;k++){w[2*k]=Math.min(255,Math.ceil(peak[k]*255));w[2*k+1]=Math.min(255,Math.round(Math.sqrt(sum[k]/2/Math.max(1,c.length/c.waves))*255))}postMessage({wave:w},[w.buffer]);
        loud=DSP.loudness(c.rate,true);axis=c.axis;step=c.rate/50;next=step;spec=DSP.spectrum(c.rate,'fast',step);beat=DSP.features(50);cols=Math.max(1,Math.min(1024,Math.floor(c.length/step)));levels=new Uint8Array(cols*2048)}
      else{const f=loud.read(),r=DSP.range(),x=new Float64Array(1024);for(let k=0;k<cols;k++)for(const s of[0,1]){for(let i=0;i<1024;i++)x[i]=levels[k*2048+2*i+s]/2-127.5;r.observe(x,1)}r.update(1);
        return postMessage({figures:{i:f.i,lra:f.lra,tp:f.tp,overs:f.overs,bpm:DSP.tempo(flux,50),tint:tinted()},picture:{cols,levels,mode:c.mode,ends:[r.floor,r.ceiling]}},[levels.buffer])}}
    /* a rest between two pieces, so that the music and the page come first */
    setTimeout(()=>postMessage({at:from,done:pass?from/c.length:0}),(performance.now()-began)*.5)}}

/* the whole file. Over a network in pieces, and each when the song that plays has enough */
const TAKE=1<<21,allOf=async(file,job)=>{if(!(file instanceof HttpSliceReader)||!file.size)return file.arrayBuffer();const all=new Uint8Array(file.size);
  for(let at=0;at<all.length;at+=TAKE){while(!calm()&&!job.stop)await new Promise(r=>setTimeout(r,300));if(job.stop)throw Error('stopped');all.set(new Uint8Array(await file.slice(at,Math.min(at+TAKE,all.length)).arrayBuffer()),at)}return all.buffer};
const songStore=(name,mode,work)=>new Promise((done,no)=>{const q=indexedDB.open('hdsongs',1);q.onupgradeneeded=()=>{q.result.createObjectStore('figures');q.result.createObjectStore('pictures').createIndex('at','at')};q.onerror=()=>no(q.error);
  q.onsuccess=()=>{const t=q.result.transaction(name,mode);let r;t.oncomplete=()=>{done(r?.result);q.result.close()};t.onabort=t.onerror=()=>{no(t.error);q.result.close()};try{r=work(t.objectStore(name))}catch(e){no(e);q.result.close()}}});
/* rate, channels and length from the head of a FLAC file. Of other files the library knows enough */
const headOf=async(file,s)=>{let p=0;const h=await bytes(file,0,10);if(h[0]===73&&h[1]===68&&h[2]===51)p=10+((h[6]&127)<<21|(h[7]&127)<<14|(h[8]&127)<<7|h[9]&127); // an ID3 tag in front
  const b=new DataView((await bytes(file,p,p+42)).buffer);if(b.byteLength===42&&b.getUint32(0)===0x664c6143){const x=b.getUint32(18),length=(b.getUint8(21)&15)*2**32+b.getUint32(22);if(length)return{rate:x>>>12,channels:(x>>>9&7)+1,length}} // ffmpeg doesn't know the length while it sends a song
  const rate=Math.round((+/([\d.]+)$/.exec(s.q||s.al?.q||'')?.[1]||44.1)*1000);return{rate,channels:2,length:Math.round((s.d||0)*rate)}};

/* pictures are packed before they are kept, which makes them about half as big */
const packed=async(bytes,how)=>new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(how)).arrayBuffer()),measured=k=>!!k&&'tp'in k;

const whole=HD.whole={known:new Map(),job:null,picture:null,wanted:false,count:0,after:5, // seconds of listening before it starts
 
  /* what is known of a song: its figures, or {why: it can't be measured}, or undefined until the browser has looked, or null */
  of(s){if(!s||s.gone)return null;const k=this.known.get(s.i);if(k!==undefined)return k;this.known.set(s.i,null);songStore('figures','readonly',o=>o.get(s.i)).then(r=>{if(r?.v===VERSION&&!measured(this.known.get(s.i)))this.learn(s,r)}).catch(()=>{});return null},
  learn(s,k){this.known.set(s.i,k);if(shownSong===s||shownSong&&HD.versionsOf(shownSong).includes(s))HD.refresh('details');if(cur===s){paintWave(true);volume()}this.show?.()},
  /* the picture of a song: from here, or from the browser's store */
  async find(s){if(this.picture?.i===s.i)return this.picture;const p=await songStore('pictures','readonly',o=>o.get(s.i)).catch(()=>null);if(p?.v!==VERSION)return null;try{p.levels=await packed(p.levels,new DecompressionStream('deflate-raw'))}catch(e){return null}if(cur===s)this.picture=p;return p},
  /* the rows for Details. A tempo in the file's own tags goes before the measured one, which can be twice or half of it */
  rows(s){const k=this.of(s),tempo=['Tempo',s.b?s.b+' beats a minute':k?.bpm?'About '+Math.round(k.bpm)+' beats a minute':''];if(k?.why)return[['Loudness','Not measured: '+k.why],tempo];if(!measured(k))return this.job?.s===s?[['Loudness','Being measured…'],tempo]:[tempo];const n=v=>v.toFixed(1).replace('-','−');
    return[['Loudness',k.i>-70?n(k.i)+' LUFS, range '+n(k.lra)+' LU':'Silent'],['True peak',k.i>-70?(k.tp>0?'+':'')+n(k.tp)+' dB'+(k.overs?', above −1 dB in '+many(k.overs,'place'):''):''],tempo]}};
{let timer,running=Promise.resolve();
  const need=async s=>{const k=whole.of(s);if(k?.why)return false;await songStore('figures','readonly',o=>o.get(s.i)).then(r=>{if(r?.v===VERSION&&!measured(whole.known.get(s.i)))whole.learn(s,r)}).catch(()=>{});if(!whole.known.get(s.i)?.tint)return true;if(!whole.wanted)return false;const p=await whole.find(s);return!p||p.mode!==look_.channels};
  /* waits until the song has played for a while. With the picture on screen it starts sooner */
  const look=()=>{clearTimeout(timer);const s=cur;if(!snd.on||!s||s.gone||!sounding()||whole.job?.s===s)return;timer=setTimeout(async()=>{if(cur!==s||heard<Math.min(whole.after,whole.wanted?1:9)||!calm())return look();if(await need(s)&&cur===s&&!whole.job)whole.job=start(s)},500)};whole.look=look;
  const stop=()=>{const j=whole.job;if(!j)return;j.stop=true;j.ctl.abort();j.worker?.done();j.end?.();whole.job=null};
  const start=s=>{const job={s,done:0,ctl:new AbortController()};const before=running;running=(async()=>{await before;if(job.stop)return;const cannot=why=>{whole.job=null;if(snd.on)whole.learn(s,{why})};if(shownSong===s)HD.refresh('details');
      try{const file=await openSong(s,job.ctl.signal),h=await headOf(file,s);if(h.length/h.rate>LONGEST)return cannot('longer than '+LONGEST/60+' minutes.');if(h.length*h.channels*4>BIGGEST)return cannot('too big to take in at once.');if(job.stop)return;
        let sound;try{whole.count++;sound=await new OfflineAudioContext(1,1,Math.max(8000,h.rate||44100)).decodeAudioData(await allOf(file,job))}catch(e){return job.stop?null:cannot('the browser could not read all of it.')}
        if(job.stop)return;const length=sound.length,PART=1<<16,stereo=sound.numberOfChannels>1,mode=look_.channels,w=job.worker=makeWorker(SONG_WORKER);const old=whole.known.get(s.i);let mine=measured(old)?{...old}:{v:VERSION};
        await new Promise((end,no)=>{job.end=end;w.onerror=e=>no(Error(e.message));w.onmessage=({data:m})=>{if(job.stop)return end();
            if(m.at!=null){job.done=m.done||0;if(whole.wanted)whole.show?.();const n=Math.min(PART,length-m.at),l=new Float32Array(n);sound.copyFromChannel(l,0,m.at);let r=l.slice();if(stereo)sound.copyFromChannel(r,1,m.at);return w.postMessage({l,r},[l.buffer,r.buffer])}
            if(m.wave){mine={...mine,wave:m.wave};return whole.learn(s,mine)}
            const p={...m.picture,i:s.i,v:VERSION,at:Date.now(),rate:sound.sampleRate,seconds:sound.duration};if(cur===s)whole.picture=p;mine={...mine,...m.figures};whole.job=null;whole.learn(s,mine);end();
            songStore('figures','readwrite',o=>o.put(mine,s.i)).catch(()=>{});packed(p.levels,new CompressionStream('deflate-raw')).then(levels=>songStore('pictures','readwrite',o=>{const q=o.put({...p,levels},s.i);o.count().onsuccess=e=>{let over=e.target.result-PICTURES;if(over>0)o.index('at').openKeyCursor().onsuccess=e=>{const c=e.target.result;if(c&&over-->0){o.delete(c.primaryKey);c.continue()}}};return q})).catch(()=>{})};
          w.postMessage({start:{rate:sound.sampleRate,length,waves:WAVES,mode,axis:songAxis(sound.sampleRate)}})})}
      catch(e){if(!job.stop){console.warn(e);cannot('something went wrong.')}}finally{job.worker?.done();if(whole.job===job)whole.job=null}})();return job};
  HD.on('song',s=>{if(whole.job?.s!==s)stop();if(whole.picture?.i!==s.i)whole.picture=null;paintWave(true);look()});HD.on('state',look);HD.on('tools',look)}

/* ---- the waveform in the progress bar ---- drawn behind the slider, which does the work as before. The slider's own line is back when there is no waveform */
let tintOn=setting('tinted',true);HD.setTinted=v=>{tintOn=v;setSetting('tinted',v?undefined:false);paintBarSet();paintWave(true)};
/* bass, middle and high, for the light and the dark page */
const TINTS=[[[205,48,58],[214,150,0],[38,112,214]],[[242,92,92],[240,190,60],[84,158,250]]],isDark=()=>getComputedStyle(document.documentElement).colorScheme.startsWith('dark')||matchMedia('(prefers-color-scheme:dark)').matches&&document.documentElement.dataset.theme!=='light';
/* the colour of the steps from a to b: the three colours, mixed by how strong each part of the sound is. The strongest counts for much more, since in most music they are close together. What is to come is mixed with the grey of the plain waveform */
const tintOf=(t,a,b,three,rest)=>{const v=[0,1,2].map(p=>{let s=0;for(let k=a;k<b;k++)s+=t[3*k+p];return s**5}),sum=v[0]+v[1]+v[2];if(!sum)return null;const mix=[0,1,2].map(i=>Math.sqrt(three.reduce((s,q,p)=>s+q[i]**2*v[p],0)/sum));return'rgb('+mix.map((x,i)=>Math.round(rest?x*.45+rest[i]*.55:x)).join()+')'};
/* into a canvas as big as its box, with the part x_ of it played. Says whether there is a waveform */
function waveInto(c,box,x_,again){const kind=waveKind();if(kind&&skinProg()!=='wave')return skinInto(c,box,cur?x_:0,again);box.style.removeProperty('--in');const k=kind&&cur&&whole.of(cur),w=k?.wave,tint=tintOn&&k?.tint;if(!w)return false;const win=box.ownerDocument.defaultView,r=win.devicePixelRatio,W=Math.round(box.clientWidth*r),H=Math.round(box.clientHeight*r);if(!W||!H)return true;const css=win.getComputedStyle(box),at=x_*W,thick=bar_.thick?2:1,pitch=Math.max(2,Math.round(3*thick*r)),bar=Math.max(1,Math.round(2*thick*r));
  const key=[cur.i,W,H,Math.round(at),css.color,css.backgroundColor,css.borderColor,kind,thick].join();if(!again&&key===c.key)return true;c.key=key;if(c.width!==W||c.height!==H){c.width=W;c.height=H}const x=c.getContext('2d'),n=Math.floor(W/pitch),many=w.length/2;x.clearRect(0,0,W,H);let top=1;for(let i=0;i<w.length;i+=2)if(w[i]>top)top=w[i];
  const dark=isDark(),three=TINTS[dark?1:0],grey=dark?[62,76,86]:[188,199,206];
  for(const[from,to,colour,rest]of[[0,at,css.color],[at,W,css.borderColor,grey]]){x.save();x.beginPath();x.rect(from,0,to-from,H);x.clip();x.fillStyle=colour;for(let i=0;i<n;i++){let p=0,s=0;const a=Math.floor(i*many/n),b=Math.max(a+1,Math.floor((i+1)*many/n));for(let k=a;k<b;k++){p=Math.max(p,w[2*k]);s=Math.max(s,w[2*k+1])}x.fillStyle=tint&&tintOf(tint,a,b,three,rest)||colour;
      for(const[v,see]of[[p,.45],[s,1]]){const h=Math.max(r,v/top*(H-2*r));x.globalAlpha=see;x.fillRect(i*pitch,kind==='stand'?H-h:(H-h)/2,bar,h)}}x.restore()}return true}
function paintWave(again){placeTimes();const box=$('line'),on=!!(waveKind()&&!barAt.thin&&(cur&&whole.of(cur)?.wave||skinProg()!=='wave'));box.classList.toggle('on',on);if(on)waveInto($('wave'),box,$('seek').value/1000,again);if(again){mini?.wave(true);if($('msheet').open)paintMwave(true)}}
new ResizeObserver(()=>paintWave()).observe($('line'));
