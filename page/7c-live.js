/* ---- the sound as it plays ---- a worklet hands what you hear to a worker, the worker makes one column of levels for each step
   of sound time, and the page draws them. A busy page is late with the picture and never with the sound. When the computer is so
   busy that the worker falls behind, it repeats columns until it has caught up */
const TAP=`registerProcessor('oli-tap',class extends AudioWorkletProcessor{constructor(){super();this.n=0;this.at=0;this.port.onmessage=e=>this.out=e.data;this.fresh()}
fresh(){this.b=new Float32Array(1024)}
process([i]){const l=i[0]||(this.none??=new Float32Array(128)),r=i[1]||l;if(!this.out)return true;if(!this.n)this.at=currentTime;this.b.set(l,this.n);this.b.set(r,512+this.n);this.n+=l.length;if(this.n>=512){this.out.postMessage({t:this.at,b:this.b},[this.b.buffer]);this.fresh();this.n=0}return true}})`;
function LIVE_WORKER(){
  const ROWS=1024,SIZE=1<<17,KEEP=16384,L=new Float32Array(SIZE),R=new Float32Array(SIZE);let end=KEEP,c=null,spec,map,range,beat,meter,step=0,next=0,since=0,due=-1,busy=0,made=0,lost=0,told=0,skipped=0,low=[1/0,1/0],turn=0;const a=new Float64Array(ROWS),b=new Float64Array(ROWS);
  /* how many seconds the work is behind the sound. The least delay of the last 10 to 20 seconds counts as none */
  const late=(t,now)=>{const d=now/1000-t;if(now>turn){low=[1/0,low[0]];turn=now+1e4}low[0]=Math.min(low[0],d);return d-Math.min(...low)};
  const hear=({t,b:d})=>{if(!c?.run){due=-1;low=[1/0,1/0];return}const from=performance.now(),n=d.length/2,l=d.subarray(0,n),r=d.subarray(n);if(due>=0&&Math.abs(t-due)>.5/c.rate)lost+=Math.round((t-due)*c.rate);due=t+n/c.rate;
    if(end+n>SIZE){L.copyWithin(0,end-KEEP,end);R.copyWithin(0,end-KEEP,end);end=KEEP}L.set(l,end);R.set(r,end);meter?.process(l,r);const slow=late(t,from)>.7;
    const cols=[];if(c.picture||c.beat)while(next<=since+n){const at=end+next-since;if(slow)skipped++;else{spec.compute(L,R,at,c.mode);spec.project(map,a,b,false)}if(c.beat)beat.update(a);if(c.picture){range.observe(a,.94);range.observe(b,1);range.update(step/c.rate);cols.push(pack(t+(next-since)/c.rate))}made++;next+=step}
    since+=n;end+=n;if(since>1e9){since-=1e9;next-=1e9}
    const out={gen:c.gen,n:cols.length};let give=[];if(cols.length){out.t=cols.map(x=>x[0]);out.ends=new Float32Array(cols.flatMap(x=>x[1]));out.levels=new Uint8Array(cols.length*ROWS*2);cols.forEach((x,i)=>out.levels.set(x[2],i*ROWS*2));give.push(out.levels.buffer,out.ends.buffer)}
    if(c.beat)out.beat=[beat.pulse,beat.bpm,beat.centroid];if(c.meters){out.sound=d;give.push(d.buffer);if((told+=n)>c.rate/15){told=0;out.meters=meter.read()}}
    busy+=performance.now()-from;out.work=[busy,made,lost,skipped];if(cols.length||c.beat||c.meters)postMessage(out,give)};
  const byte=v=>v<=-127.5?0:v>=0?255:Math.round((v+127.5)*2),pack=t=>{const o=new Uint8Array(ROWS*2);for(let i=0;i<ROWS;i++){o[2*i]=byte(a[i]);o[2*i+1]=byte(b[i])}return[t,c.levels?[-c.levels,0]:[range.floor,range.ceiling],o]};
  onmessage=({data:m})=>{if(m.port){m.port.onmessage=e=>hear(e.data);return}const old=c;c={...c,...m};
    if(!old||['gen','rate'].some(k=>old[k]!==c[k])){step=c.rate/c.speed;spec=DSP.spectrum(c.rate,c.detail,step);map=DSP.map(c.scale,ROWS,c.fmin,Math.min(c.fmax,c.rate/2));range=DSP.range();beat=DSP.features(c.speed);next=since+step;L.fill(0);R.fill(0)}
    if(c.meters&&!meter)meter=DSP.loudness(c.rate);if(!c.meters)meter=null}}

/* what the view looks like at first */
const LOOKS={colours:'Turbo',scale:'linear',top:22050,levels:0,curve:'bars',channels:'lr',mirror:true,speed:120,detail:'fast',fall:80,peaks:false,average:false,labels:true,harmonics:true,glow:true,backdrop:false};
const MINUTES=5,choices={colours:Object.fromEntries(DSP.PALETTES.map(n=>[n,{NostalgiaRed:'Nostalgia Red',Phosphor:'Phosphor Green'}[n]||n])),scale:{linear:'Straight, in Hz',log:'Octaves, in Hz',note:'Notes'},top:{22050:'All, up to 22 kHz',16000:'Up to 16 kHz',8000:'Up to 8 kHz',4000:'Up to 4 kHz',2000:'Up to 2 kHz'},
  levels:{0:'Follow the music',60:'Loudest 60 dB',90:'Loudest 90 dB',120:'Loudest 120 dB'},curve:{bars:'Bars',lamps:'Small lamps',line:'Line'},channels:{lr:'Left and right',ms:'Middle and sides',mix:'Both mixed'},speed:{30:'Very slow',60:'Slow',120:'Normal',240:'Fast'},detail:{fast:'Fast',balanced:'Finer bass, slower'},fall:{30:'Fast',80:'Normal',200:'Slow',500:'Very slow'}};
const LOOKNAMES={colours:'Colours',scale:'Frequency scale',top:'Frequency range',levels:'Levels',curve:'Curve',channels:'Channels',speed:'Scrolling',detail:'Detail',fall:'Bars fall',mirror:'Mirror left and right',peaks:'Peak line',average:'Average line',labels:'Scales and labels',harmonics:'Harmonics of the frequency you point at',glow:'Glow',backdrop:'Light on the beat behind it'};
const goodLooks=x=>{const o={...LOOKS};if(x&&typeof x==='object')for(const k in LOOKS)if(typeof LOOKS[k]==='boolean'?typeof x[k]==='boolean':x[k]in choices[k])o[k]=x[k];return o};
let look_=goodLooks(setting('live'));
const less=matchMedia('(prefers-reduced-motion:reduce)');

/* ---- the engine ---- shared by the live view and the meters. It works only while one of them is on screen */
const tap={users:{},gen:0,joined:false,node:null,worker:null,work:[0,0,0,0],beat:[0,0,.5],listeners:[],troubles:[],
  want(who,yes){const had=this.users[who];this.users[who]=yes;if(yes!==had)this.tune()},
  async open(){const c=this.context=snd.context;let u=URL.createObjectURL(new Blob([TAP],{type:'text/javascript'}));try{await c.audioWorklet.addModule(u)}catch(e){await c.audioWorklet.addModule('data:text/javascript,'+encodeURIComponent(TAP))}finally{URL.revokeObjectURL(u)}const n=new AudioWorkletNode(c,'oli-tap',{numberOfInputs:1,numberOfOutputs:0,channelCount:2,channelCountMode:'explicit'}),w=makeWorker(LIVE_WORKER),{port1,port2}=new MessageChannel();
    if(c!==snd.context){w.done();return}n.port.postMessage(port1,[port1]);w.postMessage({port:port2},[port2]);w.onmessage=e=>this.hear(e.data);w.onerror=e=>console.warn('live view: '+e.message);this.node=n;this.worker=w},
  /* tells the worker what is needed. A new "gen" starts the history again */
  tune(again){if(!snd.on)return;if(this.context&&this.context!==snd.context)this.leave();if(this.failed)return;const{picture,meters}=this.users,on=!!(picture||meters);if(on&&!this.worker){this.opening??=this.open().then(()=>this.tune(),e=>{this.failed=true;this.troubles.forEach(f=>f(e))});return}if(!this.worker)return;
    if(again)this.gen++;if(on!==this.joined){this.joined=on;on?snd.analyser.connect(this.node):snd.analyser.disconnect(this.node)}
    const l=look_;this.worker.postMessage({gen:this.gen,rate:snd.context.sampleRate,run:on&&sounding(),picture:!!picture,meters:!!meters,beat:!!picture&&l.backdrop,mode:l.channels,speed:+l.speed,detail:l.detail,scale:l.scale,fmin:l.scale==='linear'?0:l.scale==='note'?27.5:20,fmax:+l.top,levels:+l.levels})},
  /* the sound tools were off for a while, and what they work with is new */
  leave(){this.worker?.done();this.worker=this.node=this.context=this.opening=null;this.joined=this.failed=false;this.gen++},
  hear(m){this.work=m.work;if(m.beat)this.beat=m.beat;for(const f of this.listeners)f(m)}};
HD.on('state',()=>tap.tune());HD.on('tools',()=>tap.tune());
/* the moment you hear now. Sound leaves the page a little before it reaches the speakers */
const heardAt=()=>{const c=snd.context;return c.currentTime-Math.max(c.outputLatency||0,.035)};

/* ---- words and lines that the live view and "Whole song" share ---- */
const hertz=f=>f>=1000?(f/1000).toFixed(f%1000?1:0)+'k':String(Math.round(f));
/* the axis in use, and lines for its frequencies: as many as there is room for */
const axisNow=rate=>DSP.map(look_.scale,ROWS,look_.scale==='linear'?0:look_.scale==='note'?27.5:20,Math.min(+look_.top,rate/2));
const axisLines=(m,tall,R)=>{const o=[],far=30*R,at=f=>tall*(1-m.at(f));if(look_.scale==='linear'){const s=[100,200,500,1000,2000,5000].find(s=>tall*s/m.fmax>=far)||5000;for(let f=0;f<=m.fmax;f+=s)o.push([at(f),hertz(f)])}
  else if(look_.scale==='note')for(let n=1;n<11;n++){const f=440*2**(n-4.75);if(f<m.fmax)o.push([at(f),'C'+n])}
  else for(let d=10;d<1e5;d*=10)for(const k of[1,2,5])if(d*k>=m.fmin&&d*k<=m.fmax)o.push([at(d*k),hertz(d*k)]);return o};
const label=(x,R,t,a,b,align='left',c='#dfe7ecd0')=>{x.textAlign=align;x.lineWidth=3*R;x.strokeStyle='#000a';x.strokeText(t,a,b);x.fillStyle=c;x.fillText(t,a,b)};
const SIDES={lr:['L','R'],ms:['Middle','Sides'],mix:['','']};
/* a frequency, its note, and both levels, in words */
const inWords=(f,v,mode)=>{const n=DSP.note(f),say=v=>v<=-127?'silent':Math.round(v)+' dB',[p,q]=SIDES[mode],cents=n&&Math.round(n[1]);return[Math.round(f).toLocaleString('en')+' Hz'+(n&&f>=20?'   '+n[0]+(cents?' '+(cents>0?'+':'−')+Math.abs(cents)+' cents':''):''),v?(mode==='mix'?say(v[0]):p+' '+say(v[0])+'   '+q+' '+say(v[1])):'']};
const placeTip=(tip,box,at,text)=>{tip.textContent=text;tip.hidden=false;const w=tip.offsetWidth,h=tip.offsetHeight,a=at.x+14,b=at.y+16;tip.style.left=(a+w>box.clientWidth?at.x-w-12:a)+'px';tip.style.top=(b+h>box.clientHeight?at.y-h-10:b)+'px'};

/* ---- the view ---- */
const view=HD.live={get look(){return{...look_}},shown:false,head:0,parked:null,frozen:false,zoom:1,held:null,frames:0};
const span_=()=>MINUTES*60*look_.speed;
{let root,box,canvas,over,x,pic=null,going=0,then=0,still=0,W=0,H=0,R=1,plan=null,pointer=null,dirty=true,read=0,told='',cut=[],stamp=0,phase=0,wasPulse=0,coverOf=null,idle;
  const now=[new Float32Array(ROWS),new Float32Array(ROWS)],peak=[new Float32Array(ROWS),new Float32Array(ROWS)],mean=[new Float32Array(ROWS),new Float32Array(ROWS)],bars=new Float32Array(ROWS*8);let ends=[-100,-10],done=0;
  /* the last columns are kept here too, for the bars, and where in which song each column was */
  const RECENT=512,recent=new Uint8Array(RECENT*ROWS*2),recentEnds=new Float32Array(RECENT*2);let count=0,times=0,place=new Float32Array(1),songs=[null],which=new Uint16Array(1);
  const clear=()=>{count=done=0;view.head=0;view.parked=null;view.frozen=false;view.held=null;cut=[];songs=[];place=new Float32Array(span_()+PIECE);which=new Uint16Array(place.length);for(const s of[now,peak,mean])for(const q of s)q.fill(-140);if(pic){pic.forget(1/0);pic.colours(look_.colours)}dirty=true};
  tap.listeners.push(m=>{if(!m.n||m.gen!==tap.gen||!pic||!view.shown)return;pic.put(count,m.n,m.levels,m.ends);const a=A[live],c=snd.context.currentTime;
    for(let i=0;i<m.n;i++){const n=count+i,k=n%RECENT;recent.set(m.levels.subarray(i*ROWS*2,(i+1)*ROWS*2),k*ROWS*2);recentEnds.set(m.ends.subarray(i*2,i*2+2),k*2);
      if(songs.at(-1)!==cur){if(songs.length)cut.push(n);songs.push(cur);if(songs.length>65000)songs=songs.slice(-1)}place[n%place.length]=Math.max(0,a.currentTime-(c-m.t[i]));which[n%place.length]=songs.length-1}
    count+=m.n;times=m.t.at(-1);pic.forget(count-span_());cut=cut.filter(n=>n>count-span_());run()});

  /* where everything goes, in pixels of the canvas */
  const arrange=()=>{R=devicePixelRatio;const w=Math.round(box.clientWidth*R),h=Math.round(box.clientHeight*R);if(!w||!h)return null;if(w!==W||h!==H||!plan){W=canvas.width=over.width=w;H=canvas.height=over.height=h;dirty=true}
    const l=look_,g=l.labels?Math.round(34*R):0,foot=l.labels?Math.round(17*R):0,h_=H-foot,one=l.channels==='mix'||W/R<520,inner=W-(one?g:2*g),half=one?inner:Math.floor(inner/2)-Math.round(R),part=Math.round(half*.36),panes=[],curves=[];
    if(one){curves.push({x:g,y:0,w:part,h:h_,side:0});panes.push({x:g+part,y:0,w:half-part,h:h_,side:0,left:true})}
    else{const m=g+half,r=W-g-half;if(l.mirror){panes.push({x:g,y:0,w:half-part,h:h_,side:0,left:false},{x:r+part,y:0,w:half-part,h:h_,side:1,left:true});curves.push({x:m-part,y:0,w:part,h:h_,side:0,flip:true},{x:r,y:0,w:part,h:h_,side:1})}
      else for(const[i,o]of[[0,g],[1,r]]){curves.push({x:o,y:0,w:part,h:h_,side:i});panes.push({x:o+part,y:0,w:half-part,h:h_,side:i,left:true})}}
    return plan={w:W,h:H,panes,curves,one,g,foot,tall:h_,axis:axisNow(snd.context.sampleRate),wide:panes[0].w}};
  /* columns across a pane. At first one for each pixel of the screen */
  const across=()=>Math.min(span_(),Math.max(16,plan.wide/R*view.zoom));

  /* the levels fall slowly, and rise at once */
  const follow=n=>{const l=look_,dt=1/l.speed,fall=1-Math.exp(-dt*1000/l.fall),slow=1-Math.exp(-dt/1.2);for(let c=Math.max(done,n-RECENT+1);c<=n;c++){const k=c%RECENT,o=k*ROWS*2;ends=[recentEnds[2*k],recentEnds[2*k+1]];
      for(let s=0;s<2;s++){const u=now[s],p=peak[s],m=mean[s];for(let i=0;i<ROWS;i++){const v=recent[o+2*i+s]/2-127.5;u[i]=v>u[i]?v:u[i]+(v-u[i])*fall;p[i]=Math.max(v,p[i]-14*dt);m[i]+=(v-m[i])*(m[i]<-139?1:slow)}}}done=Math.max(done,n+1)};
  const fill=n=>{const[lo,hi]=ends,to=v=>Math.max(0,Math.min(1,(v-lo)/Math.max(1,hi-lo)));for(let i=0;i<n;i++){const a=Math.floor(i*ROWS/n),b=Math.max(a+1,Math.floor((i+1)*ROWS/n));for(let s=0;s<2;s++)[now,peak,mean,view.held].forEach((q,r)=>{let v=-140;if(q)for(let k=a;k<b;k++)if(q[s][k]>v)v=q[s][k];bars[(r*ROWS+i)*2+s]=to(v)})}};

  const write=(...a)=>label(x,R,...a);
  const paint=(at,span)=>{x.clearRect(0,0,W,H);const l=look_,p=plan;x.font=11*R+'px "Segoe UI",sans-serif';x.textBaseline='middle';
    if(l.labels){for(const[y,t]of axisLines(p.axis,p.tall,R)){x.fillStyle='#ffffff1c';for(const q of p.panes)x.fillRect(q.x,Math.round(y),q.w,1);for(const q of p.curves)x.fillRect(q.x,Math.round(y),q.w,1);const v=Math.max(7*R,Math.min(p.tall-7*R,y));write(t,p.g-5*R,v,'right');if(!p.one)write(t,W-p.g+5*R,v)}
      const y=H-p.foot/2,rate=l.speed,per=[.1,.2,.5,1,2,5,10,20,30,60,120].find(s=>s*rate/span*p.wide>=58*R)||300;for(const q of p.panes)for(let s=per;s*rate<span;s+=per){const a=s*rate/span*q.w,o=q.left?q.x+a:q.x+q.w-a;if(q.left?o<q.x+q.w-18*R:o>q.x+18*R)write((s>=60?fmt(s):+s.toFixed(1)+' s'),o,y,'center')}
      const[lo,hi]=ends;for(const q of p.curves)for(const t of[.35,.8]){const o=q.flip?q.x+q.w-t*q.w:q.x+t*q.w;x.fillStyle='#ffffff14';x.fillRect(Math.round(o),0,1,p.tall);if(q.w>90*R)write(Math.round(lo+(hi-lo)*t)+(t>.5?' dB':''),o,y,'center')}
      const names=SIDES[l.channels];if(!p.one)p.panes.forEach((q,i)=>write(names[i],q.left?q.x+q.w-8*R:q.x+8*R,12*R,q.left?'right':'left'))}
    for(const n of cut){const a=at-n+.5;if(a>0&&a<span)for(const q of p.panes){const o=q.left?q.x+a/span*q.w:q.x+q.w-a/span*q.w;x.fillStyle='#fffc';x.fillRect(Math.round(o),0,R,p.tall)}}
    if(pointer)point(at,span);else tip.hidden=true};
  /* what is under the pointer */
  let tip;const under=()=>{const X=pointer.x*R,Y=pointer.y*R;if(Y>=plan.tall)return null;const q=plan.panes.find(q=>X>=q.x&&X<q.x+q.w),c=plan.curves.find(q=>X>=q.x&&X<q.x+q.w);if(!q&&!c)return null;const t=1-Y/plan.tall;return{f:plan.axis.freq(t),row:Math.floor(t*ROWS),y:Y,age:q?(q.left?X-q.x:q.x+q.w-X)/q.w*across():0}};
  const point=(at,span)=>{const u=under();if(!u){tip.hidden=true;return}x.fillStyle='#fffb';for(const q of[...plan.panes,...plan.curves])x.fillRect(q.x,Math.round(u.y),q.w,R);
    if(look_.harmonics)for(let k=2;k<=10&&u.f*k<plan.axis.fmax;k++){const y=Math.round(plan.tall*(1-plan.axis.at(u.f*k)));x.fillStyle='rgba(255,255,255,'+(.42-.034*k)+')';for(const q of[...plan.panes,...plan.curves])x.fillRect(q.x,y,q.w,1)}
    if(u.age)for(const q of plan.panes){const a=u.age/span*q.w;x.fillStyle='#fff6';x.fillRect(Math.round(q.left?q.x+a:q.x+q.w-a),0,R,plan.tall)}
    const t=performance.now();if(t-read>90){read=t;const col=Math.round(at-u.age),v=col>=0?pic.level(col,u.row):null;told=[...inWords(u.f,v,look_.channels),u.age?((count-1-at+u.age)/look_.speed).toFixed(1)+' s ago':'now'].filter(Boolean).join('\n')}
    placeTip(tip,box,pointer,told)};

  const frame=t=>{going=0;if(!view.shown||!pic||!box.isConnected)return;if(pic.lost())return fail('The graphics chip stopped the live view, so here are the bars.');if(!arrange()){still=99;return}const dt=Math.min(.1,(t-then)/1000||0),l=look_;then=t;
    /* the picture moves by the clock of the sound. Small differences are taken up slowly, so that it doesn't jerk */
    if(count){const goal=Math.min(count-1,count-1-(times-heardAt())*l.speed),off=goal-(view.head+dt*l.speed);view.head=Math.max(0,Math.min(count-1,Math.abs(off)>l.speed*.25?goal:view.head+dt*l.speed+off*Math.min(1,dt*6)));if(!view.frozen)follow(Math.floor(view.head))}
    if(view.parked!=null&&view.parked<count-span_())view.parked=count-span_();const span=across(),at=view.parked??view.head,n=l.curve==='line'?Math.min(ROWS,Math.max(64,Math.round(plan.tall/R/2))):Math.max(12,Math.round(plan.tall/R/6));fill(n);
    let back=null;if(l.backdrop){const[p,bpm,mid]=tap.beat,quiet=less.matches;if(!quiet&&sounding()){if(bpm>=40&&bpm<=220)phase=(phase+dt*bpm/60)%1;if(p>wasPulse+.3)phase=phase<.5?phase*.75:(phase+(1-phase)*.25)%1;stamp+=dt}wasPulse=p;back={time:stamp,phase,pulse:quiet?0:p,bright:Math.max(0,Math.min(1,mid*1.6))};fetchCover()}
    try{pic.draw({...plan,at,span,n,levels:bars,show:[1,l.peaks?1:0,l.average?1:0,view.held?1:0],kind:{bars:0,lamps:1,line:2}[l.curve],glow:l.glow,back})}catch(e){return fail('This graphics chip cannot draw the live view, so here are the bars.',e)}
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
    let grab=null;over.onpointermove=e=>{pointer=spot(e);if(grab){const d=(pointer.x-grab.x)*R;if(!grab.on&&Math.abs(d)<4*R)return run();grab.on=true;over.classList.add('grab');view.park(grab.at+d/plan.wide*across()*(grab.left?1:-1))}run()};
    over.onpointerdown=e=>{if(e.button||!plan)return;const p=spot(e),X=p.x*R,q=plan.panes.find(q=>X>=q.x&&X<q.x+q.w);if(!q)return;over.setPointerCapture(e.pointerId);grab={x:p.x,left:q.left,at:view.parked??view.head}};
    over.onpointerup=over.onpointercancel=()=>{grab=null;over.classList.remove('grab');over.blur()};over.onpointerleave=()=>{pointer=null;dirty=true;run()};
    over.addEventListener('wheel',e=>{if(e.ctrlKey||!plan||!e.deltaY)return;e.preventDefault();pointer=spot(e);const u=under(),old=across();view.zoom=Math.max(.125,Math.min(span_()/(plan.wide/R),view.zoom*2**(e.deltaY*(e.deltaMode?33:1)/400)));if(view.parked!=null&&u)view.park(view.parked-u.age+u.age*across()/old);dirty=true;run()},{passive:false});
    over.ondblclick=e=>{pointer=spot(e);const u=under();if(!u||!u.age)return;const col=Math.round((view.parked??view.head)-u.age);if(col<0||col<=count-place.length)return;const s=songs[which[col%place.length]];if(s!==cur)return HD.say('That was in '+(s?.t||'another song')+', which is over.');A[live].currentTime=place[col%place.length];if(!view.frozen)view.return()};
    over.onkeydown=e=>{const d={ArrowLeft:-1,ArrowRight:1}[e.key];if(!d||e.ctrlKey||e.altKey||!plan)return;e.preventDefault();e.stopPropagation();view.park((view.parked??view.head)+d*across()/10)}};
  view.park=at=>{if(at>=view.head-1&&!view.frozen)view.parked=null;else view.parked=Math.max(Math.min(across()/2,view.head),Math.max(count-span_(),Math.min(at,count-1)));view.paintBack();dirty=true;run()};
  view.return=()=>{view.parked=null;view.frozen=false;view.paintBack();view.marks?.();dirty=true;run()};
  view.freeze=()=>{if(view.frozen)return view.return();view.frozen=true;view.parked??=view.head;view.paintBack();view.marks?.();run()};
  view.hold=()=>{view.held=view.held?null:mean.map(m=>Float32Array.from(m));view.marks?.();run()};
  view.show=yes=>{yes=!!yes&&snd.on;box.hidden=!yes;if(yes===view.shown){if(yes)run();return}view.shown=yes;if(yes&&!pic){try{pic=picture(canvas)}catch(e){console.warn(e)}if(!pic||pic.lost()){pic=null;view.shown=false;tap.want('picture',false);return fail('This browser cannot draw the live view, so here are the bars.')}clear()}tap.want('picture',yes);if(yes){plan=null;run()}};
  view.set=change=>{const old=look_;look_=goodLooks({...look_,...change});setSetting('live',JSON.stringify(look_)===JSON.stringify(LOOKS)?undefined:look_);const again=['scale','top','channels','speed','detail'].some(k=>old[k]!==look_[k]);if(again)clear();else if(pic)pic.colours(look_.colours);whole.look();whole.show();tap.tune(again);plan=null;dirty=true;run()};
  view.reset=()=>{view.zoom=1;view.set(LOOKS)};
  /* for the tests, and for finding out why something is slow */
  view.stats=()=>({columns:count,frames:view.frames,work:tap.work,pieces:pic?.pieces,at:view.parked??view.head,ends,running:!!going,cuts:cut.length,back:[stamp,phase,tap.beat[0],!!coverOf],place:col=>place[col%place.length]});
  view.level=(col,f)=>pic?.level(col,Math.floor(plan.axis.at(f)*ROWS));view.plan=()=>plan&&{...plan,span:across(),R};view.lose=()=>pic?.G.gl.getExtension('WEBGL_lose_context').loseContext();view.pixels=()=>{frame(performance.now());const c=new OffscreenCanvas(W,H),g=c.getContext('2d');g.drawImage(canvas,0,0);return g.getImageData(0,0,W,H)};
  HD.on('state',run);HD.on('song',run)}

/* its settings, in a sheet beside the button */
function liveSheet(b){let s=$('looks');if(s){s.remove();return}s=el('div',null,document.fullscreenElement||document.body);s.id='looks';s.setAttribute('role','group');s.setAttribute('aria-label','Settings of the live view');
  const paint=()=>{s.replaceChildren();for(const k in LOOKNAMES){const l=el('label',null,s,typeof LOOKS[k]==='boolean'?'c':'');if(typeof LOOKS[k]==='boolean'){const i=el('input',null,l);i.type='checkbox';i.checked=look_[k];el('span',LOOKNAMES[k],l);i.onchange=()=>view.set({[k]:i.checked})}
        else{el('span',LOOKNAMES[k],l);const i=el('select',null,l);for(const[v,n]of Object.entries(choices[k]))el('option',n,i).value=v;i.value=look_[k];i.onchange=()=>view.set({[k]:typeof LOOKS[k]==='number'?+i.value:i.value})}(s.lastChild.querySelector('input,select')).dataset.k=k}
    el('button','Reset',s,'btn').onclick=()=>{view.reset();paint()}};paint();
  const r=b.getBoundingClientRect();s.style.top=Math.max(8,Math.min(r.bottom+4,innerHeight-s.offsetHeight-8))+'px';s.style.left=Math.max(8,Math.min(r.right-s.offsetWidth,innerWidth-s.offsetWidth-8))+'px';s.querySelector('select').focus({preventScroll:true});
  const shut=e=>{if(e.type==='keydown'?e.key==='Escape':!s.contains(e.target)&&!b.contains(e.target)){s.remove();if(e.type==='keydown'){e.preventDefault();e.stopPropagation();b.focus()}}if(!s.isConnected)for(const t of['pointerdown','keydown'])removeEventListener(t,shut,true)};for(const t of['pointerdown','keydown'])addEventListener(t,shut,true)}

