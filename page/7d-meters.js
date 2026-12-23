/* ---- meters ---- what you hear, in figures: after the levelling and the equaliser, before the volume slider */
const METERS=[['now','Loudness','over the last 0.4 seconds',' LUFS'],['short','Over 3 s','loudness over the last 3 seconds',' LUFS'],['peak','Peak above it','how far the peaks stand above the loudness. Little means squeezed sound',' dB'],['bal','Balance','which side is louder',''],['corr','Both sides','+1: the same on both. 0: unrelated. Below 0: they cancel each other in mono','']];
/* the stereo scope: the middle goes up and down, a side leans to its side. Its light fades with time */
function scope(canvas){const G=graphics(canvas);if(!G)return null;const{gl}=G,exact=!!gl.getExtension('EXT_color_buffer_float'),buffer=gl.createBuffer(),LIGHT=.16,LINGER=.55;let light=null,big=0,last=[0,0],top=.25;
  return{G,lost:()=>gl.isContextLost(),
    /* chunks: arrays with the left side, then the right. dt: seconds since the last frame. Gives how bright it still is */
    draw(chunks,dt,colour){const W=canvas.width,H=canvas.height;if(!light||light.w!==W||light.h!==H){G.free(light);light=G.target(W,H,exact);G.to(light);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT);big=0}
      let n=0;for(const c of chunks)n+=c.length/2;const p=new Float32Array(2*n+2);p.set(last);let k=2,loud=0;for(const c of chunks){const h=c.length/2;for(let i=0;i<h;i++){const l=c[i],r=c[h+i],a=Math.max(Math.abs(l),Math.abs(r));if(a>loud)loud=a;p[k++]=(r-l)/2;p[k++]=(l+r)/2}}
      top=Math.max(loud,top*Math.exp(-dt/6),.02);const s=.47*Math.min(W,H)*2/2/top;last=[p[2*n],p[2*n+1]];for(let i=0;i<p.length;i+=2){p[i]=W/2+p[i]*s;p[i+1]=H/2+p[i+1]*s}
      const fade=Math.exp(-dt*Math.log(100)/LINGER);big*=fade;G.to(light);gl.enable(gl.BLEND);gl.blendFunc(gl.ZERO,gl.SRC_ALPHA);G.draw('flat',{tint:[0,0,0,fade]});
      if(n&&loud>1e-5){big=1;gl.blendFunc(gl.ONE,gl.ONE);G.use('trace',{size:[W,H],light:LIGHT});const at=gl.getAttribLocation(G.program('trace').p,'ends');gl.bindBuffer(gl.ARRAY_BUFFER,buffer);gl.bufferData(gl.ARRAY_BUFFER,p,gl.STREAM_DRAW);gl.enableVertexAttribArray(at);gl.vertexAttribPointer(at,4,gl.FLOAT,false,8,0);gl.vertexAttribDivisor(at,1);gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,4,n);gl.disableVertexAttribArray(at)}
      gl.disable(gl.BLEND);G.to(null);G.draw('show',{src:light.t,tint:colour});return big}}}
HD.panel('meters','Meters',body=>{const note=toolsNote(body),sorry=el('p','This browser cannot follow the sound.',body,'none'),box=el('div',null,body);box.id='meters';const square=el('div',null,box,'scope'),c=el('canvas',null,square);c.setAttribute('role','img');c.setAttribute('aria-label','Stereo scope');
  for(const t of['L','R'])el('span',t,square,t);const list=el('div',null,box,'list'),rows={};for(const[k,name,about,unit]of METERS){const d=el('div',null,list,k);d.title=name+': '+about;el('span',name,d,'m');const v=el('span','–',d,'num'),b=el('i',null,el('span',null,d,'track'));rows[k]={v,b,unit}}
  let pic,chunks=[],going=0,then=0,m=null,alive=false;const at=(v,lo,hi)=>Math.max(0,Math.min(100,(v-lo)/(hi-lo)*100));
  const set=(k,text,from,to)=>{const r=rows[k];r.v.textContent=text===null?'–':text+r.unit;r.b.style.left=Math.min(from,to)+'%';r.b.style.width=Math.abs(to-from)+'%'},one=v=>v.toFixed(1).replace('-','−');
  const show=()=>{const on=m&&m.m>-69,far=m&&m.s>-60&&m.tp>-90?Math.max(0,m.tp-m.s):null;set('now',on?one(m.m):null,0,on?at(m.m,-60,0):0);set('short',m&&m.s>-69?one(m.s):null,0,m?at(m.s,-60,0):0);set('peak',far===null?null:one(far),0,far===null?0:at(far,0,24));
    const b=m?Math.round(m.bal*100):0;set('bal',on?(b?(b<0?'L ':'R ')+Math.abs(b)+'%':'Middle'):null,50,on?50+b/2:50);const q=on&&(m.corr||Math.abs(b)<100)?m.corr:null;set('corr',q===null?null:(q>0?'+':'')+q.toFixed(2).replace('-','−'),50,q===null?50:50+q*50);rows.corr.b.classList.toggle('bad',q<-.05)};
  const frame=t=>{going=0;if(!alive||!c.isConnected)return;const dt=Math.min(.25,(t-then)/1000||0);then=t;const r=devicePixelRatio,n=Math.round(Math.min(square.clientWidth,square.clientHeight)*r);if(!n||!pic||pic.lost())return;if(c.width!==n)c.width=c.height=n;
    const l=DSP.lut(look_.colours),i=4*204,left=pic.draw(chunks,dt,[l[i]/255,l[i+1]/255,l[i+2]/255]);chunks=[];if(sounding()||left>.004)going=requestAnimationFrame(frame)};
  const run=()=>{if(!going&&alive&&pic){then=performance.now();going=requestAnimationFrame(frame)}};
  tap.listeners.push(d=>{if(!alive||!d.sound)return;chunks.push(d.sound);if(chunks.length>24)chunks=chunks.slice(-24);if(d.meters&&sounding()){m=d.meters;show()}run()});
  const paint=()=>{note.hidden=snd.on;sorry.hidden=!tap.failed||!snd.on;box.hidden=!snd.on||!!tap.failed;alive=snd.on&&!tap.failed&&HD.ui.shown('meters');if(alive&&pic===undefined){try{pic=scope(c)}catch(e){console.warn(e);pic=null}square.hidden=!pic}tap.want('meters',alive);if(!sounding()){m=null;show()}run()};
  HD.on('state',paint);HD.on('layout',paint);tap.troubles.push(()=>paint());return{paint}});
HD.on('tools',()=>HD.refresh('meters'));
