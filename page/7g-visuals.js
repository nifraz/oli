/* ---- visuals ---- a choice in the Spectrum panel: moving pictures made from the sound. Each picture is the one before it, moved and
   faded a little, with the sound drawn on top. In p the middle is 0, up is positive, and the height is 1 */
const VISUALS={
Tunnel:{keep:.965,from:'float a=.012*sin(turn*.21)*s;return turned(p,a)*(1.-.022*s*(1.+1.2*low));',
  light:`float a=atan(p.y,p.x),r=length(p),t=abs(a)/PI,q=.1+.05*low+.09*wave(t)*loud;float d=abs(r-q);
   return tint(t*.5+turn*.03)*(line(d,.004+.008*beat)*(.35+.65*spec(t*.8)))*loud+tint(t*.5+.4)*line(abs(r-.02),.006)*high;`},
Kaleidoscope:{keep:.93,from:'return turned(p,.006*s)*(1.-.008*s*(1.+low));',
  light:`float r=length(p),w=PI/3.,a=abs(mod(atan(p.y,p.x)+turn*.09,w)-w*.5),e=spec(clamp(r*1.5,0.,1.)),d=abs(a-e*w*.5)*r;
   vec3 c=tint(r*.9+turn*.04)*line(d,.004)*e*1.4;float k=abs(a-w*.25)*r,b=.12+.3*fract(turn*.06);
   return c+tint(r+.5)*line(abs(length(vec2(k,r-b))-.015-.04*mid),.003)*mid;`},
Nebula:{keep:.98,from:'vec2 v=vec2(sin(p.y*7.+turn*.31)+sin(p.y*13.-turn*.23),cos(p.x*6.-turn*.27)+cos(p.x*11.+turn*.19));return p*(1.-.003*s)+v*.0022*s*(.6+1.4*low);',
  light:`vec3 c=vec3(0);for(int i=0;i<3;i++){float k=float(i),e=i==0?low:i==1?mid:high;vec2 o=vec2(sin(turn*(.33+k*.11)+k*2.1)*.55,cos(turn*(.27+k*.13)+k*1.3)*.32);
   float d=length(p-o);c+=tint(k*.27+turn*.02)*exp(-d*d*(110.-85.*e))*e*.2;}return c+tint(.8)*step(.9985,hash(floor(p*230.)+floor(turn*9.)))*high*.8;`},
Ribbons:{keep:.94,from:'return vec2(p.x*(1.-.004*s),p.y*(1.-.012*s)-.0012*s*sin(p.x*5.+turn*.6));',
  light:`vec3 c=vec3(0);for(int i=0;i<4;i++){float k=float(i),x=clamp(p.x/size.x*size.y+.5,0.,1.),y=(k-1.5)*.09+.07*sin(p.x*3.+turn*(.5+k*.17)+k)+wave(x*.5+k*.125)*.3*sin(x*PI);
   c+=tint(k*.17+x*.3+turn*.03)*line(abs(p.y-y),.0035)*(.7+.3*beat);}return c*loud;`},
Rain:{keep:.985,from:'float c=floor(p.x*60.);return p+vec2(0,s*(.004+.009*hash(vec2(c,3.))));',
  light:`float c=floor(p.x*60.),x=abs(fract(p.x*60.)-.5),n=60.*size.x/size.y,e=spec(clamp(abs(c+.5)/n*2.,0.,1.)),on=step(hash(vec2(c,floor(turn*9.))),e*.7);
   vec3 k=tint(abs(c)/n+turn*.02);return k*on*(.35+.65*e)*1.3*step(.465,p.y)*smoothstep(.45,.2,x)+k*line(abs(p.y+.485),.006)*e*smoothstep(.45,.3,x);`},
Starburst:{keep:.975,from:'return turned(p*(1.-.032*s*(.6+1.6*low)),.002*s);',
  light:`float r=length(p),a=atan(p.y,p.x)/PI,c=floor((a+1.)*48.),t=abs((c+.5)/48.-1.),e=spec(t*.85),n=e*step(hash(vec2(c,floor(turn*11.))),.15+e*.7),w=abs(fract((a+1.)*48.)-.5);
   vec3 k=tint(t*.6+turn*.03);return k*smoothstep(.45,.15,w)*step(abs(r-.055),.018)*n*1.6+tint(t+.5+turn*.03)*line(abs(r-.03),.003)*beat*loud*.8;`}};
const VISUAL_HEAD=`uniform sampler2D prev,sound;uniform vec2 size;uniform float turn,low,mid,high,loud,beat,s,keep,hue;const float PI=3.14159265;
float spec(float f){return texture(sound,vec2(.002+f*.996,.5)).r;}float wave(float t){return texture(sound,vec2(t,.5)).g;}
float line(float d,float w){return smoothstep(w+1.5/size.y,w*.3,d);}float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
vec2 turned(vec2 p,float a){float c=cos(a),d=sin(a);return vec2(c*p.x-d*p.y,d*p.x+c*p.y);}vec3 tint(float h){return .5+.5*cos(6.2832*(h+hue+vec3(0,.33,.67)));}
`;
/* new light goes over the old like on a photograph: it gets brighter, never more than white */
for(const[name,v]of Object.entries(VISUALS))SHADERS['visual '+name]=VISUAL_HEAD+`vec2 from(vec2 p){${v.from}}vec3 light(vec2 p){${v.light}}
void main(){vec2 a=vec2(size.x/size.y,1),p=(uv-.5)*a,q=from(p)/a+.5;vec2 in_=step(vec2(0),q)*step(q,vec2(1));vec3 old=max(texture(prev,q).rgb*keep-.004,0.)*in_.x*in_.y,c=clamp(light(p),0.,1.);color=vec4(old+c*(1.-old),1);}`;
SHADERS.shown=`uniform sampler2D src;void main(){vec2 p=uv-.5;vec3 c=texture(src,uv).rgb;color=vec4(c*(1.15-dot(p,p)*.6),1);}`;

{let box,canvas,which,G=null,sound,old,next,shown=false,going=0,then=0,rested=0,frames=0,name='',since=0,turn=0,hue=0,top=-30,wanted=false,guest=null,home=null;const NAMES=Object.keys(VISUALS),BINS=512,PIXELS=6e5,F=new Float32Array(4096),T=new Float32Array(8192),S=new Float32Array(BINS*4),bins=new Float64Array(BINS),smooth=new Float32Array(BINS);let beat;
  const visuals=HD.visuals={every:30,stats:()=>({shown,name,frames})};
  const other=(now=performance.now())=>{const all=NAMES.filter(n=>n!==name);name=all[Math.floor(Math.random()*all.length)];since=now};
  const choose=()=>{const c=which.value;if(c==='all')other();else name=NAMES.find(n=>n.toLowerCase()===c)};
  const part=(a,b)=>{let m=0;for(let i=a;i<b;i++)m+=smooth[i];return m/(b-a)};
  /* the sound of now: 512 steps from 30 Hz to 16 kHz, next to the loudest of the last seconds, and the wave from a place where it rises */
  const listen=dt=>{const a=snd.analyser,bin=snd.context.sampleRate/a.fftSize;a.getFloatFrequencyData(F);a.getFloatTimeDomainData(T);let most=-200;
    for(let i=0;i<BINS;i++){const f=30*(16000/30)**(i/BINS)/bin,g=30*(16000/30)**((i+1)/BINS)/bin;let v;if(g-f<1){const k=Math.floor(f);v=F[k]+(F[k+1]-F[k])*(f-k)}else{v=-200;for(let k=Math.floor(f);k<g&&k<4096;k++)if(F[k]>v)v=F[k]}v=Math.max(-140,v+i/BINS*18)||-140;bins[i]=v;if(v>most)most=v}
    top=Math.max(most,top-dt*3,-70);beat.update(bins,dt);let from=0;for(let i=1;i<4096;i++)if(T[i-1]<0&&T[i]>=0){from=i;break}let peak=.02;for(let i=0;i<4096;i++)peak=Math.max(peak,Math.abs(T[from+i]));
    for(let i=0;i<BINS;i++){const v=Math.max(0,Math.min(1,(bins[i]-top+48)/48));smooth[i]=Math.max(v,smooth[i]-dt*2.5);S[4*i]=smooth[i]*smooth[i];S[4*i+1]=T[from+i*4]/peak}};
  const size=()=>{const r=devicePixelRatio,W=Math.round(box.clientWidth*r),H=Math.round(box.clientHeight*r);if(!W||!H)return false;if(canvas.width!==W||canvas.height!==H||!old){canvas.width=W;canvas.height=H;const k=Math.min(1,Math.sqrt(PIXELS/W/H)),w=Math.max(2,Math.round(W*k)),h=Math.max(2,Math.round(H*k));G.free(old);G.free(next);old=G.target(w,h);next=G.target(w,h);const{gl}=G;for(const t of[old,next]){G.to(t);gl.clearColor(0,0,0,1);gl.clear(gl.COLOR_BUFFER_BIT)}}return true};
  const frame=now=>{going=0;if(!shown||!G||!box.isConnected||!guest&&!HD.ui.shown('spectrum'))return;if(G.gl.isContextLost())return fail();if(sounding())rested=0;else if((rested||=now)&&now-rested>1500)return;going=requestAnimationFrame(frame);if(!size())return;
    const dt=Math.min(.05,Math.max(.001,(now-then)/1000)),calm=less.matches;then=now;listen(dt);const due=since+visuals.every*1000;if(which.value==='all'&&now>due&&(beat.hit||now>due+8e3))other(now);
    const low=part(0,170),mid=part(170,370),high=part(370,BINS),loud=Math.min(1,(low+mid+high)*.8);turn+=dt*(calm?.3:.6+low*1.4);hue=(hue+dt*.012)%1;
    const{gl}=G,step_=dt*60*(calm?.35:1);try{gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,sound);gl.texSubImage2D(gl.TEXTURE_2D,0,0,0,BINS,1,gl.RGBA,gl.FLOAT,S);gl.disable(gl.BLEND);G.to(next);
      G.draw('visual '+name,{prev:old.t,sound,size:[next.w,next.h],turn,low,mid,high,loud,beat:calm?0:beat.pulse,s:step_,keep:VISUALS[name].keep**step_,hue});G.to(null);G.draw('shown',{src:next.t});[old,next]=[next,old];frames++}catch(e){return fail(e)}};
  const run=()=>{if(shown&&!going){then=performance.now();rested=0;going=requestAnimationFrame(frame)}};
  const fail=e=>{if(e)console.warn(e);G=old=next=null;shown=false;if(guest){visuals.lend(null);HD.say('This graphics chip cannot draw the visuals.');if(!wanted)return}wanted=false;view.stop('bars');HD.say('This graphics chip cannot draw the visuals, so here are the bars.')};
  visuals.build=(body,kind)=>{which=el('select',null,null,'which');kind.after(which);which.setAttribute('aria-label','Visual');which.hidden=true;el('option','All by turns',which).value='all';for(const n of NAMES)el('option',n,which).value=n.toLowerCase();const whichOf=()=>{which.value=setting('visual','all');if(!which.value)which.value='all'};whichOf();HD.on('look',()=>{const was=which.value;whichOf();if(which.value!==was){choose();run()}});
    which.onchange=()=>{setSetting('visual',which.value==='all'?undefined:which.value);choose();run()};choose();
    box=el('div',null,body,'live vis');box.hidden=true;canvas=el('canvas',null,box);canvas.setAttribute('role','img');canvas.setAttribute('aria-label','Moving picture made from the music');canvas.onclick=()=>{if(which.value==='all'){other();run()}};
    canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();if(shown&&G)fail()});new ResizeObserver(run).observe(box)};
  /* for a while it is behind something else, such as the words of a song (8e-lyrics.js). null brings it back */
  visuals.lend=to=>{if(to===guest)return;if(to){made('spectrum');/* its panel may not have been seen yet */home??=[box.parentNode,box.nextSibling];guest=to;to.prepend(box)}else{guest=null;home[0].insertBefore(box,home[1])}old=null;visuals.see(wanted)};
  visuals.see=yes=>{wanted=!!yes;yes=(wanted||!!guest)&&snd.on;box.hidden=!yes;which.hidden=!wanted||!snd.on;if(yes&&!G){try{G=graphics(canvas);if(G){const{gl}=G;sound=G.texture(BINS,1,gl.RGBA16F,gl.RGBA,gl.FLOAT,true);old=next=null;beat=DSP.features(60)}}catch(e){console.warn(e);G=null}if(!G)return fail()}
    if(yes&&!shown)since=performance.now();shown=yes;run()}}
