/* ---- drawing with the graphics chip ---- the history is kept in textures: a row of texels is one moment, along it lie the
   frequencies, and the two channels are its red and green. A piece holds 1,024 moments, and pieces are made as they are needed */
const ROWS=1024,PIECE=1024;
const FULL=`#version 300 es
uniform vec4 box;out vec2 uv;void main(){vec2 p=vec2(gl_VertexID&1,gl_VertexID>>1);uv=p;gl_Position=vec4((box.xy+p*box.zw)*2.-1.,0,1);}`;
const SHADERS={
/* one pane of the scrolling picture. at: the moment at the newest edge, counted from the start of the piece. span: moments across */
gram:`uniform highp sampler2D piece,ends,lut;uniform float at,span,left,side,tall,wide,filled,clear;
float level(int m,float f){float k=float(${ROWS})/tall;int c=int(side);if(k<=1.){float p=f*float(${ROWS})-.5,q=floor(p);ivec2 a=ivec2(clamp(int(q),0,${ROWS - 1}),m),b=ivec2(clamp(int(q)+1,0,${ROWS - 1}),m);return mix(texelFetch(piece,a,0)[c],texelFetch(piece,b,0)[c],p-q);}
 int from=int((f-.5/tall)*float(${ROWS})),n=min(6,int(ceil(k)));float v=0.;for(int i=0;i<n;i++)v=max(v,texelFetch(piece,ivec2(clamp(from+i,0,${ROWS - 1}),m),0)[c]);return v;}
float ramp(int m,float f){vec2 e=texelFetch(ends,ivec2(0,m),0).rg;return clamp((level(m,f)*127.5-127.5-e.x)/max(e.y-e.x,1.),0.,1.);}
void main(){float age=(left>.5?uv.x:1.-uv.x)*span,m=at-age,t;if(m<-.5||m>=filled-.5)discard;float per=span/wide;
 if(per<=1.){float a=floor(m);int i=int(max(a,0.)),j=int(min(a+1.,filled-1.));t=mix(ramp(i,uv.y),ramp(j,uv.y),clamp(m-a,0.,1.));}
 else{t=0.;float s=max(1.,per/8.);for(float k=0.;k<per;k+=s){int i=int(m+.5-k);if(i>=0)t=max(t,ramp(i,uv.y));}}
 vec3 c=texture(lut,vec2((t*255.+.5)/256.,.5)).rgb;color=vec4(c,mix(1.,smoothstep(.02,.4,t),clear));}`,
/* the levels now, as bars, small lamps or a line, with the peak, the average and the held average */
curve:`uniform highp sampler2D bars,lut;uniform float side,flip,wide,tall,n,kind;uniform vec4 show;
vec3 pal(float t){return texture(lut,vec2((t*255.+.5)/256.,.5)).rgb;}float get(float i,int row){return texelFetch(bars,ivec2(int(clamp(i,0.,n-1.)),row),0)[int(side)];}
float smoothed(int row){float p=uv.y*n-.5,i=floor(p);return mix(get(i,row),get(i+1.,row),p-i);}
void main(){float x=flip>.5?1.-uv.x:uv.x,i=floor(uv.y*n),px=tall/n,in_=fract(uv.y*n)*px;vec4 c=vec4(0);bool bar=kind<1.5&&in_<px-1.;
 if(kind<.5){float t=get(i,0);if(bar&&x<t)c=vec4(pal(max(t,.12)),1);}
 else if(kind<1.5){float t=get(i,0),s=x*wide/4.;if(bar&&floor(s)*4./wide<t&&fract(s)<.7)c=vec4(pal(max(x,.12)),1);}
 else{float t=smoothed(0);if(x<t)c=vec4(pal(max(x,.1)),.75);float s=abs(dFdy(t))*wide,d=abs(x-t)*wide/sqrt(1.+s*s);c=mix(c,vec4(pal(max(t,.45)),1),clamp(1.6-d,0.,1.));}
 for(int r=1;r<4;r++){if(show[r]<.5)continue;float t=bar||kind<1.5?get(i,r):smoothed(r);float d=abs(x-t)*wide;if(t>.002&&d<1.2)c=mix(c,r==1?vec4(.92,.95,1,.9):r==2?vec4(.6,.8,1,.8):vec4(1,.75,.2,1),clamp(1.7-d,0.,1.));}
 color=c;}`,
/* light behind the picture: the blurred cover, slow ridges, and rings that leave the middle on the beat */
back:`uniform sampler2D cover,lut;uniform vec2 size;uniform float time,phase,pulse,bright,has;
void main(){vec2 p=(uv-.5)*vec2(size.x/size.y,1);float f=(sin(p.x*15.1+time*.23)+sin(p.x*4.3+p.y*12.2-time*.17)+sin(p.y*18.-p.x*6.7+time*.31))/6.+.5;
 float v=smoothstep(.4,.95,f)*.6+exp(-fract(phase-length(p)*1.6)*7.)*pulse*.35;v*=mix(1.2-uv.y*.8,.4+uv.y*.8,bright);
 vec3 deep=texture(lut,vec2(.35,.5)).rgb,hot=texture(lut,vec2(.8,.5)).rgb,c=texture(lut,vec2(.002,.5)).rgb;
 if(has>.5)c=mix(c,texture(cover,vec2(uv.x,1.-uv.y)).rgb,.38);color=vec4(c+mix(deep,hot,clamp(v*2.,0.,1.))*clamp(v,0.,1.)*.55,1);}`,
/* the glow: what is bright, made small, blurred, and laid over the picture */
bright:`uniform sampler2D src;uniform vec2 px;void main(){vec3 c=vec3(0);for(int i=0;i<4;i++)c+=texture(src,uv+px*(vec2(i&1,i>>1)*4.-2.)).rgb*.25;float a=clamp(.55*(c.r+c.g+c.b)-.38,0.,1.);color=vec4(c*1.2*a,a);}`,
blur:`uniform sampler2D src;uniform vec2 px;void main(){color=texture(src,uv)*.227027;float w[4]=float[4](.1945946,.1216216,.0540541,.0162162);for(int i=0;i<4;i++){vec2 o=px*float(i+1);color+=(texture(src,uv+o)+texture(src,uv-o))*w[i];}}`,
over:`uniform sampler2D src,glow;uniform float much;void main(){vec4 g=texture(glow,uv)*much;color=vec4(texture(src,uv).rgb*(1.-g.a*.35)+g.rgb*.8,1);}`,
/* the stereo scope: its light fades with time, and new light is added */
flat:`uniform vec4 tint;void main(){color=tint;}`,
show:`uniform sampler2D src;uniform vec3 tint;void main(){float v=texture(src,uv).r;color=vec4(tint*(1.-exp(-v*1.6)),1);}`};
const LINE=`#version 300 es
in vec4 ends;uniform vec2 size;out float off;void main(){vec2 a=ends.xy,b=ends.zw,d=b-a;float l=length(d);d=l>1e-5?d/l:vec2(1,0);vec2 n=vec2(-d.y,d.x);float s=float(gl_VertexID&1)*2.-1.,e=float(gl_VertexID>>1);off=s*1.5;vec2 p=mix(a,b,e)+d*(e*2.-1.)*.75+n*s*1.5;gl_Position=vec4(p/size*2.-1.,0,1);}`;
const TRACE=`in float off;uniform float light;void main(){color=vec4(light*clamp(1.5-abs(off),0.,1.));}`;

/* the graphics context of a canvas, or null when there is none */
function graphics(canvas){const gl=canvas.getContext('webgl2',{alpha:false,antialias:false,depth:false,stencil:false});if(!gl)return null;const G={gl,programs:{}};
  const compile=(vs,fs)=>{const p=gl.createProgram();for(const[t,s]of[[gl.VERTEX_SHADER,vs],[gl.FRAGMENT_SHADER,'#version 300 es\nprecision highp float;precision highp int;in vec2 uv;out vec4 color;\n'+fs]]){const o=gl.createShader(t);gl.shaderSource(o,vs===LINE&&t!==gl.VERTEX_SHADER?s.replace('in vec2 uv;',''):s);gl.compileShader(o);gl.attachShader(p,o)}
    gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS)&&!gl.isContextLost())throw Error('shader: '+gl.getProgramInfoLog(p)+gl.getAttachedShaders(p).map(s=>gl.getShaderInfoLog(s)).join(' '));
    const at={};for(let i=0,n=gl.getProgramParameter(p,gl.ACTIVE_UNIFORMS)||0;i<n;i++){const u=gl.getActiveUniform(p,i);at[u.name.replace('[0]','')]=[gl.getUniformLocation(p,u.name),u.type]}return{p,at}};
  G.program=name=>G.programs[name]??=name==='trace'?compile(LINE,TRACE):compile(FULL,SHADERS[name]);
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
    colours(name){const c=DSP.lut(name);ground=[c[0]/255,c[1]/255,c[2]/255];gl.bindTexture(gl.TEXTURE_2D,lut);gl.texSubImage2D(gl.TEXTURE_2D,0,0,0,256,1,gl.RGBA,gl.UNSIGNED_BYTE,c)},
    cover(image){if(cover)gl.deleteTexture(cover);cover=null;if(!image)return;cover=G.texture(1,1,gl.RGBA8,gl.RGBA,gl.UNSIGNED_BYTE,true,new Uint8Array(4));gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA8,gl.RGBA,gl.UNSIGNED_BYTE,image)},
    /* moments from number "first" on: ROWS x 2 bytes for each, and the quietest and loudest level to show */
    put(first,n,levels,ends){for(let i=0;i<n;){const at=first+i,k=at%PIECE,m=Math.min(n-i,PIECE-k),p=piece(Math.floor(at/PIECE));gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,p.t);gl.texSubImage2D(gl.TEXTURE_2D,0,0,k,ROWS,m,gl.RG,gl.UNSIGNED_BYTE,levels,i*ROWS*2);
        gl.bindTexture(gl.TEXTURE_2D,p.e);gl.texSubImage2D(gl.TEXTURE_2D,0,0,k,1,m,gl.RG,gl.FLOAT,ends,i*2);p.filled=k+m;i+=m}},
    /* lets go of everything before a moment */
    forget(before){for(const[n,p]of pieces)if((n+1)*PIECE<=before){pieces.delete(n);spare.push(p)}},
    /* the two levels in dB at a moment and a place on the axis, or null */
    level(moment,row){const p=pieces.get(Math.floor(moment/PIECE)),k=moment%PIECE;if(!p||k>=p.filled||moment<0)return null;gl.bindFramebuffer(gl.FRAMEBUFFER,reader);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,p.t,0);const o=new Uint8Array(4);gl.readPixels(Math.max(0,Math.min(ROWS-1,row)),k,1,1,gl.RGBA,gl.UNSIGNED_BYTE,o);return[o[0]/2-127.5,o[1]/2-127.5]},
    /* panes: {x, y, w, h, side, left: the newest is at its left}. curves: {x, y, w, h, side, flip} */
    draw({panes,curves,at,span,n,levels,show,kind,glow,back}){const W=canvas.width,H=canvas.height;
      if(glow&&(wide!==W||tall!==H)){for(const t of[scene,small,small2])G.free(t);scene=G.target(W,H);small=G.target(Math.max(1,W>>3),Math.max(1,H>>3));small2=G.target(small.w,small.h);wide=W;tall=H}
      gl.bindTexture(gl.TEXTURE_2D,bars);gl.texSubImage2D(gl.TEXTURE_2D,0,0,0,ROWS,4,gl.RG,gl.FLOAT,levels);G.to(glow?scene:null);gl.disable(gl.BLEND);
      gl.clearColor(...ground,1);gl.clear(gl.COLOR_BUFFER_BIT);if(back)G.draw('back',{...back,cover:cover||lut,has:cover?1:0,lut,size:[W,H]});
      gl.enable(gl.BLEND);gl.blendFuncSeparate(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA,gl.ONE,gl.ONE);
      for(const p of panes){const oldest=at-span,from=Math.floor(Math.max(0,oldest)/PIECE),to=Math.floor((at+.5)/PIECE);for(let k=from;k<=to;k++){const q=pieces.get(k);if(!q)continue;
          /* only the part of the pane that this piece covers */
          const a0=Math.max(0,at-(k*PIECE+q.filled)),a1=Math.min(span,at-k*PIECE+1);if(a1<=a0)continue;gl.enable(gl.SCISSOR_TEST);const x0=p.left?p.x+a0/span*p.w:p.x+p.w-a1/span*p.w,w=(a1-a0)/span*p.w;gl.scissor(Math.floor(x0)-1,H-p.y-p.h,Math.ceil(w)+2,p.h);
          G.draw('gram',{piece:q.t,ends:q.e,lut,at:at-k*PIECE,span,left:p.left?1:0,side:p.side,tall:p.h,wide:p.w,filled:q.filled,clear:back?1:0},[p.x,p.y,p.w,p.h]);gl.disable(gl.SCISSOR_TEST)}}
      for(const c of curves)G.draw('curve',{bars,lut,side:c.side,flip:c.flip?1:0,wide:c.w,tall:c.h,n,kind,show},[c.x,c.y,c.w,c.h]);
      gl.disable(gl.BLEND);if(!glow)return;
      G.to(small);G.draw('bright',{src:scene.t,px:[1/W,1/H]});for(let i=0;i<2;i++){G.to(small2);G.draw('blur',{src:small.t,px:[1/small.w,0]});G.to(small);G.draw('blur',{src:small2.t,px:[0,1/small.h]})}
      G.to(null);G.draw('over',{src:scene.t,glow:small.t,much:1})}}}

