/* ---- the sound as it plays ---- a worklet hands what you hear to a worker, the worker makes one column of levels for each step
   of sound time, and the page draws them. A busy page is late with the picture and never with the sound. When the computer is so
   busy that the worker falls behind, it repeats columns until it has caught up */
const TAP=`registerProcessor('oli-tap',class extends AudioWorkletProcessor{constructor(){super();this.n=0;this.at=0;this.port.onmessage=e=>this.out=e.data;this.fresh()}
fresh(){this.b=new Float32Array(1024)}
process([i]){const l=i[0]||(this.none??=new Float32Array(128)),r=i[1]||l;if(!this.out)return true;if(!this.n)this.at=currentTime;this.b.set(l,this.n);this.b.set(r,512+this.n);this.n+=l.length;if(this.n>=512){this.out.postMessage({t:this.at,b:this.b},[this.b.buffer]);this.fresh();this.n=0}return true}})`;
function LIVE_WORKER(){
  const ROWS=1024,SIZE=1<<17,KEEP=16384,L=new Float32Array(SIZE),R=new Float32Array(SIZE);let end=KEEP,c=null,spec,map,range,beat,meter,step=0,next=0,since=0,due=-1,busy=0,made=0,lost=0,told=0,skipped=0,low=[1/0,1/0],turn=0,born=0;const a=new Float64Array(ROWS),b=new Float64Array(ROWS),tilted=new Float64Array(ROWS);let tilt;
  const lean=v=>{for(let i=0;i<ROWS;i++)tilted[i]=v[i]<=-127.5?v[i]:v[i]+tilt[i];return tilted};
  /* how many seconds the work is behind the sound. The least delay of the last 10 to 20 seconds counts as none */
  const late=(t,now)=>{const d=now/1000-t;if(now>turn){low=[1/0,low[0]];turn=now+1e4}low[0]=Math.min(low[0],d);return d-Math.min(...low)};
  const hear=({t,b:d})=>{if(!c?.run){due=-1;low=[1/0,1/0];return}const from=performance.now(),n=d.length/2,l=d.subarray(0,n),r=d.subarray(n);if(due>=0&&Math.abs(t-due)>.5/c.rate)lost+=Math.round((t-due)*c.rate);due=t+n/c.rate;
    if(end+n>SIZE){L.copyWithin(0,end-KEEP,end);R.copyWithin(0,end-KEEP,end);end=KEEP}L.set(l,end);R.set(r,end);meter?.process(l,r);const slow=late(t,from)>.7;
    const cols=[];if(c.picture||c.beat)while(next<=since+n){const at=end+next-since;if(slow)skipped++;else{spec.compute(L,R,at,c.mode);spec.project(map,a,b,false)}if(c.beat)beat.update(a);if(c.picture){/* when sound begins, the levels go where they belong at once, and from then on slowly */if(!born&&!a.some(v=>v>-90)&&!b.some(v=>v>-90)||born++<c.speed*.2)range.reset();range.observe(lean(a),.94);range.observe(lean(b),1);range.update(step/c.rate*(born<c.speed*1.5?10:1));cols.push(pack(t+(next-since)/c.rate))}made++;next+=step}
    since+=n;end+=n;if(since>1e9){since-=1e9;next-=1e9}
    const out={gen:c.gen,n:cols.length};let give=[];if(cols.length){out.t=cols.map(x=>x[0]);out.ends=new Float32Array(cols.flatMap(x=>x[1]));out.levels=new Uint8Array(cols.length*ROWS*2);cols.forEach((x,i)=>out.levels.set(x[2],i*ROWS*2));give.push(out.levels.buffer,out.ends.buffer)}
    if(c.beat)out.beat=[beat.pulse,beat.bpm,beat.centroid];if(c.meters){out.sound=d;give.push(d.buffer);if((told+=n)>c.rate/15){told=0;out.meters=meter.read()}}
    busy+=performance.now()-from;out.work=[busy,made,lost,skipped];if(cols.length||c.beat||c.meters)postMessage(out,give)};
  const byte=v=>v<=-127.5?0:v>=0?255:Math.round((v+127.5)*2),pack=t=>{const o=new Uint8Array(ROWS*2);for(let i=0;i<ROWS;i++){o[2*i]=byte(a[i]);o[2*i+1]=byte(b[i])}return[t,c.levels?[-c.levels,0]:[range.floor,range.ceiling],o]};
  onmessage=({data:m})=>{if(m.port){m.port.onmessage=e=>hear(e.data);return}const old=c;c={...c,...m};
    if(!old||['gen','rate'].some(k=>old[k]!==c[k])){step=c.rate/c.speed;spec=DSP.spectrum(c.rate,c.detail==='fast'&&c.scale!=='linear'?'smooth':c.detail,step);map=DSP.map(c.scale,ROWS,c.fmin,Math.min(c.fmax,c.rate/2));tilt=DSP.tilt(map,c.tilt);range=DSP.range();born=0;beat=DSP.features(c.speed);next=since+step;L.fill(0);R.fill(0)}
    if(c.meters&&!meter)meter=DSP.loudness(c.rate);if(!c.meters)meter=null}}

/* what the view looks like at first */
const LOOKS={view:'split',colours:'Turbo',contrast:1,swap:false,scale:'linear',low:0,top:22050,levels:0,tilt:3,curve:'bars',share:28,thick:1,channels:'lr',mirror:true,speed:120,detail:'fast',fall:80,peaks:false,average:false,labels:true,axis:'both',lines:1,names:true,harmonics:true,glow:true,backdrop:false};
const MINUTES=5,choices={view:{split:'Curve and history',history:'History only',curve:'Curve only',fall:'Waterfall',land:'Mountains',piano:'Piano',wheel:'Note wheel'},colours:Object.fromEntries(DSP.PALETTES.map(n=>[n,{NostalgiaRed:'Nostalgia Red',Phosphor:'Phosphor Green'}[n]||n])),contrast:{.7:'Soft',1:'Normal',1.5:'Strong',2.2:'Only the loudest'},scale:{linear:'Straight, in Hz',log:'Octaves, in Hz',note:'Notes'},low:{0:'As low as it goes',50:'From 50 Hz',100:'From 100 Hz',200:'From 200 Hz',500:'From 500 Hz'},top:{22050:'All, up to 22 kHz',16000:'Up to 16 kHz',8000:'Up to 8 kHz',4000:'Up to 4 kHz',2000:'Up to 2 kHz'},
  levels:{0:'Follow the music',60:'Loudest 60 dB',90:'Loudest 90 dB',120:'Loudest 120 dB'},tilt:{0:'As it is',1.5:'Treble +1.5 dB an octave',3:'Treble +3 dB an octave',4.5:'Treble +4.5 dB an octave'},curve:{bars:'Bars',lamps:'Small lamps',line:'Line'},share:{18:'Narrow',28:'Normal',42:'Wide'},thick:{.5:'Thin',1:'Normal',2:'Thick'},channels:{lr:'Left and right',ms:'Middle and sides',mix:'Both mixed'},speed:{30:'Very slow',60:'Slow',120:'Normal',240:'Fast'},detail:{fast:'Fast',balanced:'Finer bass, slower'},fall:{30:'Fast',80:'Normal',200:'Slow',500:'Very slow'},lines:{0:'None',1:'Faint',2:'Clear'},axis:{both:'In the middle and at the edges',middle:'In the middle',edges:'At the edges'}};
/* the settings by name, in groups */
const LOOKNAMES={Picture:{view:'View',channels:'Channels',share:'Size of the curve',mirror:'Mirror left and right'},Colours:{colours:'Colours',contrast:'Contrast',swap:'Colours the other way round',glow:'Glow',backdrop:'Light on the beat behind it'},
  Sound:{scale:'Frequency scale',low:'Lowest frequency',top:'Highest frequency',levels:'Levels',tilt:'Balance',detail:'Detail'},Curve:{curve:'Curve',fall:'Curve falls',thick:'Lines',peaks:'Peak line',average:'Average line'},
  Reading:{speed:'Scrolling',lines:'Grid',labels:'Scales and labels',axis:'Frequencies',names:'Names of the loudest tones',harmonics:'Harmonics of the frequency you point at'}};
/* ready-made looks: what differs from how it is at first */
const READYLOOKS={'As at first':{},Twilight:{colours:'Twilight',scale:'log',curve:'line'},Studio:{view:'curve',colours:'Ice',scale:'log',curve:'line',tilt:4.5,peaks:true,average:true,fall:200,lines:2,glow:false},Waterfall:{view:'fall',colours:'Magma',scale:'log',curve:'line'},'Mountain range':{view:'land',colours:'Viridis',scale:'log',contrast:1.5},
  'Night piano':{view:'piano',colours:'Inferno',contrast:1.5},'Note wheel':{view:'wheel',colours:'Viridis'},'On paper':{colours:'Grey',swap:true,scale:'log',curve:'line',glow:false,contrast:1.5},'Old terminal':{view:'history',colours:'Phosphor',scale:'log',channels:'mix',lines:2},Embers:{view:'land',colours:'Ember',scale:'log',channels:'mix',speed:60,contrast:1.5}};
const goodLooks=x=>{const o={...LOOKS};if(x&&typeof x==='object')for(const k in LOOKS)if(typeof LOOKS[k]==='boolean'?typeof x[k]==='boolean':Object.hasOwn(choices[k],x[k]))o[k]=x[k];return o};
let look_=goodLooks(setting('live'));
/* the 256 colours of a look. With more contrast, more of them go to what is loud */
const coloursOf=l=>{const c=DSP.lut(l.colours),o=new Uint8Array(1024);for(let i=0;i<256;i++){const t=(i/255)**l.contrast,k=4*Math.round(255*(l.swap?1-t:t));o.set(c.subarray(k,k+4),4*i)}return o};
const less=matchMedia('(prefers-reduced-motion:reduce)');

/* ---- the engine ---- shared by the live view and the meters. It works only while one of them is on screen */
const tap={users:{},gen:0,joined:false,node:null,worker:null,work:[0,0,0,0],beat:[0,0,.5],listeners:[],troubles:[],
  want(who,yes){const had=this.users[who];this.users[who]=yes;if(yes!==had)this.tune()},
  async open(){const c=this.context=snd.context;let u=URL.createObjectURL(new Blob([TAP],{type:'text/javascript'}));try{await c.audioWorklet.addModule(u)}catch(e){await c.audioWorklet.addModule('data:text/javascript,'+encodeURIComponent(TAP))}finally{URL.revokeObjectURL(u)}const n=new AudioWorkletNode(c,'oli-tap',{numberOfInputs:1,numberOfOutputs:0,channelCount:2,channelCountMode:'explicit'}),w=makeWorker(LIVE_WORKER),{port1,port2}=new MessageChannel();
    if(c!==snd.context){w.done();return}n.port.postMessage(port1,[port1]);w.postMessage({port:port2},[port2]);w.onmessage=e=>this.hear(e.data);w.onerror=e=>console.warn('live view: '+e.message);this.node=n;this.worker=w},
  /* tells the worker what is needed. A new "gen" starts the history again */
  tune(again){if(!snd.on)return;if(this.context&&this.context!==snd.context)this.leave();if(this.failed)return;const{picture,meters}=this.users,on=!!(picture||meters);if(on&&!this.worker){this.opening??=this.open().then(()=>this.tune(),e=>{this.failed=true;this.troubles.forEach(f=>f(e))});return}if(!this.worker)return;
    if(again)this.gen++;if(on!==this.joined){this.joined=on;on?snd.analyser.connect(this.node):snd.analyser.disconnect(this.node)}
    const l=look_,axis=axisLive(snd.context.sampleRate),piano=byKeys(l);this.worker.postMessage({gen:this.gen,rate:snd.context.sampleRate,run:on&&sounding(),picture:!!picture,meters:!!meters,beat:!!picture&&l.backdrop,mode:l.channels,speed:+l.speed,detail:piano?'balanced':l.detail,scale:axis.scale,fmin:axis.fmin,fmax:axis.fmax,levels:+l.levels,tilt:+l.tilt})},
  /* the sound tools were off for a while, and what they work with is new */
  leave(){this.worker?.done();this.worker=this.node=this.context=this.opening=null;this.joined=this.failed=false;this.gen++},
  hear(m){this.work=m.work;if(m.beat)this.beat=m.beat;for(const f of this.listeners)f(m)}};
HD.on('state',()=>tap.tune());HD.on('tools',()=>tap.tune());
/* the moment you hear now. Sound leaves the page a little before it reaches the speakers */
const heardAt=()=>{const c=snd.context;return c.currentTime-Math.max(c.outputLatency||0,.035)};

/* ---- words and lines that the live view and "Whole song" share ---- */
const hertz=f=>f>=1000?(f/1000).toFixed(f%1000?1:0)+'k':String(Math.round(f));
/* the axis in use, and lines for its frequencies: as many as there is room for */
const axisNow=rate=>{const l=look_;return DSP.map(l.scale,ROWS,Math.max(+l.low,l.scale==='linear'?0:l.scale==='note'?27.5:20),Math.min(+l.top,rate/2))};
/* the piano and the note wheel have the 88 keys, whatever the settings say */
const byKeys=l=>l.view==='piano'||l.view==='wheel';
const KEYS=[21,108],live_keyAt=n=>440*2**((n-69)/12),axisLive=rate=>byKeys(look_)?DSP.map('note',ROWS,live_keyAt(KEYS[0]-.5),live_keyAt(KEYS[1]+.5)):axisNow(rate);
const axisLines=(m,tall,R,far=30*R)=>{const o=[],at=f=>tall*(1-m.at(f));if(m.scale==='linear'){const s=[100,200,500,1000,2000,5000].find(s=>tall*s/m.fmax>=far)||5000;for(let f=Math.ceil(m.fmin/s)*s;f<=m.fmax;f+=s)o.push([at(f),hertz(f),f])}
  else if(m.scale==='note')for(let n=1;n<11;n++){const f=440*2**(n-4.75);if(f>=m.fmin&&f<m.fmax)o.push([at(f),'C'+n,f])}
  else for(let d=10;d<1e5;d*=10)for(const k of[1,2,5])if(d*k>=m.fmin&&d*k<=m.fmax)o.push([at(d*k),hertz(d*k),d*k]);return o};
const label=(x,R,t,a,b,align='left',c='#dfe7ecd0',edge='#000a')=>{x.textAlign=align;x.lineWidth=3*R;x.strokeStyle=edge;x.strokeText(t,a,b);x.fillStyle=c;x.fillText(t,a,b)};
const SIDES={lr:['L','R'],ms:['Middle','Sides'],mix:['','']};
/* a frequency, its note, and both levels, in words */
const inWords=(f,v,mode)=>{const n=DSP.note(f),say=v=>v<=-127?'silent':Math.round(v)+' dB',[p,q]=SIDES[mode],cents=n&&Math.round(n[1]);return[Math.round(f).toLocaleString('en')+' Hz'+(n&&f>=20?'   '+n[0]+(cents?' '+(cents>0?'+':'−')+Math.abs(cents)+' cents':''):''),v?(mode==='mix'?say(v[0]):p+' '+say(v[0])+'   '+q+' '+say(v[1])):'']};
const placeTip=(tip,box,at,text)=>{tip.textContent=text;tip.hidden=false;const w=tip.offsetWidth,h=tip.offsetHeight,a=at.x+14,b=at.y+16;tip.style.left=(a+w>box.clientWidth?at.x-w-12:a)+'px';tip.style.top=(b+h>box.clientHeight?at.y-h-10:b)+'px'};

/* ---- the notes of a song ---- its key is found from how long each of the twelve notes sounded, next to what is usual in major and minor (Krumhansl and Kessler).
   Sa is what you say it is: "tonic" keeps it for each song, {song: 0 for C to 11 for B} */
const TWELVE=['C','C♯','D','D♯','E','F','F♯','G','G♯','A','A♯','B'],SWARAS=['S','R₁','R₂','G₂','G₃','M₁','M₂','P','D₁','D₂','N₂','N₃'],MODES=[[6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88],[6.33,2.68,3.52,5.38,2.6,3.53,2.54,4.75,3.98,2.69,3.34,3.17]];
/* {at: the note it rests on, minor}, or null when nothing fits well */
HD.keyOf=heard=>{const mid=a=>a.reduce((p,q)=>p+q,0)/12,h=mid(heard),all=[];for(let at=0;at<12;at++)MODES.forEach((m,minor)=>{const u=mid(m);let xy=0,xx=0,yy=0;for(let i=0;i<12;i++){const x=heard[(at+i)%12]-h,y=m[i]-u;xy+=x*y;xx+=x*x;yy+=y*y}all.push({at,minor:!!minor,fit:xx?xy/Math.sqrt(xx*yy):0})});
  const[a]=all.sort((p,q)=>q.fit-p.fit);return a.fit>=.6?{at:a.at,minor:a.minor}:null};
const keyWords=k=>TWELVE[k.at]+(k.minor?' minor':' major');HD.setTonic=(s,n)=>HD.store.change('tonic',t=>{const o={...t};if(n===null)delete o[s.i];else o[s.i]=(n+12)%12;return o},{});
const tonicOf=s=>{const n=HD.store.get('tonic',{})[s?.i];return Number.isInteger(n)&&n>=0&&n<12?n:null};

/* ---- the view ---- */
const view=HD.live={get look(){return{...look_}},shown:false,head:0,parked:null,frozen:false,zoom:1,held:null,frames:0};
const span_=()=>MINUTES*60*look_.speed;
{let root,box,canvas,over,x,pic=null,going=0,then=0,still=0,W=0,H=0,R=1,plan=null,pointer=null,dirty=true,read=0,told='',cut=[],stamp=0,phase=0,wasPulse=0,coverOf=null,idle,lean=new Float64Array(ROWS);
  const now=[new Float32Array(ROWS),new Float32Array(ROWS)],peak=[new Float32Array(ROWS),new Float32Array(ROWS)],mean=[new Float32Array(ROWS),new Float32Array(ROWS)],bars=new Float32Array(ROWS*8);let ends=[-100,-10],done=0;
  /* the last columns are kept here too, for the bars, and where in which song each column was */
  const RECENT=512,recent=new Uint8Array(RECENT*ROWS*2),recentEnds=new Float32Array(RECENT*2);let count=0,times=0,place=new Float32Array(1),songs=[null],which=new Uint16Array(1);
  let colours=coloursOf(look_),paper=false;const paintColours=()=>{colours=coloursOf(look_);paper=colours[0]+colours[1]+colours[2]>380;pic.colours(colours)};
  const clear=()=>{count=done=0;view.head=0;view.parked=null;view.frozen=false;view.held=null;cut=[];songs=[];place=new Float32Array(span_()+PIECE);which=new Uint16Array(place.length);for(const s of[now,peak,mean])for(const q of s)q.fill(-140);tones=[[],[],[]];before=[[],[],[]];if(pic){pic.forget(1/0);paintColours()}dirty=true};
  tap.listeners.push(m=>{if(!m.n||m.gen!==tap.gen||!pic||!view.shown)return;pic.put(count,m.n,m.levels,m.ends);const a=A[live],c=snd.context.currentTime;
    for(let i=0;i<m.n;i++){const n=count+i,k=n%RECENT;recent.set(m.levels.subarray(i*ROWS*2,(i+1)*ROWS*2),k*ROWS*2);recentEnds.set(m.ends.subarray(i*2,i*2+2),k*2);
      if(songs.at(-1)!==cur){if(songs.length)cut.push(n);songs.push(cur);if(songs.length>65000)songs=songs.slice(-1)}place[n%place.length]=Math.max(0,a.currentTime-(c-m.t[i]));which[n%place.length]=songs.length-1}
    count+=m.n;times=m.t.at(-1);pic.forget(count-span_());cut=cut.filter(n=>n>count-span_());run()});

  /* where everything goes, in pixels of the canvas */
  const arrange=()=>{R=devicePixelRatio;const wide=Math.round(box.clientWidth*R),high=Math.round(box.clientHeight*R);if(!wide||!high)return null;if(wide!==W||high!==H||!plan){W=canvas.width=over.width=wide;H=canvas.height=over.height=high;dirty=true}
    const l=look_,v=l.view,axis=axisLive(snd.context.sampleRate),gutter=l.labels?Math.round(34*R):0,g=gutter,foot=l.labels&&!byKeys(l)?Math.round(17*R):0,h=H-foot,panes=[],curves=[];const small=W/R<520;let one=l.channels==='mix'||W/R<240,land=null,keys=null,wheel=null,mid=null,bare=false,tall=h;
    /* one picture for both channels shows the louder of them */
    const both=l.channels==='lr'?2:0;
    if(v==='land')land={x:0,y:0,w:W,h,two:!one&&l.mirror};
    else if(v==='wheel'){one=bare=true;wheel={x:W/2,y:H/2,r:Math.max(20*R,Math.min(W,H)/2-Math.min(34*R,Math.min(W,H)*.12))}}
    else if(v==='piano'){one=true;const k=Math.round(Math.min(h*.24,110*R));keys={x:g,y:h-k,w:W-g,h:k};panes.push({x:g,y:0,w:W-g,h:h-k,side:both,turned:true,left:false});tall=W-g}
    else if(v==='fall'){const n=one?1:2,gap=Math.round((small?4:8)*R),w=Math.floor((W-g-(n-1)*gap)/n),k=Math.round(h*Math.min(.5,+l.share/100*1.1));for(let i=0;i<n;i++){const q={x:g+i*(w+gap),w,side:one?both:i,turned:true};curves.push({...q,y:0,h:k});panes.push({...q,y:k,h:h-k,left:true})}tall=w}
    else{/* a bar with the frequencies parts the two sides. Where there is little room, it takes the place of those at the edges */
      const bar=!one&&l.labels&&l.axis!=='edges'?Math.round((small?36:42)*R):0,g=bar&&(small||l.axis==='middle')?0:gutter,inner=W-(one?g:2*g),half=one?inner:Math.floor((inner-Math.max(bar,2*R))/2),part=v==='curve'?half:v==='history'?0:Math.round(half*(one?1.3:1)*+l.share/100),rest=half-part,m=g+half,r=W-g-half;if(bar){mid={x:m,y:0,w:r-m,h};bare=!g}const put=(x,w,side,left)=>w&&panes.push({x,y:0,w,h,side,left}),bend=(x,side,flip)=>part&&curves.push({x,y:0,w:part,h,side,flip});
      if(one){bend(g,both);put(g+part,rest,both,true)}
      else if(l.mirror){put(g,rest,0,false);put(r+part,rest,1,true);bend(m-part,0,true);bend(r,1)}
      else for(const[i,o]of[[0,g],[1,r]]){bend(o,i);put(o+part,rest,i,true)}}
    plan={w:W,h:H,panes,curves,land,keys,wheel,mid,one,edge:!bare,g,foot,tall,axis,wide:panes[0]?long(panes[0]):W};lean=DSP.tilt(axis,+l.tilt);return plan};
  /* places on a pane or curve, whichever way it lies. u: from the newest moment (0) to the oldest (1) */
  const long=q=>q.turned?q.h:q.w,timeAt=(q,u)=>{const k=(q.left?u:1-u)*long(q);return Math.round(q.turned?q.y+k:q.x+k)},toneAt=(q,f)=>{const t=plan.axis.at(f);return Math.round(q.turned?q.x+t*q.w:q.y+q.h*(1-t))};
  const markTime=(q,u,w)=>{const k=timeAt(q,u);q.turned?x.fillRect(q.x,k,q.w,w):x.fillRect(k,q.y,w,q.h)},markTone=(q,f,w)=>{const k=toneAt(q,f);q.turned?x.fillRect(k,q.y,w,q.h):x.fillRect(q.x,k,q.w,w)};
  /* columns across a pane. At first one for each pixel of the screen */
  const across=()=>Math.min(span_(),Math.max(16,plan.wide/R*view.zoom));

  /* the levels fall slowly, and rise at once */
  const follow=n=>{const l=look_,dt=1/l.speed,fall=1-Math.exp(-dt*1000/l.fall),slow=1-Math.exp(-dt/1.2);for(let c=Math.max(done,n-RECENT+1);c<=n;c++){const k=c%RECENT,o=k*ROWS*2;ends=[recentEnds[2*k],recentEnds[2*k+1]];
      for(let s=0;s<2;s++){const u=now[s],p=peak[s],m=mean[s];for(let i=0;i<ROWS;i++){const v=recent[o+2*i+s]/2-127.5;u[i]=v>u[i]?v:u[i]+(v-u[i])*fall;p[i]=Math.max(v,p[i]-14*dt);m[i]+=(v-m[i])*(m[i]<-139?1:slow)}}}done=Math.max(done,n+1)};
  const fill=n=>{const[lo,hi]=ends,to=v=>Math.max(0,Math.min(1,(v-lo)/Math.max(1,hi-lo)));for(let i=0;i<n;i++){const a=Math.floor(i*ROWS/n),b=Math.max(a+1,Math.floor((i+1)*ROWS/n));for(let s=0;s<2;s++)[now,peak,mean,view.held].forEach((q,r)=>{let v=-140;if(q)for(let k=a;k<b;k++)if(q[s][k]>v)v=q[s][k];if(v>-127.5)v+=lean[a+b>>1];bars[(r*ROWS+i)*2+s]=to(v)})}};

  /* the loudest tones of a side: tops that stand out from what is around them, with a note's name where the axis is fine enough to tell notes apart.
     A name is shown once it was found twice, so that they don't flicker */
  let tones=[[],[],[]],before=[[],[],[]],listened=0;const listen=()=>{const[lo,hi]=ends,m=plan.axis,rows=f=>Math.max(2,Math.round((m.at(f*1.12)-m.at(f))*ROWS)),loud=now[0].map((v,i)=>Math.max(v,now[1][i]));for(let s=0;s<3;s++){const u=now[s]||loud,found=[];
      for(let i=1;i<ROWS-1;i++){const f=m.centres[i];if(f<100||f>5000||m.edges[i+1]-m.edges[i]>f*.03||u[i]<u[i-1]||u[i]<=u[i+1])continue;const t=(u[i]+lean[i]-lo)/Math.max(1,hi-lo);if(t<.4)continue;
        const d=rows(f),a=Math.max(0,i-d),b=Math.min(ROWS-1,i+d);let top=true;for(let k=a;k<=b&&top;k++)top=u[k]<=u[i];if(!top)continue;const e=Math.max(0,i-2*d),g=Math.min(ROWS-1,i+2*d);let low=0;for(let k=e;k<=g;k++)low+=u[k]/(g-e+1);if(u[i]-low>=10)found.push({f,t:Math.min(1,t),name:DSP.note(f)[0]})}
      const best=found.sort((a,b)=>b.t-a.t).slice(0,4);tones[s]=best.filter(q=>before[s].includes(q.name));before[s]=best.map(q=>q.name)}};

  const ink=a=>paper?`rgba(0,0,0,${a})`:`rgba(255,255,255,${a})`,write=(t,a,b,align,c)=>label(x,R,t,a,b,align,paper?'#1a2126':c,paper?'#fffc':undefined);
  /* the keys of the piano: a key lights up when it is louder than those beside it */
  const BLACK=[1,3,6,8,10],black=n=>BLACK.includes(n%12);
  const keysNow=()=>{const[lo,hi]=ends,m=plan.axis,loud=[];for(let n=KEYS[0]-1;n<=KEYS[1]+1;n++){let v=-140;for(let i=Math.max(0,Math.floor(m.at(live_keyAt(n-.3))*ROWS)),e=Math.min(ROWS-1,m.at(live_keyAt(n+.3))*ROWS);i<=e;i++)v=Math.max(v,Math.max(now[0][i],now[1][i])+lean[i]);loud.push(v)}
    return n=>{const i=n-KEYS[0]+1,v=loud[i],t=(v-lo)/Math.max(1,hi-lo);return t<.45||v<=loud[i-1]+1||v<=loud[i+1]+1?0:Math.min(1,t)}};
  const colourOf=(t,a=1)=>{const c=4*Math.round(255*t);return`rgba(${colours[c]},${colours[c+1]},${colours[c+2]},${a})`};
  const piano=k=>{const at=n=>k.x+(n-KEYS[0]+.5)*k.w/(KEYS[1]-KEYS[0]+1),now_=keysNow(),lit=n=>{const t=now_(n);return t?colourOf(t):null};
    x.fillStyle='#14181b';x.fillRect(k.x,k.y,k.w,k.h);for(const dark of[false,true])for(let n=KEYS[0];n<=KEYS[1];n++){if(black(n)!==dark)continue;const a=dark?at(n-.45):n===KEYS[0]?k.x:at(black(n-1)?n-1:n-.5),b=dark?at(n+.45):n===KEYS[1]?k.x+k.w:at(black(n+1)?n+1:n+.5);x.fillStyle=lit(n)||(dark?'#1c2226':'#dfe5e8');x.fillRect(a+R/2,k.y+R,b-a-R,(dark?.6:1)*k.h-R);
      if(look_.labels&&n%12===0&&n<KEYS[1]&&b-a>=16*R){x.textAlign='center';x.fillStyle='#2b353b';x.fillText('C'+(n/12-1),(a+b)/2,k.y+k.h-9*R)}}};
  /* the note wheel: the twelve notes in a circle, all octaves together. A petal is as long as its note is loud now, and the line around tells how much each has sounded in this song.
     The note that was made Sa is at the top, and the others have the names of their swaras */
  const petals=new Float32Array(12),sungNotes=new Float64Array(12);let sungFor=0,keyNow=null,keyAt_=0;
  const hearNotes=dt=>{const t=keysNow(),loud=new Float32Array(12);for(let n=36;n<=96;n++)loud[n%12]=Math.max(loud[n%12],t(n));const old=Math.exp(-dt/90),fall=1-Math.exp(-dt*1000/+look_.fall);for(let i=0;i<12;i++){petals[i]=loud[i]>petals[i]?loud[i]:petals[i]+(loud[i]-petals[i])*fall;sungNotes[i]=sungNotes[i]*old+dt*loud[i]**2}
    if(loud.some(v=>v))sungFor+=dt;keyAt_+=dt;if(keyAt_>1){keyAt_=0;keyNow=sungFor>=8?HD.keyOf([...sungNotes]):null}};
  const forgetNotes=()=>{sungNotes.fill(0);petals.fill(0);sungFor=0;keyNow=null};HD.on('song',forgetNotes);
  const noteUnder=()=>{const w=plan?.wheel;if(!w||!pointer)return null;const X=pointer.x*R-w.x,Y=pointer.y*R-w.y,d=Math.hypot(X,Y);if(d<w.r*.3||d>w.r+30*R)return null;return(Math.round(Math.atan2(X,-Y)/(Math.PI/6))+12+(tonicOf(cur)||0))%12};
  const wheel=w=>{const sa=tonicOf(cur),top=sa||0,r0=w.r*.3,long_=w.r-r0,most=Math.max(...sungNotes)||1,over_=noteUnder(),size=Math.max(10,Math.min(20,w.r/R*.1))*R,angle=i=>(i*30-90)*Math.PI/180,out=[];
    for(let i=0;i<12;i++){const n=(top+i)%12,a=angle(i-.46),b=angle(i+.46),petal=(from,to,c)=>{x.beginPath();x.arc(w.x,w.y,to,a,b);x.arc(w.x,w.y,from,b,a,true);x.closePath();x.fillStyle=c;x.fill()};petal(r0,w.r,ink(n===over_?.16:[1,3,6,8,10].includes(n)?.035:.075));if(petals[n]>.02)petal(r0,r0+long_*petals[n],colourOf(Math.min(1,.25+.75*petals[n])));
      const d=r0+long_*Math.sqrt(sungNotes[n]/most);out.push([w.x+d*Math.cos(angle(i)),w.y+d*Math.sin(angle(i))]);const k=w.r+Math.min(17*R,w.r*.12),X=w.x+k*Math.cos(angle(i)),Y=w.y+k*Math.sin(angle(i));x.font=(sa!==null?'600 ':'')+size+'px "Segoe UI",sans-serif';write(sa===null?TWELVE[n]:SWARAS[i],X,Y,'center',sa!==null&&!i?colourOf(.9):undefined);if(sa!==null&&w.r>90*R){x.font=size*.62+'px "Segoe UI",sans-serif';write(TWELVE[n],w.x+(r0+size*.6)*Math.cos(angle(i)),w.y+(r0+size*.6)*Math.sin(angle(i)),'center')}}
    if(sungFor>2){x.beginPath();out.forEach((p,i)=>i?x.lineTo(...p):x.moveTo(...p));x.closePath();x.strokeStyle=ink(.75);x.lineWidth=1.5*R;x.lineJoin='round';x.stroke()}
    const said=sa!==null?['Sa is '+TWELVE[sa],keyNow?'Probably '+keyWords(keyNow):'']:keyNow?['Probably',keyWords(keyNow)]:sungFor?['Listening…','']:['',''],fits_=r0*1.75;said.forEach((t,i)=>{if(!t)return;let s=size*((i===0)===(sa!==null)?.95:.68);do x.font=s+'px "Segoe UI",sans-serif';while(x.measureText(t).width>fits_&&(s-=R)>6*R);write(t,w.x,w.y+(said[1]?(i?.62:-.62)*size:0),'center')});
    const words='Note wheel'+(said[0]?': '+said.filter(Boolean).join(' '):'')+'. The arrow keys choose Sa';if(over.getAttribute('aria-label')!==words)over.setAttribute('aria-label',words);
    if(over_!==null&&pointer&&cur)placeTip(tip,box,pointer,over_===sa?'Click to take Sa off':'Click to make '+TWELVE[over_]+' the Sa of this song');else tip.hidden=true};
  /* says whether there is still room at a place, and takes it */
  const roomFor=far=>{const used=[];return k=>{if(used.some(o=>Math.abs(o-k)<far))return false;used.push(k);return true}};
  const paint=(at,span)=>{x.clearRect(0,0,W,H);const l=look_,p=plan,all=[...p.panes,...p.curves],turned=all[0]?.turned;x.font=11*R+'px "Segoe UI",sans-serif';x.textBaseline='middle';const y=H-p.foot/2,rate=l.speed;
    if(+l.lines&&!p.land){x.fillStyle=ink(+l.lines>1?.3:.11);for(const[,,f]of axisLines(p.axis,p.tall,R,turned?44*R:30*R))for(const q of all)markTone(q,f,1);for(const q of p.curves)for(const t of[.35,.8])q.turned?x.fillRect(q.x,Math.round(q.y+q.h*(1-t)),q.w,1):x.fillRect(Math.round(q.flip?q.x+q.w-t*q.w:q.x+t*q.w),q.y,1,q.h)}
    if(l.labels){const lines=axisLines(p.axis,p.land?.two?p.tall/2:p.tall,R,turned||p.land?44*R:30*R);
      /* the frequencies */
      if(p.land){const free=roomFor(27*R);for(const[,t,f]of lines){const u=p.axis.at(f);for(const o of p.land.two?[W/2*(1-u),W/2*(1+u)]:[u*W])if(o>14*R&&o<W-14*R&&free(o))write(t,o,y,'center')}}
      else if(turned){if(!p.keys)for(const q of p.panes){const free=roomFor(27*R);for(const[,t,f]of lines){const o=Math.max(q.x+10*R,toneAt(q,f));if(o<q.x+q.w-12*R&&free(o))write(t,o,y,'center')}}}
      else{const at=k=>Math.max(7*R,Math.min(p.tall-7*R,k));if(p.edge)for(const[k,t]of lines){write(t,p.g-5*R,at(k),'right');if(!p.one)write(t,W-p.g+5*R,at(k))}
        if(p.mid){const q=p.mid,tick=(k,w)=>{k=Math.round(k);x.fillRect(q.x,k,w,1);x.fillRect(q.x+q.w-w,k,w,1)};x.fillStyle=`rgb(${colours[0]},${colours[1]},${colours[2]})`;x.fillRect(q.x,0,q.w,q.h);x.fillStyle=ink(.08);x.fillRect(q.x,0,q.w,q.h);x.fillStyle=ink(.35);
          if(p.axis.scale==='log')for(let d=10;d<1e5;d*=10)for(let n=1;n<10;n++)if(d*n>=p.axis.fmin&&d*n<=p.axis.fmax)tick(p.tall*(1-p.axis.at(d*n)),3*R);for(const[k]of lines)tick(k,6*R);for(const[k,t]of lines)write(t,q.x+q.w/2,at(k),'center')}}
      /* how long ago */
      const per=[.1,.2,.5,1,2,5,10,20,30,60,120].find(s=>s*rate/span*p.wide>=(turned?36:58)*R)||300;if(p.panes[0])for(const q of turned?p.panes.slice(0,1):p.panes)for(let s=per;s*rate<span;s+=per){const o=timeAt(q,s*rate/span),t=s>=60?fmt(s):+s.toFixed(1)+' s';if(turned){if(o>q.y+8*R&&o<q.y+q.h-8*R)write(t,p.g-4*R,o,'right')}else if(q.left?o<q.x+q.w-18*R:o>q.x+18*R)write(t,o,y,'center')}
      /* the levels, and which colour is which */
      const[lo,hi]=ends;for(const q of turned?p.curves.slice(0,1):p.curves){for(const t of[.35,.8]){const v=Math.round(lo+(hi-lo)*t);if(q.turned)write(v,p.g-5*R,q.y+q.h*(1-t),'right');else if(q.w>90*R||q.w>40*R&&t>.5)write(v+(t>.5&&q.w>90*R?' dB':''),q.flip?q.x+q.w-t*q.w:q.x+t*q.w,y,'center')}
        const g=q.turned?x.createLinearGradient(0,q.y+q.h,0,q.y):x.createLinearGradient(q.flip?q.x+q.w:q.x,0,q.flip?q.x:q.x+q.w,0);for(let i=0;i<=255;i+=15)g.addColorStop(i/255,`rgb(${colours[4*i]},${colours[4*i+1]},${colours[4*i+2]})`);x.fillStyle=g;q.turned?x.fillRect(q.x-3*R,q.y,2.5*R,q.h):x.fillRect(q.x,q.y+q.h,q.w,Math.round(2.5*R))}
      const names=SIDES[l.channels];if(p.land?.two){write(names[0],8*R,12*R);write(names[1],W-8*R,12*R,'right')}else if(!p.one)(p.panes[0]&&!turned?p.panes:p.curves).forEach((q,i)=>{const right=q.turned||(p.panes[0]?q.left:!q.flip);write(names[q.side],right?q.x+q.w-8*R:q.x+8*R,q.y+12*R,right?'right':'left')})}
    if(l.names)for(const q of p.curves){const free=roomFor((q.turned?24:13)*R);for(const s of tones[q.side]){if(!free(toneAt(q,s.f)))continue;if(q.turned)write(s.name,toneAt(q,s.f),Math.max(q.y+8*R,q.y+q.h*(1-s.t)-9*R),'center','#fff');else{const o=Math.min(s.t*q.w+6*R,q.w-26*R);write(s.name,q.flip?q.x+q.w-o:q.x+o,Math.max(8*R,toneAt(q,s.f)),q.flip?'right':'left','#fff')}}}
    if(p.keys)piano(p.keys);if(p.wheel)return wheel(p.wheel);
    for(const n of cut){const a=at-n+.5;if(a>0&&a<span){x.fillStyle=ink(.8);for(const q of p.panes)markTime(q,a/span,R)}}
    if(pointer)point(at,span);else tip.hidden=true};
  /* what is under the pointer */
  let tip;const inside=(q,X,Y)=>X>=q.x&&X<q.x+q.w&&Y>=q.y&&Y<q.y+q.h,ageAt=(q,X,Y)=>{const k=q.turned?Y-q.y:X-q.x,n=long(q);return(q.left?k:n-k)/n*across()};
  const under=()=>{const X=pointer.x*R,Y=pointer.y*R,q=plan.panes.find(q=>inside(q,X,Y)),c=q||plan.curves.find(q=>inside(q,X,Y));if(!c)return null;const t=c.turned?(X-c.x)/c.w:1-(Y-c.y)/c.h;return{f:plan.axis.freq(t),row:Math.min(ROWS-1,Math.floor(t*ROWS)),age:q?ageAt(q,X,Y):0}};
  const point=(at,span)=>{const u=under(),all=[...plan.panes,...plan.curves];if(!u){tip.hidden=true;return}x.fillStyle=ink(.73);for(const q of all)markTone(q,u.f,R);
    if(look_.harmonics)for(let k=2;k<=10&&u.f*k<plan.axis.fmax;k++){x.fillStyle=ink(.42-.034*k);for(const q of all)markTone(q,u.f*k,1)}
    if(u.age){x.fillStyle=ink(.4);for(const q of plan.panes)markTime(q,u.age/span,R)}
    if(plan.mid){const q=plan.mid,k=Math.max(8*R,Math.min(q.h-8*R,toneAt(q,u.f)));x.fillStyle=paper?'#1a2126':'#e8eff3';x.fillRect(q.x+R,k-8*R,q.w-2*R,16*R);x.textAlign='center';x.fillStyle=paper?'#fff':'#0b1014';x.fillText(u.f>=1e4?(u.f/1000).toFixed(1)+'k':Math.round(u.f),q.x+q.w/2,k)}
    const t=performance.now();if(t-read>90){read=t;const col=Math.round(at-u.age),v=col>=0?pic.level(col,u.row):null;told=[...inWords(u.f,v,look_.channels),u.age?((count-1-at+u.age)/look_.speed).toFixed(1)+' s ago':'now'].filter(Boolean).join('\n')}
    placeTip(tip,box,pointer,told)};

  const frame=t=>{going=0;if(!view.shown||!pic||!box.isConnected)return;if(pic.lost())return fail('The graphics chip stopped the live view, so here are the bars.');if(!arrange()){still=99;return}const dt=Math.min(.1,(t-then)/1000||0),l=look_;then=t;
    /* the picture moves by the clock of the sound. Small differences are taken up slowly, so that it doesn't jerk */
    if(count){const goal=Math.min(count-1,count-1-(times-heardAt())*l.speed),off=goal-(view.head+dt*l.speed);view.head=Math.max(0,Math.min(count-1,Math.abs(off)>l.speed*.25?goal:view.head+dt*l.speed+off*Math.min(1,dt*6)));if(!view.frozen)follow(Math.floor(view.head))}
    if(view.parked!=null&&view.parked<count-span_())view.parked=count-span_();const span=across(),at=view.parked??view.head,n=l.curve==='line'?Math.min(ROWS,Math.max(64,Math.round(plan.tall/R/2))):Math.max(12,Math.round(plan.tall/R/6));fill(n);
    let back=null;if(l.backdrop){const[p,bpm,mid]=tap.beat,quiet=less.matches;if(!quiet&&sounding()){if(bpm>=40&&bpm<=220)phase=(phase+dt*bpm/60)%1;if(p>wasPulse+.3)phase=phase<.5?phase*.75:(phase+(1-phase)*.25)%1;stamp+=dt}wasPulse=p;back={time:stamp,phase,pulse:quiet?0:p,bright:Math.max(0,Math.min(1,mid*1.6))};fetchCover()}
    try{pic.draw({...plan,at,span,n,levels:bars,show:[1,l.peaks?1:0,l.average?1:0,view.held?1:0],kind:{bars:0,lamps:1,line:2}[l.curve],glow:l.glow&&!paper,back,tilt:+l.tilt,thick:l.thick*R})}catch(e){return fail('This graphics chip cannot draw the live view, so here are the bars.',e)}
    if(l.names&&!view.frozen&&t-listened>250){listened=t;const had=tones.flat().length;listen();if(had||tones.flat().length)dirty=true}
    if(plan.wheel&&sounding()&&!view.frozen)hearNotes(dt);if((plan.keys||plan.wheel)&&(sounding()||still<60))dirty=true;
    const key=ends.map(v=>Math.round(v/3)).join()+Math.round(span);if(dirty||pointer||key!==view.key||cut.some(n=>at-n<span)){view.key=key;dirty=false;paint(at,span)}
    view.frames++;still=sounding()?0:still+1;if(still<60||l.backdrop&&sounding())going=requestAnimationFrame(frame)};
  const run=()=>{still=0;if(!going&&view.shown){then=performance.now();going=requestAnimationFrame(frame)}};view.run=run;
  const fetchCover=async()=>{const al=cur?.al;if(al===coverOf)return;coverOf=al;let image=null;if(al?.c&&snd.on)try{await new Promise(afterStart);const b=await createImageBitmap(al.art||await HD.source.openCover(al),{resizeWidth:96,resizeHeight:96,resizeQuality:'medium'}),c=new OffscreenCanvas(96,96),g=c.getContext('2d');g.filter='blur(7px) brightness(.8)';g.drawImage(b,-8,-8,112,112);image=c}catch(e){}if(coverOf===al&&pic)pic.cover(image)};
  /* leaves the live view for the bars, without changing what is saved */
  const fail=(say,e)=>{if(e)console.warn(e);pic=null;view.stop('bars');HD.say(say)};tap.troubles.push(e=>{if(view.shown)fail(PLAIN_HTTP?'The live view needs a secure address (https), so here are the bars.':'This browser cannot follow the sound for the live view, so here are the bars.',e)});

  view.build=(r,b,stop)=>{root=r;view.stop=stop;box=el('div',null,b,'live');box.hidden=true;canvas=el('canvas',null,box);over=el('canvas',null,box);over.tabIndex=0;over.setAttribute('role','img');over.setAttribute('aria-label','Live picture of the sound');x=over.getContext('2d');tip=el('div',null,box,'tip');tip.hidden=true;
    const back=el('button','Back to now',box,'btn back');back.hidden=true;back.onclick=()=>view.return();view.paintBack=()=>{back.hidden=view.parked==null;back.textContent=view.frozen?'Go on':'Back to now'};
    canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();if(view.shown&&pic)fail('The graphics chip stopped the live view, so here are the bars.')});new ResizeObserver(()=>{plan=null;run()}).observe(box);
    const spot=e=>{const q=box.getBoundingClientRect();return{x:e.clientX-q.left,y:e.clientY-q.top}},wake=()=>{root.classList.remove('idle');clearTimeout(idle);if(document.fullscreenElement===root)idle=setTimeout(()=>root.classList.add('idle'),3000)};view.wake=wake;root.addEventListener('pointermove',wake);
    let grab=null;over.onpointermove=e=>{pointer=spot(e);if(grab){const d=(grab.turned?pointer.y-grab.y:pointer.x-grab.x)*R;if(!grab.on&&Math.abs(d)<4*R)return run();grab.on=true;over.classList.add('grab');view.park(grab.at+d/plan.wide*across()*(grab.left?1:-1))}run()};
    over.onpointerdown=e=>{if(e.button||!plan)return;const p=spot(e),q=plan.panes.find(q=>inside(q,p.x*R,p.y*R));if(!q)return;over.setPointerCapture(e.pointerId);grab={x:p.x,y:p.y,turned:q.turned,left:q.left,at:view.parked??view.head}};
    over.onpointerup=over.onpointercancel=()=>{grab=null;over.classList.remove('grab');over.blur()};over.onclick=()=>{const n=noteUnder();if(n!==null&&cur&&!cur.gone)HD.setTonic(cur,n===tonicOf(cur)?null:n)};watchers.push(k=>{if(k==='tonic'){dirty=true;run()}});over.onpointerleave=()=>{pointer=null;dirty=true;run()};
    over.addEventListener('wheel',e=>{if(e.ctrlKey||!plan||!e.deltaY)return;e.preventDefault();pointer=spot(e);const u=under(),old=across();view.zoom=Math.max(.125,Math.min(span_()/(plan.wide/R),view.zoom*2**(e.deltaY*(e.deltaMode?33:1)/400)));if(view.parked!=null&&u)view.park(view.parked-u.age+u.age*across()/old);dirty=true;run()},{passive:false});
    over.ondblclick=e=>{pointer=spot(e);const u=under();if(!u||!u.age)return;const col=Math.round((view.parked??view.head)-u.age);if(col<0||col<=count-place.length)return;const s=songs[which[col%place.length]];if(s!==cur)return HD.say('That was in '+(s?.t||'another song')+', which is over.');A[live].currentTime=place[col%place.length];if(!view.frozen)view.return()};
    over.onkeydown=e=>{const d={ArrowLeft:-1,ArrowRight:1}[e.key];if(!d||e.ctrlKey||e.altKey||!plan)return;e.preventDefault();e.stopPropagation();if(plan.wheel){if(cur&&!cur.gone)HD.setTonic(cur,(tonicOf(cur)??(d>0?-1:12))+d);return}view.park((view.parked??view.head)+d*across()/10)}};
  view.park=at=>{if(at>=view.head-1&&!view.frozen)view.parked=null;else view.parked=Math.max(Math.min(across()/2,view.head),Math.max(count-span_(),Math.min(at,count-1)));view.paintBack();dirty=true;run()};
  view.return=()=>{view.parked=null;view.frozen=false;view.paintBack();view.marks?.();dirty=true;run()};
  view.freeze=()=>{if(view.frozen)return view.return();view.frozen=true;view.parked??=view.head;view.paintBack();view.marks?.();run()};
  view.hold=()=>{view.held=view.held?null:mean.map(m=>Float32Array.from(m));view.marks?.();run()};
  view.show=yes=>{yes=!!yes&&snd.on;box.hidden=!yes;if(yes===view.shown){if(yes)run();return}view.shown=yes;if(yes&&!pic){try{pic=picture(canvas)}catch(e){console.warn(e)}if(!pic||pic.lost()){pic=null;view.shown=false;tap.want('picture',false);return fail('This browser cannot draw the live view, so here are the bars.')}clear()}tap.want('picture',yes);if(yes){plan=null;run()}};
  view.set=change=>{const old=look_,keysOf=byKeys;look_=goodLooks({...look_,...change});setSetting('live',JSON.stringify(look_)===JSON.stringify(LOOKS)?undefined:look_);const again=['scale','low','top','channels','speed','detail','tilt'].some(k=>old[k]!==look_[k])||keysOf(old)!==keysOf(look_);if(again)clear();else if(pic)paintColours();over?.setAttribute('aria-label','Live picture of the sound');whole.look();whole.show();if(!look_.names){tones=[[],[],[]];before=[[],[],[]]}tap.tune(again);plan=null;dirty=true;view.marks?.();run()};
  view.reset=()=>{view.zoom=1;view.set(LOOKS)};
  /* for the tests, and for finding out why something is slow */
  view.stats=()=>({columns:count,frames:view.frames,work:tap.work,pieces:pic?.pieces,at:view.parked??view.head,ends,running:!!going,cuts:cut.length,back:[stamp,phase,tap.beat[0],!!coverOf],place:col=>place[col%place.length]});
  view.notes=()=>({petals:[...petals],heard:[...sungNotes],key:keyNow,seconds:sungFor});view.tones=()=>tones.map(s=>s.map(q=>q.name));view.level=(col,f)=>pic?.level(col,Math.floor(plan.axis.at(f)*ROWS));view.plan=()=>plan&&{...plan,span:across(),R};view.lose=()=>pic?.G.gl.getExtension('WEBGL_lose_context').loseContext();view.pixels=()=>{frame(performance.now());const c=new OffscreenCanvas(W,H),g=c.getContext('2d');g.drawImage(canvas,0,0);return g.getImageData(0,0,W,H)};
  HD.on('state',run);HD.on('song',run)}

/* looks that were saved: [{name, look}] */
const savedLooks=()=>{const a=setting('looks');return Array.isArray(a)?a.filter(x=>x&&typeof x.name==='string'&&x.name).map(x=>({name:x.name,look:goodLooks(x.look)})):[]},sameLook=(a,b)=>Object.keys(LOOKS).every(k=>String(a[k])===String(b[k]));

/* its settings, in a sheet beside the button */
function liveSheet(b){let s=$('looks');if(s){s.remove();return}s=el('div',null,document.fullscreenElement||document.body);s.id='looks';s.setAttribute('role','group');s.setAttribute('aria-label','Settings of the live view');
  const paint=()=>{const old=s.scrollTop,at=document.activeElement?.dataset?.k;s.replaceChildren();const own=savedLooks(),mine=own.find(x=>sameLook(x.look,look_)),ready=Object.keys(READYLOOKS).find(n=>sameLook(goodLooks(READYLOOKS[n]),look_));
    const t=el('label',null,s,'all_');el('span','Look',t);const pick=el('select',null,t);if(!mine&&!ready)el('option','Your settings',pick).value='';const group=(n,items)=>{if(!items.length)return;const g=el('optgroup',null,pick);g.label=n;for(const[v,name]of items)el('option',name,g).value=v};
    group('Saved by you',own.map(x=>['own:'+x.name,x.name]));group('Ready-made',Object.keys(READYLOOKS).map(n=>['set:'+n,n]));pick.value=mine?'own:'+mine.name:ready?'set:'+ready:'';pick.onchange=()=>{const n=pick.value.slice(4);view.set(pick.value.startsWith('own:')?own.find(x=>x.name===n).look:goodLooks(READYLOOKS[n]));paint();s.querySelector('select').focus({preventScroll:true})};
    for(const[title,names]of Object.entries(LOOKNAMES)){el('h3',title,s);for(const k in names){const l=el('label',null,s,typeof LOOKS[k]==='boolean'?'c':'');let i;if(typeof LOOKS[k]==='boolean'){i=el('input',null,l);i.type='checkbox';i.checked=look_[k];el('span',names[k],l);i.onchange=()=>{view.set({[k]:i.checked});paint()}}
        else{const number=typeof LOOKS[k]==='number',list=Object.entries(choices[k]);if(number)list.sort((a,b)=>a[0]-b[0]);el('span',names[k],l);i=el('select',null,l);for(const[v,n]of list)el('option',n,i).value=v;i.value=look_[k];i.onchange=()=>{view.set({[k]:number?+i.value:i.value});paint()}}i.dataset.k=k;i.disabled=idle_(k)}}
    const row=el('div',null,s,'row all_');el('button','Reset',row,'btn').onclick=()=>{view.reset();paint()};el('button','Save as…',row,'btn').onclick=async()=>{const look={...look_},name=(await HD.ask('Name of the look',mine?.name||''))?.trim();if(!name)return;setSetting('looks',[...savedLooks().filter(x=>x.name!==name),{name,look}]);HD.say('Saved the look '+name+'.');if(s.isConnected)paint()};
    if(mine)el('button','Delete',row,'btn').onclick=()=>{const left=savedLooks().filter(x=>x.name!==mine.name);setSetting('looks',left.length?left:undefined);paint()};
    if(at)s.querySelector(`[data-k=${at}]`)?.focus({preventScroll:true});s.scrollTop=old};
  /* what the view in use has no need for */
  const idle_=k=>{const v=look_.view,no={split:[],history:['curve','share','thick','peaks','average','names'],curve:['share','speed'],fall:['mirror','axis'],land:['axis','share','curve','peaks','average','names','harmonics','lines'],piano:['axis','share','curve','thick','peaks','average','names','scale','low','top','detail','mirror'],wheel:['axis','share','curve','thick','peaks','average','names','scale','low','top','detail','mirror','lines','speed','harmonics','channels','labels']}[v];return no.includes(k)};paint();
  const r=b.getBoundingClientRect();s.style.top=Math.max(8,Math.min(r.bottom+4,innerHeight-s.offsetHeight-8))+'px';s.style.left=Math.max(8,Math.min(r.right-s.offsetWidth,innerWidth-s.offsetWidth-8))+'px';s.querySelector('select').focus({preventScroll:true});
  const shut=e=>{if($('dlg').open)return;if(e.type==='keydown'?e.key==='Escape':!s.contains(e.target)&&!b.contains(e.target)){s.remove();if(e.type==='keydown'){e.preventDefault();e.stopPropagation();b.focus()}}if(!s.isConnected)for(const t of['pointerdown','keydown'])removeEventListener(t,shut,true)};for(const t of['pointerdown','keydown'])addEventListener(t,shut,true)}

