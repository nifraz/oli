/* ---- the lines of a song and their times ---- "timed" holds your own times: {song: {n: length of the text, at: [seconds or null for each line]}} */
const STAMP=/^\s*((?:\[\d+:\d+(?:[.:]\d+)?\]\s*)+)(.*)$/,CREDIT=/^[\s{]*(singers?|music( by| director)?|lyric\w*( by)?|notes|downloaded[^:]*|பாடகர்\S*|பாடகி\S*|இசை\S*|பாடலாசிரியர்)\s*:/i;
const ownTimes=s=>{const o=HD.store.get('timed',{})[s.i];return o?.n===LYRICS[s.i]?.length?o.at:null};
const linesOf=s=>{const text=LYRICS[s.i],timed=text.split(/\r?\n/).flatMap(x=>{const m=STAMP.exec(x);return m?[...m[1].matchAll(/(\d+):(\d+(?:[.:]\d+)?)/g)].map(y=>({at:y[1]*60+ +y[2].replace(':','.'),t:m[2].trim()})):[]}).sort((p,q)=>p.at-q.at);
  const l=timed.length>2?timed:text.split(/\r?\n/).map(t=>({t,at:null})),mine=ownTimes(s);if(mine?.length===l.length)l.forEach((x,i)=>x.at=mine[i]);return l};
const inTime=l=>l.filter(x=>x.at!=null).sort((p,q)=>p.at-q.at),sung=x=>!!x.t.trim()&&!/:\s*$/.test(x.t)&&!CREDIT.test(x.t);
let lyricsAsked=null;HD.onLibrary(()=>{delete window.LYRICS;lyricsAsked=null});
const withLyrics=then=>{if(window.LYRICS)return then();if(lyricsAsked)return lyricsAsked.push(then);lyricsAsked=[then];
  new Promise(afterStart).then(()=>HD.source.loadLyrics()).then(d=>{window.LYRICS=Object.assign(d||{},guestWords);LRCLIB.had={};for(const i in foundWords){LRCLIB.had[i]=LYRICS[i];LYRICS[i]=foundWords[i]};const all=lyricsAsked||[];lyricsAsked=null;for(const f of all)f()},()=>{window.LYRICS={};const all=lyricsAsked||[];lyricsAsked=null;for(const f of all)f()})};

/* ---- which letters ---- */
const WHO={'ஆண்':'Male','பெண்':'Female','ஆண்கள்':'Men','பெண்கள்':'Women','குழு':'Chorus','இருவர்':'Both','மற்றும்':'and','வசனம்':'spoken','பாடகர்':'Singer','பாடகி':'Singer','பாடகர்கள்':'Singers','இசை':'Music','அமைப்பாளர்':'by','இசையமைப்பாளர்':'Music by','பாடலாசிரியர்':'Lyrics by'};
const spelled=t=>t.split('\n').map(l=>TAMIL.test(l)?HD.latin(l.replace(/^[^:]{1,40}:/,h=>h.match(/[\u0b82-\u0bff]+/g)?.every(w=>WHO[w])?h.replace(/[\u0b82-\u0bff]+/g,w=>WHO[w]):h)).replace(/\p{L}/u,c=>c.toUpperCase()):l).join('\n');
const letters=()=>setting('letters','own')||'own',words=(e,t)=>{if(!TAMIL.test(t)||letters()==='own')e.append(t);else if(letters()==='latin')e.append(spelled(t));else{el('div',t,e,'own');el('div',spelled(t),e,'latin')}return e};
const letterChoice=par=>{const s=el('select',null,par);s.setAttribute('aria-label','Letters');for(const[v,t]of[['own','Tamil'],['latin','English letters'],['both','Both']])el('option',t,s).value=v;s.paint=()=>{s.value=letters();s.hidden=!cur||!TAMIL.test(window.LYRICS?.[cur.i]||'')};s.onchange=()=>{setSetting('letters',s.value);lyricsOf=null;HD.refresh('lyrics');paintSing()};s.paint();return s};

/* ---- tapping the times ---- a tap comes a little late, so .15 s is taken off */
let timing=null;
HD.timeLines=()=>{if(!cur||!window.LYRICS?.[cur.i])return;const s=cur,a=A[live];if(!sounding())HD.toggle();a.currentTime=0;const l=linesOf(s);timing={s,n:LYRICS[s.i].length,at:l.map(()=>null),todo:l.flatMap((x,i)=>sung(x)?[i]:[]),i:0};addEventListener('keydown',timeKey,true);lyricsOf=null;HD.refresh('lyrics')};
const paintNext=()=>{for(const x of lyricsBox.querySelectorAll('.next'))x.classList.remove('next');const e=lyricsAll[timing.todo[timing.i]]?.e;e?.classList.add('next');if(e)lyricsBox.scrollTo({top:e.offsetTop-lyricsBox.clientHeight/2,behavior:'smooth'})};
const tapLine=()=>{const t=timing;t.at[t.todo[t.i++]]=Math.round(Math.max(0,A[live].currentTime-.15)*100)/100;t.i<t.todo.length?paintNext():endTiming(true)};
const tapBack=()=>{const t=timing;if(!t.i)return;const k=t.todo[--t.i];A[live].currentTime=Math.max(0,t.at[k]-3);t.at[k]=null;paintNext()};
function endTiming(save){const t=timing;if(!t)return;timing=null;removeEventListener('keydown',timeKey,true);if(save&&t.i)setTimes(t.s,{n:t.n,at:t.at},'Saved the times of '+many(t.i,'line')+'.');lyricsOf=null;HD.refresh('lyrics')}
function setTimes(s,v,said){const old=HD.store.get('timed',{})[s.i],put_=x=>HD.store.change('timed',all=>{const o={...all};if(x)o[s.i]=x;else delete o[s.i];return o},{});put_(v);HD.say(said,()=>put_(old))}
function timeKey(e){if(document.querySelector('dialog[open]')||$('menu')||e.ctrlKey||e.altKey||e.metaKey||/^(SELECT|TEXTAREA)$/.test(e.target.tagName)||e.target.tagName==='INPUT'&&e.target.type!=='range')return;const f={' ':tapLine,Enter:tapLine,Backspace:tapBack,Escape:()=>endTiming(false)}[e.key];if(!f)return;e.preventDefault();e.stopPropagation();if(!e.repeat)f()}
HD.on('song',()=>endTiming(true));HD.on('layout',()=>{if(timing&&!HD.ui.shown('lyrics'))endTiming(true)});watchers.push(k=>{if(k==='timed'){lyricsOf=null;HD.refresh('lyrics');paintSing()}});
const lrc=s=>{const two=x=>String(Math.floor(x)).padStart(2,'0'),at=t=>'['+two(t/60)+':'+(t%60).toFixed(2).padStart(5,'0')+']';return['[ti:'+s.t+']','[ar:'+list(s.a)+']','[al:'+s.al.t+']',...inTime(linesOf(s)).map(x=>at(x.at)+x.t.trim())].join('\r\n')+'\r\n'};
const clockMenu=b=>{const s=cur;if(!ownTimes(s))return HD.timeLines();menuUnder(b,[{t:'Time the lines again',f:HD.timeLines},{t:'Save as .lrc',f:()=>HD.save((list(s.a)+' - '+s.t).replace(/[\\/:*?"<>|]/g,'_')+'.lrc',lrc(s))},{t:'Remove the times',f:()=>setTimes(s,null,'Removed the times of '+s.t+'.')}])};
const timingBar=par=>{const d=el('div',null,par,'timing');el('span','Press Space when the marked line begins.',d);for(const[t,f]of[['Now',tapLine],['One back',tapBack],['Done',()=>endTiming(true)],['Cancel',()=>endTiming(false)]])el('button',t,d,'btn'+(t==='Now'?' go':'')).onclick=f};

/* ---- singing along ---- the lines in big letters. Without times they roll as far as the song is, unless you have just moved them */
let singAll=[],singOn=null,singMoved=-1e9,singAt=0;const sing=$('sing'),singWords=sing.querySelector('.words'),singLetters=letterChoice(sing.querySelector('.tools_'));put(el('button',null,sing.querySelector('.tools_'),'ic'),'rep','Practise a part (R)').onclick=()=>HD.practise();
function paintSing(){if(!sing.open)return;singAll=[];singOn=null;singAt=0;singMoved=-1e9;singWords.replaceChildren();singWords.scrollTop=0;sing.querySelector('h2').textContent=cur?.t||'';sing.querySelector('.by').textContent=cur?[list(cur.a),cur.al?.t].filter(Boolean).join(' · '):'';singLetters.paint();paintParts();
  if(!cur?.ly||!window.LYRICS?.[cur.i]){el('p','This song has no lyrics.',singWords,'m');return}const l=linesOf(cur);for(const x of l){if(!x.t.trim()){el('div',null,singWords,'gap');continue}x.e=words(el('div',null,singWords,'line'+(sung(x)?'':' head')),x.t);if(x.at!=null)x.e.onclick=()=>A[live].currentTime=x.at}
  paintParts(l);singAll=inTime(l).filter(x=>x.e);singWords.classList.toggle('free',!singAll.length)}
const singFrame=()=>{if(!sing.open)return;requestAnimationFrame(singFrame);const a=A[live],now=a.currentTime;if(singAll.length){const x=singAll.findLast(x=>x.at<=now+.05)||null;if(x===singOn)return;singOn?.e.classList.remove('on');singOn=x;x?.e.classList.add('on');singWords.scrollTo({top:x?x.e.offsetTop+x.e.offsetHeight/2-singWords.clientHeight/2:0,behavior:'smooth'})}
  else if(performance.now()-singMoved>6000){const to=(singWords.scrollHeight-singWords.clientHeight)*Math.min(1,now/(a.duration||cur?.d||1/0));singAt+=(to-singAt)*.12;if(Math.abs(singWords.scrollTop-singAt)>=1)singWords.scrollTop=singAt}};
HD.sing=()=>{if(sing.open)return sing.close();if(!cur||cur.gone)return HD.say('Play a song first.');sing.showModal();paintSingPic();withLyrics(paintSing);singWords.focus();requestAnimationFrame(singFrame);keepOn()};
const singMove=()=>{singMoved=performance.now();singAt=singWords.scrollTop};singWords.onwheel=singWords.ontouchmove=singMove;
put(sing.querySelector('.shut'),'x','Close (Escape)').onclick=()=>sing.close();const singFull=()=>document.fullscreenElement?document.exitFullscreen():sing.requestFullscreen().catch(()=>HD.say('The browser did not allow full screen.'));put(sing.querySelector('.big_'),'full','Full screen').onclick=singFull;
/* a picture made from the sound behind the words. It needs the sound tools */
const singPic=put(el('button',null,sing.querySelector('.tools_'),'ic'),'spectrum','Moving picture behind the words'),paintSingPic=()=>{const on=setting('singpic',false)===true&&snd.on;singPic.setAttribute('aria-pressed',on);sing.classList.toggle('pic_',on&&sing.open);HD.visuals.lend(on&&sing.open?sing:null)};
singPic.onclick=async()=>{const on=!(setting('singpic',false)===true&&snd.on);if(on&&!snd.on)await snd.ask();if(on&&!snd.on)return;setSetting('singpic',on||undefined);paintSingPic()};HD.on('tools',()=>{if(sing.open)paintSingPic()});
sing.onclose=()=>{sing.classList.remove('pic_');HD.visuals.lend(null);if(document.fullscreenElement===sing)document.exitFullscreen()};
sing.onkeydown=e=>{if(e.ctrlKey||e.altKey||e.metaKey||e.target.tagName==='SELECT')return;const k=e.key.toLowerCase(),keys_=HD.KEYS,a=Object.keys(ACTIONS).find(a=>keys_[a]===k);if(k==='arrowup'||k==='arrowdown'){singWords.scrollBy(0,k==='arrowup'?-120:120);singMove()}else if(a==='full')singFull();
  else if(['play','next','prev','back','forward','sing','practise'].includes(a)&&!(k===' '&&e.target.tagName==='BUTTON'))ACTIONS[a][2]();else return;e.preventDefault();e.stopPropagation()};
HD.on('song',paintSing);

/* ---- the screen stays on ---- on a phone or a tablet, while the song that plays has words and they are in sight. The browser lets go whenever Oli is not in front, so it is asked again after that */
let awake=null,waking=false;
const reading=()=>!document.hidden&&sounding()&&($('stage').open||finger.matches&&!!cur?.ly&&(sing.open||($('msheet').open?lent==='lyrics':HD.ui.shown('lyrics'))));
async function keepOn(){if(!navigator.wakeLock)return;if(!reading()){const was=awake;awake=null;return void was?.release()}if(waking||awake&&!awake.released)return;
  waking=true;try{awake=await navigator.wakeLock.request('screen')}catch(e){}waking=false;if(!reading())keepOn()}
for(const k of['song','state','layout'])HD.on(k,keepOn);for(const d of[sing,$('msheet')])d.addEventListener('close',keepOn);document.addEventListener('visibilitychange',keepOn);
