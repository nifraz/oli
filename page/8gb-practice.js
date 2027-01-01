/* ---- practising ---- a strip above the player bar: a part of the song that comes again and again, at a speed of its own and the same pitch.
   "drills" holds the parts that were saved: {song: [[from, to, name, percent]]}. The one of now is in drill (2-play.js), and is not saved by itself */
const SLOWEST=50,FASTEST=125,SHORTEST=.5;let drills=HD.store.get('drills',{}),drillWait=0;
const looping=()=>!!drill&&drill.rep&&drill.a!==null&&drill.b!==null,drillLong=()=>A[live].duration||cur?.d||0,tenth=t=>{const n=Math.round(t*10);return fmt(Math.floor(n/10))+'.'+n%10};
/* called with each step of the time. True while a part comes again: then the song doesn't go on to the next one. Who jumps far behind the part can listen there */
function drillNow(a){clearTimeout(drillWait);drillAt();if(!looping())return false;const d=drill,t=a.currentTime;if(t>=d.b-.02&&t<d.b+1.5)a.currentTime=d.a;
  /* the browser tells the time only four times a second, so the end gets a timer of its own */
  else if(t<d.b&&!a.paused&&(d.b-t)*100/d.rate<.7)drillWait=setTimeout(()=>{if(a===A[live])drillNow(a)},Math.max(4,(d.b-t)*1e5/d.rate));return true}
const drillRate=()=>{for(const a of A)if(!a.flow)a.defaultPlaybackRate=a.playbackRate=drill?drill.rate/100:1};
/* only the ordinary player can go slower at the same pitch */
const plainPlayers=()=>{const a=A[live],b=A[1-live];if(a.flow&&cur&&!cur.gone){const c=attach(a,a.u,a.what,a.currentTime);c.song=a.song;volume();if(want)start(c)}if(b.flow){b.pause();b.u=tried=''}};

/* ---- the strip ---- */
const drillBox=el('section');drillBox.id='drill';drillBox.hidden=true;drillBox.setAttribute('aria-label','Practise');$('bar').before(drillBox);
const dTrack=el('div',null,drillBox,'dtrack'),dShade=el('i',null,dTrack,'dshade'),dNow=el('i',null,dTrack,'dnow'),dRow=el('div',null,drillBox,'drow'),dGroup=()=>el('div',null,dRow,'dgrp'),dBtn=(t,par,hint,f)=>{const b=el('button',t,par,'btn');b.hint=hint;b.onclick=f;return b};
const dEnds={};for(const[k,name]of[['a','Start of the part'],['b','End of the part']]){const h=dEnds[k]=el('div',null,dTrack,'dend '+k);h.tabIndex=0;h.setAttribute('role','slider');h.setAttribute('aria-label',name);
  h.onpointerdown=e=>{e.preventDefault();e.stopPropagation();h.focus({preventScroll:true});h.setPointerCapture(e.pointerId);const box=dTrack.getBoundingClientRect();h.onpointermove=m=>moveEnd(k,(m.clientX-box.left)/box.width*drillLong());h.onpointerup=h.onpointercancel=()=>h.onpointermove=h.onpointerup=h.onpointercancel=null};
  h.onkeydown=e=>{const way_={ArrowLeft:-1,ArrowDown:-1,ArrowRight:1,ArrowUp:1}[e.key];if(!way_||e.ctrlKey||e.altKey||e.metaKey)return;e.preventDefault();e.stopPropagation();moveEnd(k,drill[k]+way_*(e.shiftKey?1:.1))}}
dTrack.onpointerdown=e=>{if(!cur||e.button)return;const r=dTrack.getBoundingClientRect();A[live].currentTime=Math.max(0,Math.min(1,(e.clientX-r.left)/r.width))*drillLong();drillAt()};
/* one end moves as far as the other lets it */
function moveEnd(k,t){const d=drill;if(!d||d[k]===null||!Number.isFinite(t))return;const end=Math.max(SHORTEST,drillLong()-.25);d[k]=Math.round(10*(k==='a'?Math.max(0,Math.min(t,(d.b??end)-SHORTEST)):Math.min(end,Math.max(t,(d.a||0)+SHORTEST))))/10;paintDrill()}
const setPart=(a,b)=>{const end=drillLong()-.25;drill.a=Math.max(0,Math.min(a,end-SHORTEST));drill.b=b===null?null:Math.min(b,end);if(drill.b!==null&&drill.b-drill.a<SHORTEST)drill.b=null;paintDrill()};
const fromHere=()=>{const t=A[live].currentTime;setPart(t,drill.b!==null&&drill.b>t+SHORTEST?drill.b:null)},
  toHere=()=>{const t=A[live].currentTime;if(t<=(drill.a||0)+SHORTEST)return HD.say('The end comes after the start. Play on a little first.');setPart(drill.a||0,t);drillNow(A[live])};
const dSide=(word,hint,f,k)=>{const g=dGroup(),b=dBtn(word,g,hint,f),t=el('span',null,g,'dtime num'),less_=put(el('button',null,t,'ic'),'left','A little earlier'),said=el('b','',t),more=put(el('button',null,t,'ic'),'right','A little later');less_.onclick=()=>moveEnd(k,drill[k]-.2);more.onclick=()=>moveEnd(k,drill[k]+.2);return{b,t,said}};
const dA=dSide('Start here','The part starts at this moment ( [ )',fromHere,'a'),dB=dSide('End here','The part ends at this moment, and starts again ( ] )',toHere,'b');
/* by the lines of lyrics with times */
const timesNow=()=>cur?.ly&&window.LYRICS?.[cur.i]?inTime(linesOf(cur)).filter(x=>x.t.trim()):[],lineEnd=(l,t)=>l.find(x=>x.at>t+.05)?.at??drillLong();
const dLines=dGroup(),dLine=dBtn('This line',dLines,'The line that is sung now',()=>{const l=timesNow(),t=A[live].currentTime,x=l.findLast(x=>x.at<=t+.05)||l[0];if(x)setPart(x.at,lineEnd(l,x.at))}),dLonger=dBtn('And the next',dLines,'The part gets one line longer',()=>{const l=timesNow();if(drill.b!==null)setPart(drill.a,lineEnd(l,drill.b))});
const dRep=put(el('button',null,dRow,'ic'),'rep','Repeat the part');dRep.onclick=()=>{drill.rep=!drill.rep;paintDrill()};
const dSpeed=dGroup(),dSlow=put(el('button',null,dSpeed,'ic'),'left','Slower'),dSaid=el('button','100%',dSpeed,'num dsaid'),dFast=put(el('button',null,dSpeed,'ic'),'right','Faster');dSaid.hint='The speed. Click for 100%';
const setRate=n=>{if(!drill)return;drill.rate=Math.max(SLOWEST,Math.min(FASTEST,Math.round(n/5)*5||100));drillRate();paintDrill()};dSlow.onclick=()=>setRate(drill.rate-5);dFast.onclick=()=>setRate(drill.rate+5);dSaid.onclick=()=>setRate(100);
const dSaved=dBtn('Parts',dRow,'The parts you saved for this song',()=>menuUnder(dSaved,drillItems()));put(el('button',null,dRow,'ic shut'),'x','Stop practising').onclick=()=>HD.practise(false);
/* the parts of a song. Two of the same length and place are one */
const setDrills=(s,f)=>HD.store.change('drills',all=>{const o={...all},l=f(o[s.i]||[]).sort((p,q)=>p[0]-q[0]||p[1]-q[1]);if(l.length)o[s.i]=l;else delete o[s.i];return o},{}),samePart=(p,q)=>p[0]===q[0]&&p[1]===q[1],partName=([a,b,name,rate])=>(name||tenth(a)+' to '+tenth(b))+(rate!==100?', '+rate+'%':'');
async function savePart(){const s=cur,{a,b,rate}=drill,line=timesNow().find(x=>x.at>=a-.3&&x.at<b)?.t.trim().slice(0,40)||'',name=await HD.ask('Name of this part',line);if(name===null)return;const part=[a,b,name.trim(),rate];setDrills(s,l=>[...l.filter(p=>!samePart(p,part)),part]);HD.say('Saved the part.',()=>setDrills(s,l=>l.filter(p=>!samePart(p,part))))}
function drillItems(){const s=cur,l=drills[s?.i]||[];return[...l.map(p=>({t:partName(p),on:samePart(p,[drill.a,drill.b]),f:()=>{setPart(p[0],p[1]);drill.rep=true;setRate(p[3]);A[live].currentTime=p[0];if(!sounding())HD.toggle()}})),null,
  ...drill.a!==null&&drill.b!==null?[{t:'Save this part…',i:'plus',f:savePart}]:[{head:'Choose a start and an end, then save it here'}],...l.length?[{t:'Remove',i:'bin',sub:()=>l.map(p=>({t:partName(p),f:()=>{setDrills(s,l=>l.filter(x=>!samePart(x,p)));HD.say('Removed the part.',()=>setDrills(s,l=>[...l,p]))}}))}]:[]]}
function drillAt(){if(!drill)return;const d=drillLong();dNow.style.left=d?Math.min(100,A[live].currentTime/d*100)+'%':0}
function paintDrill(){if(!drill)return;const d=drill,long_=drillLong(),at=t=>(long_?t/long_*100:0)+'%',lines=timesNow();
  for(const[k,x]of[['a',dA],['b',dB]]){const h=dEnds[k],v=d[k];h.hidden=x.t.hidden=v===null;if(v===null)continue;x.said.textContent=tenth(v);h.style.left=at(v);h.setAttribute('aria-valuemin',0);h.setAttribute('aria-valuemax',Math.round(long_));h.setAttribute('aria-valuenow',v);h.setAttribute('aria-valuetext',tenth(v))}
  dShade.hidden=d.a===null||d.b===null;if(!dShade.hidden){dShade.style.left=at(d.a);dShade.style.width=at(d.b-d.a)}dShade.classList.toggle('off_',!d.rep);
  dLines.hidden=!lines.length;dLonger.disabled=d.b===null;dRep.setAttribute('aria-pressed',d.rep);dRep.disabled=d.a===null||d.b===null;dSaid.textContent=d.rate+'%';dSlow.disabled=d.rate<=SLOWEST;dFast.disabled=d.rate>=FASTEST;const n=drills[cur?.i]?.length||0;dSaved.textContent=n?'Parts ('+n+')':'Parts';
  drillAt();paintTicks()}
/* a window lies over all else, so the strip goes into the one that is open */
const placeDrill=()=>{if(!drill)return;const home=sing.open?sing:$('msheet').open?$('msheet'):null;if(home?drillBox.parentNode!==home:drillBox.nextElementSibling!==$('bar'))home?home.append(drillBox):$('bar').before(drillBox)};
for(const d of[sing,$('msheet')])new MutationObserver(placeDrill).observe(d,{attributes:true,attributeFilter:['open']});
HD.practise=(on=!drill)=>{if(!on){if(!drill)return;const had=drillBox.contains(document.activeElement);drill=null;clearTimeout(drillWait);drillRate();drillBox.hidden=true;paintTicks();if(had)(drillBox.parentNode===sing?singWords:$('pp')).focus({preventScroll:true});return}
  if(drill)return;if(!cur||cur.gone)return HD.say('Play a song first.');drill={s:cur,a:null,b:null,rep:true,rate:100};plainPlayers();if(cur.ly)withLyrics(paintDrill);drillBox.hidden=false;placeDrill();paintDrill();dA.b.focus({preventScroll:true})};
/* another song has other parts. The speed stays while the strip is there */
HD.on('song',()=>{if(!drill)return;if(!cur)return HD.practise(false);if(drill.s===cur)return;drill.s=cur;drill.a=drill.b=null;if(cur.ly)withLyrics(paintDrill);paintDrill()});HD.on('state',paintDrill);
watchers.push(k=>{if(k==='drills'){drills=HD.store.get('drills',{});paintDrill()}});
addEventListener('keydown',e=>{if(!drill||!'[]'.includes(e.key)||e.ctrlKey||e.metaKey||e.altKey&&!e.getModifierState('AltGraph')||/^(SELECT|TEXTAREA)$/.test(e.target.tagName)||e.target.tagName==='INPUT'&&e.target.type!=='range'||$('dlg').open||$('menu'))return;e.preventDefault();e.stopPropagation();e.key==='['?fromHere():toHere()},true);
