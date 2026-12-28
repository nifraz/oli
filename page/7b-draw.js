/* ---- drawing with the graphics chip ---- the history is kept in textures: a row of texels is one moment, along it lie the
   frequencies, and the two channels are its red and green. A piece holds 1,024 moments, and pieces are made as they are needed */
const ROWS=1024,PIECE=1024;
const FULL=`#version 300 es
uniform vec4 box;out vec2 uv;void main(){vec2 p=vec2(gl_VertexID&1,gl_VertexID>>1);uv=p;gl_Position=vec4((box.xy+p*box.zw)*2.-1.,0,1);}`;
const SHADERS={
/* one pane of the scrolling picture. at: the moment at the newest edge, counted from the start of the piece. span: moments across.
   tilt: dB added for each octave above 1 kHz. axis: its lowest and highest frequency, and 1 when it is straight. What was silent stays dark. turned: the frequencies lie
   from left to right, and time goes down. side: 0, 1, or 2 for the louder of both. wide: pixels along time, tall: along the frequencies */
gram:`uniform highp sampler2D piece,ends,lut;uniform float at,span,left,side,tall,wide,filled,clear,tilt,turned;uniform vec3 axis;float pick(vec4 v){return side>1.5?max(v.r,v.g):v[int(side)];}
float level(int m,float f){float k=float(${ROWS})/tall;if(k<=1.){float p=f*float(${ROWS})-.5,q=floor(p);ivec2 a=ivec2(clamp(int(q),0,${ROWS - 1}),m),b=ivec2(clamp(int(q)+1,0,${ROWS - 1}),m);return mix(pick(texelFetch(piece,a,0)),pick(texelFetch(piece,b,0)),p-q);}
 int from=int((f-.5/tall)*float(${ROWS})),n=min(6,int(ceil(k)));float v=0.;for(int i=0;i<n;i++)v=max(v,pick(texelFetch(piece,ivec2(clamp(from+i,0,${ROWS - 1}),m),0)));return v;}
float more=0.;float ramp(int m,float f){vec2 e=texelFetch(ends,ivec2(0,m),0).rg;float v=level(m,f);return v<=0.?0.:clamp((v*127.5-127.5+more-e.x)/max(e.y-e.x,1.),0.,1.);}
void main(){vec2 q=turned>.5?vec2(1.-uv.y,uv.x):uv;more=tilt*log2(max(axis.z>.5?mix(axis.x,axis.y,q.y):axis.x*pow(axis.y/max(axis.x,1.),q.y),20.)/1000.);float age=(left>.5?q.x:1.-q.x)*span,m=at-age,t;if(m<-.5||m>=filled-.5)discard;float per=span/wide;
 if(per<=1.){float a=floor(m);int i=int(max(a,0.)),j=int(min(a+1.,filled-1.));t=mix(ramp(i,q.y),ramp(j,q.y),clamp(m-a,0.,1.));}
 else{t=0.;float s=max(1.,per/8.);for(float k=0.;k<per;k+=s){int i=int(m+.5-k);if(i>=0)t=max(t,ramp(i,q.y));}}
 vec3 c=texture(lut,vec2((t*255.+.5)/256.,.5)).rgb;color=vec4(c,mix(1.,smoothstep(.02,.4,t),clear));}`,
/* the levels now, as bars, small lamps or a line, with the peak, the average and the held average */
curve:`uniform highp sampler2D bars,lut;uniform float side,flip,wide,tall,n,kind,turned,thick;uniform vec4 show;
vec3 pal(float t){return texture(lut,vec2((t*255.+.5)/256.,.5)).rgb;}float get(float i,int row){vec4 v=texelFetch(bars,ivec2(int(clamp(i,0.,n-1.)),row),0);return side>1.5?max(v.r,v.g):v[int(side)];}
float smoothed(int row){float p=(turned>.5?uv.x:uv.y)*n-.5,i=floor(p);return mix(get(i,row),get(i+1.,row),p-i);}
void main(){vec2 q=turned>.5?uv.yx:uv;float x=flip>.5?1.-q.x:q.x,i=floor(q.y*n),px=tall/n,in_=fract(q.y*n)*px;vec4 c=vec4(0);bool bar=kind<1.5&&in_<px-1.;
 if(kind<.5){float t=get(i,0);if(bar&&x<t)c=vec4(pal(max(t,.12)),1);}
 else if(kind<1.5){float t=get(i,0),s=x*wide/4.;if(bar&&floor(s)*4./wide<t&&fract(s)<.7)c=vec4(pal(max(x,.12)),1);}
 else{float t=smoothed(0);if(x<t)c=vec4(pal(max(x,.1)),.75);float s=abs(turned>.5?dFdx(t):dFdy(t))*wide,d=abs(x-t)*wide/sqrt(1.+s*s);c=mix(c,vec4(pal(max(t,.45)),1),clamp(thick+.6-d,0.,1.));}
 for(int r=1;r<4;r++){if(show[r]<.5)continue;float t=kind<1.5?get(i,r):smoothed(r),s=kind<1.5?0.:abs(turned>.5?dFdx(t):dFdy(t))*wide,d=abs(x-t)*wide/sqrt(1.+s*s);if(t>.002&&d<thick+.7)c=mix(c,r==1?vec4(.92,.95,1,.9):r==2?vec4(.6,.8,1,.8):vec4(1,.75,.2,1),clamp(thick+.7-d,0.,1.));}
 color=c;}`,
/* light behind the picture: the blurred cover, slow ridges, and rings that leave the middle on the beat */
back:`uniform sampler2D cover,lut;uniform vec2 size;uniform float time,phase,pulse,bright,has;
void main(){vec2 p=(uv-.5)*vec2(size.x/size.y,1);float f=(sin(p.x*15.1+time*.23)+sin(p.x*4.3+p.y*12.2-time*.17)+sin(p.y*18.-p.x*6.7+time*.31))/6.+.5;
 float v=smoothstep(.4,.95,f)*.6+exp(-fract(phase-length(p)*1.6)*7.)*pulse*.35;v*=mix(1.2-uv.y*.8,.4+uv.y*.8,bright);
 vec3 deep=texture(lut,vec2(.35,.5)).rgb,hot=texture(lut,vec2(.8,.5)).rgb,c=texture(lut,vec2(.002,.5)).rgb;
 if(has>.5)c=mix(c,texture(cover,vec2(uv.x,1.-uv.y)).rgb,.38);color=vec4(c+mix(deep,hot,clamp(v*2.,0.,1.))*clamp(v,0.,1.)*.55,1);}`,
/* the glow: what is bright, made small (every pixel counts, also those of a thin line), blurred, and laid over the picture. It falls on the dark around it: what is bright already keeps its colour */
bright:`uniform sampler2D src;uniform vec2 px;void main(){vec3 c=vec3(0);for(int i=0;i<16;i++){vec3 s=texture(src,uv+px*(vec2(i&3,i>>2)*2.-3.)).rgb;c+=s*clamp(.55*(s.r+s.g+s.b)-.38,0.,1.);}color=vec4(c*.075,1);}`,
blur:`uniform sampler2D src;uniform vec2 px;void main(){color=texture(src,uv)*.227027;float w[4]=float[4](.1945946,.1216216,.0540541,.0162162);for(int i=0;i<4;i++){vec2 o=px*float(i+1);color+=(texture(src,uv+o)+texture(src,uv-o))*w[i];}}`,
over:`uniform sampler2D src,glow;uniform float much;void main(){vec3 c=texture(src,uv).rgb;color=vec4(c+texture(glow,uv).rgb*much*.8*(1.-smoothstep(.1,.7,max(c.r,max(c.g,c.b)))),1);}`,
/* the stereo scope: its light fades with time, and new light is added */
flat:`uniform vec4 tint;void main(){color=tint;}`,
show:`uniform sampler2D src;uniform vec3 tint;void main(){float v=texture(src,uv).r;color=vec4(tint*(1.-exp(-v*1.6)),1);}`};
const LINE=`#version 300 es
in vec4 ends;uniform vec2 size;out float off;void main(){vec2 a=ends.xy,b=ends.zw,d=b-a;float l=length(d);d=l>1e-5?d/l:vec2(1,0);vec2 n=vec2(-d.y,d.x);float s=float(gl_VertexID&1)*2.-1.,e=float(gl_VertexID>>1);off=s*1.5;vec2 p=mix(a,b,e)+d*(e*2.-1.)*.75+n*s*1.5;gl_Position=vec4(p/size*2.-1.,0,1);}`;
/* the history as mountains: a ridge for every so many moments, the newest in front, and each hides what is behind it. two: left and right from the middle */
const LAND=`#version 300 es
precision highp float;precision highp int;uniform highp sampler2D piece,ends;uniform float first,every,at,span,count,tilt,two,tall;uniform vec3 axis;uniform vec4 area;out vec2 uv;out vec3 more;
void main(){int k=gl_VertexID>>1;float x=float(k)/(count-1.),f=two>.5?abs(x*2.-1.):x,m=first+float(gl_InstanceID)*every,age=clamp((at-m)/span,0.,1.),v=0.,wide=float(${ROWS})/count*(two>.5?2.:1.);
 int from=int(f*float(${ROWS})-wide*.5),n=clamp(int(ceil(wide)),1,6);for(int j=0;j<2;j++)for(int i=0;i<n;i++){vec4 e=texelFetch(piece,ivec2(clamp(from+i,0,${ROWS - 1}),max(int(m)-j,0)),0);v=max(v,two<.5?max(e.r,e.g):x<.5?e.r:e.g);}
 float hz=axis.z>.5?mix(axis.x,axis.y,f):axis.x*pow(axis.y/max(axis.x,1.),f);vec2 e=texelFetch(ends,ivec2(0,int(m)),0).rg;float t=v<=0.?0.:clamp((v*127.5-127.5+tilt*log2(max(hz,20.)/1000.)-e.x)/max(e.y-e.x,1.),0.,1.);
 float s=1./(1.+age*1.1),up=(1.-s)/(1.-1./2.1)*.66,h=t*t*.42*s*smoothstep(0.,1.,(at-m)/every),top=float(gl_VertexID&1);uv=vec2(t,top);more=vec3((1.-top)*h*tall,age,h*tall);
 vec2 p=area.xy+area.zw*vec2(.5+(x-.5)*s,up+top*h);gl_Position=vec4(p*2.-1.,0,1);}`;
const LAND_LIGHT=`uniform sampler2D lut;uniform vec3 ground;uniform float thick;in vec3 more;vec3 pal(float t){return texture(lut,vec2((t*255.+.5)/256.,.5)).rgb;}
void main(){float d=more.x/max(1.,length(vec2(dFdx(more.x),dFdy(more.x))));vec3 c=mix(ground,pal(uv.x*uv.y),.45);c=mix(c,pal(max(uv.x,.3)),clamp(thick+.6-d,0.,1.));color=vec4(mix(c,ground,more.y*.75),1);}`;
const TRACE=`in float off;uniform float light;void main(){color=vec4(light*clamp(1.5-abs(off),0.,1.));}`;

/* the graphics context of a canvas, or null when there is none */
function graphics(canvas){const gl=canvas.getContext('webgl2',{alpha:false,antialias:false,depth:false,stencil:false});if(!gl)return null;const G={gl,programs:{}};
  const compile=(vs,fs)=>{const p=gl.createProgram();for(const[t,s]of[[gl.VERTEX_SHADER,vs],[gl.FRAGMENT_SHADER,'#version 300 es\nprecision highp float;precision highp int;in vec2 uv;out vec4 color;\n'+fs]]){const o=gl.createShader(t);gl.shaderSource(o,vs===LINE&&t!==gl.VERTEX_SHADER?s.replace('in vec2 uv;',''):s);gl.compileShader(o);gl.attachShader(p,o)}
    gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS)&&!gl.isContextLost())throw Error('shader: '+gl.getProgramInfoLog(p)+gl.getAttachedShaders(p).map(s=>gl.getShaderInfoLog(s)).join(' '));
    const at={};for(let i=0,n=gl.getProgramParameter(p,gl.ACTIVE_UNIFORMS)||0;i<n;i++){const u=gl.getActiveUniform(p,i);at[u.name.replace('[0]','')]=[gl.getUniformLocation(p,u.name),u.type]}return{p,at}};
  G.program=name=>G.programs[name]??=name==='trace'?compile(LINE,TRACE):name==='land'?compile(LAND,LAND_LIGHT):compile(FULL,SHADERS[name]);
  G.texture=(w,h,inside,format,type,smooth,data=null)=>{const t=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,t);gl.texImage2D(gl.TEXTURE_2D,0,inside,w,h,0,format,type,data);const f=smooth?gl.LINEAR:gl.NEAREST;for(const[k,v]of[[gl.TEXTURE_MIN_FILTER,f],[gl.TEXTURE_MAG_FILTER,f],[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE]])gl.texParameteri(gl.TEXTURE_2D,k,v);return t};
  G.target=(w,h,exact)=>{const t=exact?G.texture(w,h,gl.R16F,gl.RED,gl.HALF_FLOAT,true):G.texture(w,h,gl.RGBA8,gl.RGBA,gl.UNSIGNED_BYTE,true),f=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,f);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,t,0);return{t,f,w,h}};
  G.free=t=>{if(t){gl.deleteTexture(t.t);gl.deleteFramebuffer(t.f)}};
  G.to=t=>{gl.bindFramebuffer(gl.FRAMEBUFFER,t?t.f:null);gl.viewport(0,0,G.w=t?t.w:canvas.width,G.h=t?t.h:canvas.height)};
  /* values: numbers, lists or textures. box: x, y, width, height in pixels from the top left, or nothing for all of it */
  G.use=(name,values)=>{const{p,at}=G.program(name);gl.useProgram(p);let unit=0;for(const k in values){const u=at[k],v=values[k];if(!u)continue;const[where,type]=u;if(type===gl.SAMPLER_2D){gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(gl.TEXTURE_2D,v);gl.uniform1i(where,unit++)}else if(typeof v==='number')gl.uniform1f(where,v);else gl['uniform'+v.length+'fv'](where,v)}return at};
  G.draw=(name,values,box)=>{const at=G.use(name,values),[x,y,w,h]=box||[0,0,G.w,G.h];gl.uniform4f(at.box[0],x/G.w,1-(y+h)/G.h,w/G.w,h/G.h);gl.drawArrays(gl.TRIANGLE_STRIP,0,4)};
  return G}

/* the scrolling picture on a canvas */
function picture(canvas){const G=graphics(canvas);if(!G)return null;const{gl}=G,pieces=new Map(),spare=[];gl.pixelStorei(gl.UNPACK_ALIGNMENT,1);if(!gl.getExtension('EXT_color_buffer_float'))G.plain=true;
  const lut=G.texture(256,1,gl.RGBA8,gl.RGBA,gl.UNSIGNED_BYTE,true),bars=G.texture(ROWS,4,gl.RG32F,gl.RG,gl.FLOAT,false),reader=gl.createFramebuffer();let ground=[0,0,0],cover=null,scene,small,small2,wide=0,tall=0;
  const piece=n=>{let p=pieces.get(n);if(!p){p=spare.pop()||{t:G.texture(ROWS,PIECE,gl.RG8,gl.RG,gl.UNSIGNED_BYTE,false),e:G.texture(1,PIECE,gl.RG32F,gl.RG,gl.FLOAT,false)};p.filled=0;pieces.set(n,p)}return p};
  return{G,canvas,lost:()=>gl.isContextLost(),get pieces(){return pieces.size+spare.length},
    /* 256 colours, from the quietest to the loudest */
    colours(c){ground=[c[0]/255,c[1]/255,c[2]/255];gl.bindTexture(gl.TEXTURE_2D,lut);gl.texSubImage2D(gl.TEXTURE_2D,0,0,0,256,1,gl.RGBA,gl.UNSIGNED_BYTE,c)},
    cover(image){if(cover)gl.deleteTexture(cover);cover=null;if(!image)return;cover=G.texture(1,1,gl.RGBA8,gl.RGBA,gl.UNSIGNED_BYTE,true,new Uint8Array(4));gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA8,gl.RGBA,gl.UNSIGNED_BYTE,image)},
    /* moments from number "first" on: ROWS x 2 bytes for each, and the quietest and loudest level to show */
    put(first,n,levels,ends){for(let i=0;i<n;){const at=first+i,k=at%PIECE,m=Math.min(n-i,PIECE-k),p=piece(Math.floor(at/PIECE));gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,p.t);gl.texSubImage2D(gl.TEXTURE_2D,0,0,k,ROWS,m,gl.RG,gl.UNSIGNED_BYTE,levels,i*ROWS*2);
        gl.bindTexture(gl.TEXTURE_2D,p.e);gl.texSubImage2D(gl.TEXTURE_2D,0,0,k,1,m,gl.RG,gl.FLOAT,ends,i*2);p.filled=k+m;i+=m}},
    /* lets go of everything before a moment */
    forget(before){for(const[n,p]of pieces)if((n+1)*PIECE<=before){pieces.delete(n);spare.push(p)}},
    /* the two levels in dB at a moment and a place on the axis, or null */
    level(moment,row){const p=pieces.get(Math.floor(moment/PIECE)),k=moment%PIECE;if(!p||k>=p.filled||moment<0)return null;gl.bindFramebuffer(gl.FRAMEBUFFER,reader);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,p.t,0);const o=new Uint8Array(4);gl.readPixels(Math.max(0,Math.min(ROWS-1,row)),k,1,1,gl.RGBA,gl.UNSIGNED_BYTE,o);return[o[0]/2-127.5,o[1]/2-127.5]},
    /* panes: {x, y, w, h, side, left: the newest is at its left, or at its top when turned}. curves: {x, y, w, h, side, flip, turned}. land: {x, y, w, h, two} */
    draw({panes,curves,land,at,span,n,levels,show,kind,glow,back,axis,tilt,thick=1}){const W=canvas.width,H=canvas.height,scale=[axis.fmin,axis.fmax,axis.scale==='linear'?1:0];
      if(glow&&(wide!==W||tall!==H)){for(const t of[scene,small,small2])G.free(t);scene=G.target(W,H);small=G.target(Math.max(1,W>>3),Math.max(1,H>>3));small2=G.target(small.w,small.h);wide=W;tall=H}
      gl.bindTexture(gl.TEXTURE_2D,bars);gl.texSubImage2D(gl.TEXTURE_2D,0,0,0,ROWS,4,gl.RG,gl.FLOAT,levels);G.to(glow?scene:null);gl.disable(gl.BLEND);
      gl.clearColor(...ground,1);gl.clear(gl.COLOR_BUFFER_BIT);if(back)G.draw('back',{...back,cover:cover||lut,has:cover?1:0,lut,size:[W,H]});
      gl.enable(gl.BLEND);gl.blendFuncSeparate(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA,gl.ONE,gl.ONE);
      for(const p of panes){const oldest=at-span,from=Math.floor(Math.max(0,oldest)/PIECE),to=Math.floor((at+.5)/PIECE);for(let k=from;k<=to;k++){const q=pieces.get(k);if(!q)continue;
          /* only the part of the pane that this piece covers */
          const a0=Math.max(0,at-(k*PIECE+q.filled)),a1=Math.min(span,at-k*PIECE+1);if(a1<=a0)continue;gl.enable(gl.SCISSOR_TEST);const l=p.turned?p.h:p.w,x0=p.left?a0/span*l:l-a1/span*l,w=(a1-a0)/span*l;if(p.turned)gl.scissor(p.x,Math.floor(H-p.y-x0-w)-1,p.w,Math.ceil(w)+2);else gl.scissor(Math.floor(p.x+x0)-1,H-p.y-p.h,Math.ceil(w)+2,p.h);
          G.draw('gram',{piece:q.t,ends:q.e,lut,at:at-k*PIECE,span,left:p.left?1:0,side:p.side,turned:p.turned?1:0,tall:p.turned?p.w:p.h,wide:p.turned?p.h:p.w,filled:q.filled,clear:back?1:0,tilt,axis:scale},[p.x,p.y,p.w,p.h]);gl.disable(gl.SCISSOR_TEST)}}
      for(const c of curves)G.draw('curve',{bars,lut,side:c.side,flip:c.flip?1:0,turned:c.turned?1:0,wide:c.turned?c.h:c.w,tall:c.turned?c.w:c.h,n,kind,show,thick},[c.x,c.y,c.w,c.h]);
      gl.disable(gl.BLEND);
      if(land){const every=Math.max(1,Math.round(span/80)),count=Math.min(512,Math.max(64,Math.round(land.w/3))),oldest=Math.max(0,at-span);for(let k=Math.floor(oldest/PIECE);k<=Math.floor(at/PIECE);k++){const q=pieces.get(k);if(!q)continue;
          const from=Math.ceil(Math.max(oldest,k*PIECE)/every)*every,to=Math.min(at,k*PIECE+q.filled-1),rows=Math.floor((to-from)/every)+1;if(rows<1)continue;
          G.use('land',{piece:q.t,ends:q.e,lut,first:from-k*PIECE,every,at:at-k*PIECE,span,count,tilt,two:land.two?1:0,tall:land.h,axis:scale,ground,thick,area:[land.x/W,1-(land.y+land.h)/H,land.w/W,land.h/H]});gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,2*count,rows)}}
      if(!glow)return;
      G.to(small);G.draw('bright',{src:scene.t,px:[1/W,1/H]});for(let i=0;i<2;i++){G.to(small2);G.draw('blur',{src:small.t,px:[1/small.w,0]});G.to(small);G.draw('blur',{src:small2.t,px:[0,1/small.h]})}
      G.to(null);G.draw('over',{src:scene.t,glow:small.t,much:1})}}}

