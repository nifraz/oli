/* ---- the object in large ---- what plays, as the object of the skin, with the title and the next song under it: from across the room it is a radio, a record or a lamp.
   Skins without an object show the cover. Another object, or the cover, can be chosen for all of them */
const stage_=$('stage'),stageBox=stage_.querySelector('.on_'),stagePick=stage_.querySelector('select');let stageThing=null,stageKind='',stageIdle=0,stageTick=0;
const stageShape=()=>{const k=setting('stage','');return k==='cover'?'cover':THINGS[k]?k:THINGS[skinShape()]?skinShape():'cover'};
const stageNow=()=>{const a=A[live],d=a.duration||cur?.d||0;return{s:cur||null,p:cur&&d?Math.min(1,a.currentTime/d):0,d,on:sounding()}};
{for(const[v,t]of[['','As the skin has it'],['cover','The cover'],...Object.entries(THINGS).map(([k,x])=>[k,x.name])])stagePick.add(new Option(t,v));
  const put_=(q,n,label,f)=>{const b=put(stage_.querySelector(q),n,label);b.onclick=f;return b},full=()=>document.fullscreenElement?document.exitFullscreen():stage_.requestFullscreen().then(()=>wake()).catch(()=>HD.say('The browser did not allow full screen.'));
  put_('.shut','x','Close (Escape)',()=>stage_.close());const big=put_('.big_','full','Full screen',full);put_('.prev','prev','Previous',()=>HD.step(-1));put_('.next','next','Next',()=>HD.step(1));const play=put_('.pp','play','Play',()=>HD.toggle());
  const paintAt=()=>{if(!stage_.open||document.hidden)return;stageThing?.step(stageNow())};
  const state=()=>{if(!stage_.open)return;const on=sounding();put(play,on?'pause':'play',on?'Pause':'Play');paintAt();clearInterval(stageTick);if(on)stageTick=setInterval(paintAt,250)};
  const after=()=>{const i=typeof upNext==='function'?upNext(1)[0]:null;stage_.querySelector('.after_').textContent=i!=null&&queue[i]?'Next: '+queue[i].s.t:''};
  const paint=()=>{if(!stage_.open)return;const k=stageShape();if(k!==stageKind||!stageBox.firstChild||k==='cover'){stageKind=k;stageBox.replaceChildren();stageThing=k==='cover'?null:HD.thing(stageBox,k);stageBox.classList.toggle('cover_',k==='cover');
      if(k==='cover'){const c=HD.cover(cur?.al,0,stageBox),al=cur?.al;if(hasCover(al)&&al.c&&!al.noCover){const g=el('img',null,c);g.alt='';g.decoding='async';g.onerror=()=>g.remove();setCoverImg(g,al,()=>g.remove())}}}
    stageThing?.draw(stageNow());stage_.querySelector('b').textContent=cur?.t||'Nothing is playing';stage_.querySelector('.by').textContent=cur?[list(cur.a),cur.al?.t].filter(Boolean).join(', '):'';stagePick.value=THINGS[setting('stage','')]||setting('stage','')==='cover'?setting('stage',''):'';after();state()};
  /* in full screen the buttons come with the mouse or a tap, and go again */
  const wake=()=>{stage_.classList.remove('idle');clearTimeout(stageIdle);if(document.fullscreenElement===stage_)stageIdle=setTimeout(()=>{if(!stage_.querySelector('.tools_:focus-within :focus-visible'))stage_.classList.add('idle')},3000)};
  for(const e of['pointermove','pointerdown','focusin'])stage_.addEventListener(e,wake);stagePick.onchange=()=>{setSetting('stage',stagePick.value||undefined);paint()};
  HD.stage=()=>{if(stage_.open)return stage_.close();for(const d of document.querySelectorAll('dialog[open]'))d.close();stageKind='';stage_.showModal();stage_.focus();paint();wake();keepOn()};
  stage_.onclose=()=>{clearInterval(stageTick);clearTimeout(stageIdle);stageBox.replaceChildren();stageThing=null;if(document.fullscreenElement===stage_)document.exitFullscreen();keepOn()};
  document.addEventListener('fullscreenchange',()=>{const on=document.fullscreenElement===stage_;put(big,'full',on?'Leave full screen':'Full screen');wake()});
  stage_.onkeydown=e=>{if(e.ctrlKey||e.altKey||e.metaKey||e.target.tagName==='SELECT')return;const k=e.key.toLowerCase(),a=Object.keys(ACTIONS).find(a=>HD.KEYS[a]===k);
    if(a==='full')full();else if(['play','next','prev','back','forward','louder','quieter','favourite','stage'].includes(a)&&!(k===' '&&e.target.tagName==='BUTTON'))ACTIONS[a][2]();else return;e.preventDefault();e.stopPropagation()};
  /* the cover is a button for the pointer too */stageBox.onclick=()=>HD.toggle();
  HD.on('song',paint);HD.on('state',state);HD.paintStage=paint;document.addEventListener('visibilitychange',paintAt)}
