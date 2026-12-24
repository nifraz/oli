/* ---- what comes up under the pointer ---- buttons, names and cards are made only for the one thing it is on, so that scrolling costs nothing more */
const topmost=e=>e.closest?.('dialog')||document.fullscreenElement||document.body;
const overIt=(id,near,cls='pop')=>{$(id)?.remove();const f=el('div',null,topmost(near),cls);f.id=id;return f};
/* above or below a thing, inside the window */
const settle=(f,r,above,left)=>{const w=f.offsetWidth,h=f.offsetHeight,x=left??r.left+r.width/2-w/2;let y=above?r.top-h-7:r.bottom+6;if(y<4)y=r.bottom+7;else if(y+h>innerHeight-4)y=r.top-h-7;f.style.left=Math.max(4,Math.min(x,innerWidth-w-4))+'px';f.style.top=Math.max(4,y)+'px'};

/* the names of icon buttons, with the key that does the same. The browser's own tip would come late and beside it, so the title is away for that time */
const TIPKEYS={be:'eq',bf:'spectrum',bl:'lyrics',bd:'details',bq:'queue',prev:'prev',next:'next',pp:'play',mini:'mini',full:'full',bh:'help'};
let tipOf=null,tipSoon,tipLast=-1e9;
const tipShow=()=>{const b=tipOf;if(!b?.isConnected||$('menu'))return tipLeave();const a=TIPKEYS[b.id]||(b.classList.contains('spot')?'spot':b.classList.contains('sing')?'sing':null),k=a&&HD.KEYS[a],t=overIt('tipname',b);el('span',b.tip_.replace(/ \([^()]{1,8}\)/,''),t);if(k)el('kbd',keyName(k),t);settle(t,b.getBoundingClientRect(),b.closest('#bar'));tipLast=performance.now()};
function tipLeave(){clearTimeout(tipSoon);const b=tipOf;tipOf=null;if($('tipname')){$('tipname').remove();tipLast=performance.now()}if(b&&!b.title&&b.tip_)b.title=b.tip_}
document.addEventListener('pointermove',e=>{if(e.pointerType==='touch'||e.buttons)return;const b=e.target.closest?.('.ic,#pp')||null;if(b!==tipOf){tipLeave();if(!b?.title)return;tipOf=b;b.tip_=b.title;b.title='';tipSoon=setTimeout(tipShow,performance.now()-tipLast<500?40:320)}
  else if(b?.title){b.tip_=b.title;b.title='';if($('tipname'))tipShow()}},{passive:true});
document.documentElement.addEventListener('pointerleave',()=>{tipLeave();cardLeave();undress()});

/* a card about the song whose small cover the pointer rests on */
let cardFor=null,cardSoon,cardLast=-1e9;
function cardLeave(){clearTimeout(cardSoon);cardFor=null;if($('card')){$('card').remove();cardLast=performance.now()}}
const cardShow=c=>{const s=c.closest('.tr,.qi')?.song;if(!s?.al||s.gone||!c.isConnected||$('menu')||document.body.classList.contains('moving'))return;const f=overIt('card',c),a=s.al,cover=HD.cover(a,112,f);
  /* the small cover is there at once, and the sharp one comes over it */
  if(a.v&&a.c&&!a.noCover){const g=el('img',null,cover);g.alt='';g.decoding='async';g.onerror=()=>g.remove();g.src=enc(within(a,a.c))}
  const d=el('div',null,f,'t');el('b',s.t,d);el('div',list(s.a),d,'m');el('div',a.t+(a.y?' · '+a.y.slice(0,4):''),d);const p=plays[s.i],dl=el('dl',null,f);
  for(const[n,v]of[['Music',list(s.c)],['Lyrics',list(s.l)],['Film',s.sure&&s.film?.d.length?'directed by '+list(s.film.d):''],['Sound',[quality(a.q),s.d?fmt(s.d):''].filter(Boolean).join(' · ')],['Played',p?many(p[0],'time')+', last on '+day(p[1]):'Never'],['Rating',rate[s.i]?'★'.repeat(rate[s.i]):''],['Note',(marks[s.i]||[]).find(e=>e[0]===null)?.[1]||'']])if(v){el('dt',n,dl);el('dd',v,dl)}
  const row=c.closest('.tr,.qi').getBoundingClientRect();settle(f,row,false,c.getBoundingClientRect().left)};

/* buttons on the row the pointer is on: play on the cover, "Play next" and "More" over the time */
let hot=null;function undress(){if(!hot)return;for(const b of hot.querySelectorAll('.pl,.acts'))b.remove();hot.classList.remove('hot');hot=null}
const small=(par,n,label,f)=>{const b=put(el('button',null,par,'ic'),n,label);b.tabIndex=-1;b.onclick=e=>{e.stopPropagation();f(e)};return b};
function dress(r){undress();const s=r.song;if(!s||s.gone)return;hot=r;r.classList.add('hot');const inQueue=r.classList.contains('qi'),here=inQueue?r.at===pos:s===cur,play=()=>here?HD.toggle():inQueue?queueList.go(r.at):playRows(r.at),on=here&&sounding(),cover=r.querySelector('.cov');
  const playButton=par=>{const b=small(par,on?'pause':'play',on?'Pause':'Play '+s.t,play);b.classList.remove('ic');return b};if(cover){playButton(cover).className='pl'}if(inQueue)return;
  const cell=r.querySelector('[data-c=d]')||r.querySelector('[data-c=t]')||r.lastChild,box=el('span',null,cell,'acts');box.dataset.over=cell.dataset.c;if(!cover)playButton(box).className='ic';
  small(box,'after','Play next',()=>playAfter([s]));small(box,'dots','More',e=>{const q=e.currentTarget.getBoundingClientRect();r.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:q.left,clientY:q.bottom+2}))})}
/* on the cover of an album. A button can't hold buttons, so these are spans, and the menu has the same for the keyboard */
let hotTile=null;const undressTile=()=>{hotTile?.querySelector('.over_')?.remove();hotTile=null};
function dressTile(b){undressTile();const a=b.album,c=b.querySelector('.cov');if(!a?.s.length||!c)return;hotTile=b;const box=el('span',null,c,'over_'),add=(n,label,f)=>{const x=el('span',null,box,'rnd '+n);x.append(ic(n));x.title=label;x.setAttribute('role','button');x.setAttribute('aria-label',label+': '+a.t);for(const t of['click','dblclick'])x.addEventListener(t,e=>{e.stopPropagation();e.preventDefault();if(t==='click')f(x)})};
  add('play','Play',()=>{setMode(shuffle==='songs'?'':shuffle);HD.play(a.s,0)});if(c.offsetWidth>=90)add('plus','Add',x=>HD.addMenu(x,a.s))}
document.addEventListener('pointerover',e=>{if(e.pointerType==='touch')return;const t=e.target;if(tipOf&&!tipOf.isConnected)tipLeave();
  const c=t.closest?.('.tr .cov,.qi .cov')||null;if(c!==cardFor||c&&!c.isConnected){cardLeave();if(c&&!e.buttons){cardFor=c;cardSoon=setTimeout(()=>cardShow(c),performance.now()-cardLast<300?160:480)}}
  if(e.buttons)return;const r=t.closest?.('.tr,.qi')||null;if(r!==hot){if(r)dress(r);else undress()}const b=t.closest?.('.al')||null;if(b!==hotTile){if(b)dressTile(b);else undressTile()}},{passive:true});
for(const t of['pointerdown','wheel','keydown'])addEventListener(t,()=>{cardLeave();if(t!=='wheel')tipLeave()},{capture:true,passive:true});
for(const k of['state','song'])HD.on(k,()=>{if(hot?.isConnected)dress(hot)});

/* ---- the time under the pointer, on the progress bar ---- and the line that is sung there. The lyrics are a big file, so they come only when the pointer stays on a song that has some */
{const line=$('line'),seek=$('seek'),ghost=el('span',null,line);ghost.id='ghost';ghost.hidden=true;let linesFor=null,lines_=[],wait;
  const timeAt=x=>{const r=seek.getBoundingClientRect(),half=line.classList.contains('on')?1.5:6,d=A[live].duration||cur?.d||0;return Math.max(0,Math.min(1,(x-r.left-half)/(r.width-2*half)))*d};
  const off=()=>{clearTimeout(wait);wait=null;ghost.hidden=true;$('seektip')?.remove()};let lastX=0;
  const show=()=>{if(!cur||cur.gone||$('menu'))return off();const t=timeAt(lastX),r=line.getBoundingClientRect();if(linesFor!==cur&&window.LYRICS){linesFor=cur;lines_=cur.ly&&window.LYRICS[cur.i]?inTime(linesOf(cur)):[]}
    ghost.hidden=false;ghost.style.left=lastX-r.left+'px';const f=$('seektip')||overIt('seektip',line);f.replaceChildren();el('b',fmt(Math.floor(t)),f);const x=linesFor===cur?lines_.findLast(x=>x.at<=t+.05):null;if(x?.t.trim())words(el('div',null,f,'cut'),x.t);settle(f,{left:lastX,width:0,top:r.top,bottom:r.bottom},true)};
  line.addEventListener('pointermove',e=>{if(e.pointerType==='touch')return;lastX=e.clientX;if(e.target.closest('#ticks button'))return off();show();if(!wait&&cur?.ly&&!window.LYRICS)wait=setTimeout(()=>withLyrics(()=>{if($('seektip'))show()}),350)});line.addEventListener('pointerleave',off);HD.on('song',off);
  line.oncontextmenu=e=>{if(!cur||cur.gone)return;e.preventDefault();off();const s=cur,t=e.clientX?timeAt(e.clientX):A[live].currentTime,at=fmt(Math.floor(t)),wave=setting('wavebar',true),tint=setting('tinted',true);
    HD.menu(...where(e,line),[{t:'Play from '+at,i:'play',f:()=>goMark(s,t)},{t:'Bookmark '+at,i:'edit',f:()=>{HD.mark(s,Math.round(t*10)/10);HD.say('Bookmarked at '+at+'.',()=>editMark(s,Math.round(t*10)/10),'Add a note')}},null,{t:'Waveform',on:wave,f:()=>HD.setWavebar(!wave)},{t:'Colours of its sound',on:tint,f:()=>HD.setTinted(!tint)},{t:'Height of the waveform…',i:'gear',f:()=>HD.settings('bar')}],seek)}}

/* ---- right-click on the player bar ---- */
$('now').oncontextmenu=$('marks').oncontextmenu=e=>{if(!cur?.al)return;e.preventDefault();songMenu(...where(e,$('now')),[cur],null,()=>{A[live].currentTime=0;if(!sounding())HD.toggle()},[{t:'Show it in the list',i:'spot',key:keyName(HD.KEYS.spot),f:HD.spot}],'Start over')};
$('btns').oncontextmenu=e=>{e.preventDefault();const s=(m,t)=>({t,on:shuffle===m,f:()=>{HD.setShuffle(m)}}),r=(m,t)=>({t,on:repeat===m,f:()=>HD.setRepeat(m)}),z=(m,t)=>({t,on:m==='end'?sleepAt==='end':false,f:()=>{HD.sleep(m==='end'&&sleepAt==='end'?null:m);HD.say(sleepAt?'The music stops '+(m==='end'?'after this song.':'in '+m+' minutes.'):'The sleep timer is off.')}});
  HD.menu(...where(e,$('btns')),[z('end','Stop after this song'),z(30,'Stop in 30 minutes'),...sleepAt>0?[{t:'Sleep timer off',on:false,f:()=>HD.sleep(null)}]:[],null,s('','Shuffle: off'),s('songs','Shuffle: songs'),s('albums','Shuffle: albums'),null,r('','Repeat: off'),r('all','Repeat: all'),r('one','Repeat: this song')],$('pp'))};
$('volu').oncontextmenu=e=>{e.preventDefault();const v=$('vol'),to=n=>({t:n+'%',on:+v.value===n&&!muted,f:()=>{v.value=n;v.oninput();v.onchange()}}),l=$('level');
  HD.menu(...where(e,$('volu')),[to(25),to(50),to(75),to(100),null,{t:'Volume levelling',i:'vol',sub:[...l.options].map(o=>({t:o.textContent,on:l.value===o.value,f:()=>{l.value=o.value;l.onchange()}}))},...snd.on?[{t:'Equaliser',on:eq.on,f:()=>{HD.setEq({on:!eq.on});HD.refresh('eq')}}]:[],{t:'Open the equaliser',i:'eq',key:keyName(HD.KEYS.eq),f:()=>need('eq')}],$('volb'))};
$('end').oncontextmenu=e=>{e.preventDefault();HD.menu(...where(e,$('end')),[{head:'Buttons here'},...barButtons().map(([i,t])=>({t,on:!barOff().includes(i),f:()=>showButton(i,barOff().includes(i))})),null,{t:'Player bar…',i:'gear',f:()=>HD.settings('bar')}])};
