/* ---- the mini player ---- a small window that stays on top. Its shape follows its size: a slim bar, a card, a big cover with the next songs below, or the skin's object */
let mini=null;const SHAPES={slim:[320,52],card:[380,150],tall:[320,560],thing:[320,204]},SHAPENAMES={slim:'Slim bar',card:'Card',tall:'Big cover'};
const thingNow=()=>HD.thing?.of(skinShape())||null,shapeOf=(w,h)=>thingNow()&&h>=170&&w/h>=1.25&&w/h<=1.9?'thing':h<110?'slim':h>=250&&h>w*.9?'tall':'card';
/* the places in the queue of the next songs */
const upNext=n=>{const o=[];let i=repeat==='one'?usable(pos+1,1):follows();while(i>=0&&i!==pos&&o.length<n&&!o.includes(i)){o.push(i);const j=usable(i+1,1);i=j<0&&repeat==='all'&&!shuffle?usable(0,1):j}return o};
HD.mini=async()=>{const api=window.documentPictureInPicture;if(!api)return HD.say('This browser has no mini player.');if(mini){mini.win.close();return}
  /* the browser keeps its size and place while it is open itself. After a restart the size comes from here */
  const had=setting('mini'),[width,height]=Array.isArray(had)&&had.length===2&&had.every(n=>n>=50&&n<4000)?had:SHAPES.card;
  let win;try{win=await api.requestWindow({width,height})}catch(e){return HD.say('The browser did not open the mini player.')}
  const doc=win.document,html=doc.documentElement,body=doc.body;for(const s of document.querySelectorAll('style'))doc.head.append(doc.importNode(s,true));doc.title='Oli';let shape,line,canvas,left,right,play,love,nx,thing,thingShape,volSoon,sizeSoon;
  const button=(par,n,label,c,f)=>{const b=put(el('button',null,par,'ic '+c),n,label);b.onclick=f;return b},resize=k=>{const T=k==='thing'&&thingNow(),[w,h]=T?[T.w,T.h]:SHAPES[k];try{win.resizeTo(w+win.outerWidth-win.innerWidth,h+win.outerHeight-win.innerHeight)}catch(e){HD.say('The browser did not change the size of the mini player.')}};
  const parts={
    t(par){const d=el('div',null,par,'t');el('b',cur?.t||'Nothing is playing',d,'cut');el('span',cur?list(cur.a):'',d,'m cut')},
    line(par){const box=el('span',null,par,'prog');canvas=el('canvas',null,box);canvas.setAttribute('aria-hidden','true');line=el('input',null,box);line.type='range';line.min=0;line.max=1000;line.setAttribute('aria-label','Position');line.oninput=()=>{line.held=true;fill(line);mini.wave();thing?.step({s:cur,p:line.value/1000,d:cur?.d||0,on:sounding()})};line.onchange=()=>{const a=A[live];line.held=false;if(cur&&a.duration)a.currentTime=line.value/1000*a.duration};notches(line,n=>jump(n*5))},
    times(par){const d=el('div',null,par,'times m');left=el('span','',d);right=el('span','',d)},
    row(par){const r=el('div',null,par,'row'),T=thingNow(),o=T?['slim','card','tall','thing']:['slim','card','tall'],next=o[(o.indexOf(shape)+1)%o.length],label=next==='thing'?T.name:SHAPENAMES[next];button(r,'prev','Previous','prev',()=>HD.step(-1));play=button(r,'play','Play','pp',()=>HD.toggle());button(r,'next','Next','next',()=>HD.step(1));love=cur?.al&&shape!=='slim'?heart(cur,r):null;button(r,'size',label,'size',()=>resize(next))},
    next(par){nx=el('div',null,par,'nx')}};
  mini={win,get shape(){return shape},look(){for(const k of['theme','shape','prog'])html.dataset[k]=root_.dataset[k];if(!html.dataset.theme)html.dataset.theme=isDark()?'dark':'light';html.className=root_.className;html.style.cssText=root_.style.cssText;body.classList.toggle('glows',lightKind()!=='off');
      if(shape&&(shapeOf(win.innerWidth,win.innerHeight)!==shape||shape==='thing'&&thingShape!==skinShape()))this.draw();else this.wave(true)},
    wave(again){if(!line)return;const on=shape!=='slim'&&shape!=='thing'&&waveInto(canvas,canvas.parentNode,line.value/1000,again);canvas.parentNode.classList.toggle('on',on)},
    time(){if(!line)return;const a=A[live],d=a.duration||cur?.d||0;if(!line.held){line.value=cur&&d?a.currentTime/d*1000:0;fill(line)}if(left){left.textContent=fmt(cur?Math.floor(a.currentTime):0);right.textContent=fmt(d)}this.wave();thing?.step({s:cur,p:line.value/1000,d,on:sounding()})},
    /* only what can change while a song plays. The buttons stay, and with them the place of the keyboard */
    state(){if(!play)return;const on=sounding();body.classList.toggle('sounding',on);put(play,on?'pause':'play',on?'Pause':'Play');if(love&&cur)love.setAttribute('aria-pressed',fav.has(cur.i));thing?.step({s:cur,p:line?line.value/1000:0,d:cur?.d||0,on})},
    next(){if(!nx)return;const n=Math.max(0,Math.min(3,Math.floor((win.innerHeight-165-Math.max(110,win.innerWidth*.55))/38))),all=upNext(n);nx.hidden=!all.length;nx.replaceChildren();for(const i of all){const s=queue[i].s,b=el('button',null,nx);HD.cover(s.al,30,b);const d=el('span',null,b,'cut');d.append(s.t);if(s.a?.length)el('span',' · '+list(s.a),d,'m');b.onclick=()=>{failed=0;load(i,true)}}},
    draw(){shape=shapeOf(win.innerWidth,win.innerHeight);const on=doc.activeElement?.className,s=cur;body.replaceChildren();for(const k in SHAPES)body.classList.toggle(k,k===shape);line=left=nx=thing=thingShape=null;
      if(shape==='thing'){const stage=el('div',null,body,'stage');thingShape=skinShape();thing=HD.thing(stage,thingShape);thing?.draw({s,p:0,d:s?.d||0,on:sounding()});
        const tray=el('div',null,body,'tray');parts.line(tray);parts.row(tray);this.state();this.time();if(on)[...body.querySelectorAll('button')].find(b=>b.className===on)?.focus({preventScroll:true});return}
      if(s?.al)HD.cover(s.al,160,el('div',null,body,'glow'));const pic=el('button',null,body,'pic'),c=HD.cover(s?.al,0,pic);pic.disabled=!s;pic.tip='Show it in Oli';pic.setAttribute('aria-label','Show this song in Oli');pic.onclick=()=>{window.focus();HD.spot()};
      /* the small cover is there at once, and the sharp one comes over it */
      if(s?.al?.v&&s.al.c&&!s.al.noCover){const g=el('img',null,c);g.alt='';g.decoding='async';g.onerror=()=>g.remove();setCoverImg(g,s.al,()=>g.remove())}
      const r=el('div',null,body,'r');for(const k of{slim:['t','row','line'],card:['t','row','line','times'],tall:['t','line','times','row']}[shape])parts[k](r);if(shape==='tall')parts.next(body);this.state();this.next();this.time();if(on)[...body.querySelectorAll('button')].find(b=>b.className===on)?.focus({preventScroll:true})}};
  body.className='mini';mini.look();mini.draw();hovers(doc);win.addEventListener('keydown',onKey);
  win.addEventListener('resize',()=>{if(!mini)return;if(shapeOf(win.innerWidth,win.innerHeight)!==shape)mini.draw();else{mini.next();mini.wave(true)}clearTimeout(sizeSoon);sizeSoon=setTimeout(()=>setSetting('mini',[win.innerWidth,win.innerHeight]),300)});
  const count=counter();body.addEventListener('wheel',e=>{if(e.defaultPrevented||e.ctrlKey||!e.deltaY)return;e.preventDefault();const n=count(e);if(!n)return;louder(n*5);const v=body.querySelector('.loud')||el('div',null,body,'loud pop');v.textContent='Volume '+volume_+'%';clearTimeout(volSoon);volSoon=setTimeout(()=>v.remove(),900)},{passive:false});
  win.addEventListener('pagehide',()=>{clearTimeout(sizeSoon);mini=null;$('mini').setAttribute('aria-pressed',false)});$('mini').setAttribute('aria-pressed',true)};
HD.on('song',()=>mini?.draw());HD.on('state',()=>mini?.state());watchers.push(k=>k==='fav'&&mini?.state());
put($('mini'),'mini','Mini player').onclick=()=>HD.mini();$('mini').hidden=!window.documentPictureInPicture;
