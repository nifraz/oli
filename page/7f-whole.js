/* ---- the picture of the whole song ---- a choice in the Spectrum panel. The same colours, scale and readout as the live view, with the
   sound of the file itself. Made by 7e-song.js */
{let box,canvas,over,x,tip,note,mark,pic,W=0,H=0,R=1,shown=false,plan=null,pointer=null,p=null,put_='',timer,busy=false;
  /* the picture on the scale in use: every step takes the loudest of the saved steps that it covers */
  const fit=axis=>{const e=songAxis(p.rate).edges,n=p.cols,out=new Uint8Array(PIECE*ROWS*2),from=new Uint16Array(ROWS),to=new Uint16Array(ROWS);let k=0;for(let i=0;i<ROWS;i++){while(k<1023&&e[k+1]<=axis.edges[i])k++;let j=k;while(j<1023&&e[j+1]<axis.edges[i+1])j++;from[i]=k;to[i]=j}
    for(let c=0;c<n;c++){const s=c*2048,d=c*ROWS*2;for(let i=0;i<ROWS;i++){let u=0,v=0;for(let j=from[i];j<=to[i];j++){const q=s+2*j;if(p.levels[q]>u)u=p.levels[q];if(p.levels[q+1]>v)v=p.levels[q+1]}out[d+2*i]=u;out[d+2*i+1]=v}}return out};
  /* the levels worth showing, when the treble is lifted */
  const tiltedEnds=(v,tilt)=>{const r=DSP.range(),a=new Float64Array(ROWS);for(let c=0;c<p.cols;c++)for(let s=0;s<2;s++){for(let i=0;i<ROWS;i++){const u=v[(c*ROWS+i)*2+s];a[i]=u?u/2-127.5+tilt[i]:-140}r.observe(a,1)}r.update(1);return[r.floor,r.ceiling]};
  const at=()=>cur&&p?A[live].currentTime/p.seconds:0;
  const paint=()=>{if(!shown||!pic||!snd.on)return;const s=cur,k=s&&whole.of(s);R=devicePixelRatio;const w=Math.round(box.clientWidth*R),h=Math.round(box.clientHeight*R);if(!w||!h)return;
    note.hidden=!!p;canvas.hidden=over.hidden=mark.hidden=!p;if(!p){tip.hidden=true;note.textContent=!s?'Play a song to see all of it here.':k?.why?'No picture of this song: '+k.why:whole.job?.s===s?'Listening through the song'+(whole.job.done?': '+Math.round(whole.job.done*100)+'%':'…'):'The picture comes once the song plays.';return}
    if(pic.lost())return fail();if(w!==W||h!==H){W=canvas.width=over.width=w;H=canvas.height=over.height=h}
    const l=look_,axis=axisNow(p.rate),g=l.labels?Math.round(34*R):0,foot=l.labels?Math.round(17*R):0,one=p.mode==='mix',gap=one?0:Math.round(4*R),tall=Math.floor((H-foot-gap)/(one?1:2)),panes=[{x:g,y:0,w:W-g,h:tall,side:0,left:false}];if(!one)panes.push({...panes[0],y:tall+gap,side:1});plan={panes,axis,tall,g};
    const key=[p.i,p.at,l.scale,l.top,l.levels,l.tilt].join();if(key!==put_){put_=key;const v=fit(axis),ends=l.levels?[-l.levels,0]:+l.tilt?tiltedEnds(v,DSP.tilt(axis,+l.tilt)):p.ends,e=new Float32Array(2*PIECE);for(let i=0;i<p.cols;i++)e.set(ends,2*i);pic.put(0,p.cols,v,e)}
    pic.colours(coloursOf(l));try{pic.draw({panes,curves:[],at:p.cols-.5,span:p.cols,n:1,levels:new Float32Array(ROWS*8),show:[0,0,0,0],kind:0,glow:false,back:null,axis,tilt:+l.tilt})}catch(e){return fail(e)}
    x.clearRect(0,0,W,H);x.font=11*R+'px "Segoe UI",sans-serif';x.textBaseline='middle';if(l.labels){for(const[y,t]of axisLines(axis,tall,R))for(const q of panes){x.fillStyle='#ffffff1c';x.fillRect(q.x,Math.round(q.y+y),q.w,1);label(x,R,t,g-5*R,q.y+Math.max(7*R,Math.min(tall-7*R,y)),'right')}
      const per=[5,10,15,30,60,120,300].find(s=>s/p.seconds*(W-g)>=58*R)||600;for(let s=0;s<p.seconds;s+=per){const a=g+s/p.seconds*(W-g);if(a<W-14*R)label(x,R,fmt(s),Math.max(a,g+12*R),H-foot/2,'center')}if(!one)panes.forEach((q,i)=>label(x,R,SIDES[p.mode][i],W-8*R,q.y+12*R,'right'))}
    point();line()};
  const line=()=>{if(shown&&p&&plan)mark.style.left=(plan.g+Math.min(1,at())*(W-plan.g))/R+'px'};
  const under=()=>{if(!pointer||!plan||!p)return null;const X=pointer.x*R,Y=pointer.y*R,q=plan.panes.find(q=>X>=q.x&&X<q.x+q.w&&Y>=q.y&&Y<q.y+q.h);if(!q)return null;const t=1-(Y-q.y)/q.h,u=(X-q.x)/q.w;return{f:plan.axis.freq(t),row:Math.min(ROWS-1,Math.floor(t*ROWS)),col:Math.min(p.cols-1,Math.floor(u*p.cols)),s:u*p.seconds}};
  const point=()=>{const u=under();if(!u){tip.hidden=true;return}placeTip(tip,box,pointer,[...inWords(u.f,pic.level(u.col,u.row),p.mode),fmt(Math.floor(u.s))].join('\n'))};
  const fail=e=>{if(e)console.warn(e);pic=null;put_='';view.stop('bars');HD.say('This graphics chip cannot draw the picture, so here are the bars.')};
  whole.build=b=>{box=el('div',null,b,'live');box.hidden=true;canvas=el('canvas',null,box);over=el('canvas',null,box);over.setAttribute('role','img');over.setAttribute('aria-label','Picture of the whole song');x=over.getContext('2d');mark=el('div',null,box,'mark');tip=el('div',null,box,'tip');tip.hidden=true;note=el('p','',box,'wait');
    over.onpointermove=e=>{const q=box.getBoundingClientRect();pointer={x:e.clientX-q.left,y:e.clientY-q.top};point()};over.onpointerleave=()=>{pointer=null;point()};over.ondblclick=e=>{over.onpointermove(e);const u=under();if(u&&p.i===cur?.i)A[live].currentTime=Math.min(u.s,(A[live].duration||0)-.05)};
    canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();if(shown&&pic)fail()});new ResizeObserver(()=>paint()).observe(box)};
  /* something new is known, or another song plays */
  whole.show=async()=>{if(!shown||busy)return;const s=cur;if(p&&p.i!==s?.i)p=null;if(s&&!s.gone&&(!p||p!==whole.picture)){busy=true;const q=await whole.find(s);busy=false;if(cur!==s)return whole.show();p=q}if(p&&p.mode!==look_.channels){p=null;whole.look()}paint()};
  whole.see=yes=>{yes=!!yes&&snd.on;box.hidden=!yes;if(yes&&!pic){try{pic=picture(canvas)}catch(e){console.warn(e)}if(!pic||pic.lost()){shown=whole.wanted=false;return fail()}put_=''}if(yes===shown)return yes&&paint();shown=whole.wanted=yes;clearInterval(timer);if(yes){timer=setInterval(()=>{if(sounding())line()},200);whole.look();whole.show()}};
  whole.stats=()=>({shown,plan,cols:p?.cols,mode:p?.mode,mark:parseFloat(mark?.style.left),note:note?.hidden?'':note?.textContent});
  HD.on('song',()=>whole.show())}
