/* ---- what comes up under the pointer ---- buttons, names and cards are made only for the one thing it is on, so that scrolling costs nothing more */
const topmost=e=>e.closest?.('dialog')||e.ownerDocument.fullscreenElement||e.ownerDocument.body;
const overIt=(id,near,cls='pop')=>{$(id)?.remove();const f=el('div',null,topmost(near),cls);f.id=id;return f};
/* at a place, but inside the window, which may be the mini player */
const inside=(f,x,y)=>{const w=f.ownerDocument.defaultView;f.style.left=Math.max(4,Math.min(x,w.innerWidth-f.offsetWidth-4))+'px';f.style.top=Math.max(4,Math.min(y,w.innerHeight-f.offsetHeight-4))+'px'};
/* above or below a thing */
const settle=(f,r,above,left)=>{const H=f.ownerDocument.defaultView.innerHeight,h=f.offsetHeight;let y=above?r.top-h-7:r.bottom+6;if(y<4)y=r.bottom+7;else if(y+h>H-4)y=r.top-h-7;inside(f,left??r.left+r.width/2-f.offsetWidth/2,y)};

/* ---- the words that come up ---- the browser's own would come late, and look different, so nothing in Oli has a title. An element can have
   "tip", the name of a button, with the key that does the same, or a short fact: it comes soon
   "hint", what a click does or what else there is to know: it comes when the pointer rests
   and a text with the class "cut" goes on in place where it is cut off, by itself */
const TIPKEYS={be:'eq',bf:'spectrum',bl:'lyrics',bd:'details',bq:'queue',prev:'prev',next:'next',pp:'play',mini:'mini',full:'full',bh:'help',bm:'mark',bsing:'sing',sides:'middle',bback:'back',ahead:'forward'};
$('app').hint='About Oli';$('ck').tip='Find or do anything';
const SOON=320,RESTS=950;let tipBox=null,tipAt=null,hushed=null,tipSoon=[],tipLast=-1e9;
const isCut=e=>e.classList.contains('cut')&&e.scrollWidth>e.clientWidth;
/* what there is to say here: {at, name, cut, hint}. A button does not tell what is around it, but a name in a line of names does */
const tipOf=target=>{let x={at:null,name:null,cut:null,hint:''};for(let e=target;e?.nodeType===1;e=e.parentElement){if(!x.cut&&isCut(e))x.cut=e;if(e.tip&&!x.cut)x.name=e;x.hint||=e.hint||'';/* a name has a card, see 8ha-about.js */if(e.matches('.nm')&&(e.who||e.album)&&!isCut(e.closest('.cut')||e))return null;if(x.cut||x.name||x.hint)x.at??=e;if(x.name||/^(BUTTON|INPUT|SELECT|A)$/.test(e.tagName)&&!e.matches('.one>.nm'))break}return x.at&&x};
function tipLeave(){tipSoon.forEach(clearTimeout);tipSoon=[];if(tipBox){tipBox.remove();tipBox=null;tipLast=performance.now()}tipAt=null}
const tipShow=(x,all)=>{const{at,name,cut}=x,hint=all&&x.hint,menu=at.ownerDocument.getElementById('menu');if(!at.isConnected)return tipLeave();if(menu&&!at.closest('#menu,#submenu')||document.body.classList.contains('moving'))return;if(!name&&!cut&&!hint)return;
  /* the hint joins what is there already */
  const place=f=>{const r=(name||cut||at).getBoundingClientRect(),line=f.firstChild;
    /* over the button of the volume is its slider, so its name goes beside it */
    if(at.closest('.opens')?.id==='volu'){const b=f.getBoundingClientRect();return inside(f,r.left-b.width-6,r.top+r.height/2-b.height/2)}if(!cut)return settle(f,r,/* the controls of a panel are right below its heading */at.handle||!!at.closest('#bar,#msheet'),name?undefined:r.left);
    /* the same letters at the same place, and then the rest */
    const s=at.ownerDocument.defaultView.getComputedStyle(cut);line.style.font=s.font;line.style.color=s.color;const l=line.firstChild.getBoundingClientRect(),b=f.getBoundingClientRect(),high=parseFloat(s.lineHeight)||l.height;inside(f,r.left+parseFloat(s.paddingLeft)-(l.left-b.left),r.top+r.height/2-high/2-(line.getBoundingClientRect().top-b.top))};
  if(hint&&tipBox?.isConnected){el('div',hint,tipBox,'m');return place(tipBox)}tipBox?.remove();
  const f=tipBox=overIt('tipname',at),line=name||cut?el('div',null,f):null;f.setAttribute('role','tooltip');
  if(name){const a=TIPKEYS[name.id]||(name.classList.contains('spot')?'spot':name.classList.contains('sing')?'sing':null),k=a&&HD.KEYS[a];el('span',name.tip.replace(/ \([^()]{1,8}\)/,''),line);if(k)el('kbd',keyName(k),line)}else if(cut)el('span',cut.textContent,line);
  if(hint)el('div',hint,f,line?'m':'');place(f)};
const tipStart=(target,soon)=>{const x=tipOf(target);if(x&&x.at===tipAt)return;tipLeave();if(!x){hushed=null;return}if(x.at===hushed)return;hushed=null;tipAt=x.at;
  if(x.name||x.cut)tipSoon.push(setTimeout(tipShow,soon||performance.now()-tipLast<500?40:SOON,x,false));if(x.hint)tipSoon.push(setTimeout(tipShow,RESTS,x,true))};
/* a press ends it until the pointer has been somewhere else */
const tipHush=()=>{hushed=tipAt;tipLeave()};
/* a button that now does something else, such as Play and Pause, says so */
for(const k of['state','song'])HD.on(k,()=>{if(tipBox&&tipAt?.isConnected&&tipAt.tip)tipShow(tipOf(tipAt),false)});

/* a card about the song or the album whose cover the pointer rests on */
let cardFor=null,cardSoon,cardLast=-1e9;
function cardLeave(){clearTimeout(cardSoon);cardFor=null;if($('card')){$('card').remove();cardLast=performance.now()}}
const cardTop=(f,a,name,...lines)=>{const cover=HD.cover(a,112,f);
  /* the small cover is there at once, and the sharp one comes over it */
  if(a.v&&a.c&&!a.noCover){const g=el('img',null,cover);g.alt='';g.decoding='async';g.onerror=()=>g.remove();setCoverImg(g,a,()=>g.remove())}
  const d=el('div',null,f,'t');el('b',name,d);for(const[t,c]of lines)if(t)el('div',t,d,c)};
const cardShow=c=>{if(!c.isConnected||$('menu')||document.body.classList.contains('moving'))return;const tile=c.closest('.al,.ah');if(tile)return tile.album&&albumCard(c,tile);const s=c.closest('.tr,.qi')?.song;if(!s?.al||s.gone)return;const f=overIt('card',c),a=s.al;
  cardTop(f,a,s.t,[list(s.a),'m'],[a.t+(a.y?' · '+a.y.slice(0,4):'')]);const p=plays[s.i],dl=el('dl',null,f);
  for(const[n,v]of[['Music',list(s.c)],['Lyrics',list(s.l)],['Film',s.sure&&s.film?.d.length?'directed by '+list(s.film.d):''],['Sound',[quality(a.q),s.d?fmt(s.d):''].filter(Boolean).join(' · ')],['Played',p?many(p[0],'time')+', last on '+fullDay(p[1]):'Never'],['Rating',rate[s.i]?'★'.repeat(rate[s.i]):''],['Note',(marks[s.i]||[]).find(e=>e[0]===null)?.[1]||'']])if(v){el('dt',n,dl);el('dd',v,dl)}
  const row=c.closest('.tr,.qi').getBoundingClientRect();settle(f,row,false,c.getBoundingClientRect().left)};
/* the first songs of the album. What a click does comes a little later, as everywhere */
const CARDSONGS=8;
const albumCard=(c,tile)=>{const a=tile.album,f=overIt('card',c),n=a.s.length;cardTop(f,a,a.t,[[a.y?.slice(0,4),list(a.by)].filter(Boolean).join(' · '),'m'],[many(n,'song')+' · '+long(sum(a.s))],[quality(a.q),'m']);
  const l=el('ol',null,f,'m');for(const s of a.s.slice(0,n>CARDSONGS?CARDSONGS-1:n))el('li',s.t,l,'cut');if(n>CARDSONGS)el('li','and '+(n-CARDSONGS+1)+' more',l);const place=()=>settle(f,c.getBoundingClientRect(),false,c.getBoundingClientRect().left);place();
  if(tile.hint)cardSoon=setTimeout(()=>{if(f.isConnected){el('p',tile.hint,f,'m');place()}},RESTS-SOON)};
const cardStart=(c,soon)=>{cardLeave();if(c){cardFor=c;cardSoon=setTimeout(()=>cardShow(c),soon??(performance.now()-cardLast<300?160:480))}};

/* buttons on the row the pointer is on: play on the cover, "Play next" and "More" over the time */
let hot=null;function undress(){if(!hot)return;for(const b of hot.querySelectorAll('.pl,.acts'))b.remove();hot.classList.remove('hot');hot=null}
const small=(par,n,label,f)=>{const b=put(el('button',null,par,'ic'),n,label);b.tabIndex=-1;b.onclick=e=>{e.stopPropagation();f(e)};return b};
/* a row in Details is a button, so what is on its number is a span: Enter does the same. The second click of a double one, and a slow one too, must not stop what the first has started */
let rowPlayed=-1e9;function dressRow(r,s){const on=s===cur&&sounding(),b=put(el('span',null,r.firstChild,'pl'),on?'pause':'play',on?'Pause':'Play '+s.t);b.tip='';b.setAttribute('role','button');for(const t of['click','dblclick'])b.addEventListener(t,e=>{e.stopPropagation();e.preventDefault();if(t!=='click'||e.detail>1||performance.now()-rowPlayed<700)return;rowPlayed=performance.now();if(s===cur)HD.toggle();else r.play()})}
function dress(r){undress();const s=r.song;if(!s||s.gone)return;hot=r;r.classList.add('hot');if(r.classList.contains('sg'))return dressRow(r,s);const inQueue=r.classList.contains('qi'),here=inQueue?r.at===pos:s===cur,play=()=>here?HD.toggle():inQueue?queueList.go(r.at):playRows(r.at),on=here&&sounding(),cover=r.querySelector(inQueue?'.cov,.nr':'.cov');
  const playButton=par=>{const b=small(par,on?'pause':'play',on?'Pause':'Play '+s.t,play);b.classList.remove('ic');return b};if(cover){const b=playButton(cover);b.className='pl';b.tip=''}if(inQueue)return;
  const cell=r.querySelector('[data-c=d]')||r.querySelector('[data-c=t]')||r.lastChild,box=el('span',null,cell,'acts');box.dataset.over=cell.dataset.c;if(!cover)playButton(box).className='ic';
  small(box,'after','Play next',()=>playAfter([s]));small(box,'dots','More',e=>{const q=e.currentTarget.getBoundingClientRect();r.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,clientX:q.left,clientY:q.bottom+2}))})}
/* on the cover of an album. A button can't hold buttons, so these are spans, and the menu has the same for the keyboard */
let hotTile=null;const undressTile=()=>{hotTile?.querySelector('.over_')?.remove();hotTile=null};
function dressTile(b){undressTile();const a=b.album,c=b.querySelector('.cov');if(!a?.s.length||!c)return;hotTile=b;const box=el('span',null,c,'over_'),add=(n,label,f)=>{const x=el('span',null,box,'rnd '+n);x.append(ic(n));x.tip=label;x.setAttribute('role','button');x.setAttribute('aria-label',label+': '+a.t);for(const t of['click','dblclick'])x.addEventListener(t,e=>{e.stopPropagation();e.preventDefault();if(t==='click')f(x)})};
  add('play','Play',()=>{setMode(shuffle==='songs'?'':shuffle);HD.play(a.s,0)});if(c.offsetWidth>=90)add('plus','Add',x=>HD.addMenu(x,a.s))}
/* the mini player has a page of its own, with no rows and no covers to point at */
const hovers=doc=>{doc.addEventListener('pointerover',e=>{if(e.pointerType==='touch')return;const t=e.target;if(t.nodeType!==1)return;
    const c=t.closest('.rnd')?null:t.closest('.tr .cov,.qi .cov,.al .cov,.ah .cov');if(c!==cardFor||c&&!c.isConnected){if(c&&!e.buttons)cardStart(c);else cardLeave()}
    if(e.buttons)return tipLeave();if(c)tipLeave();else tipStart(t);
    const r=t.closest('.tr,.qi,.sg');if(r!==hot){if(r)dress(r);else undress()}const b=t.closest('.al,.ah');if(b!==hotTile){if(b)dressTile(b);else undressTile()}},{passive:true});
  doc.documentElement.addEventListener('pointerleave',()=>{tipLeave();cardLeave();undress()});
  /* moving with the Tab key or the arrows shows the same. A dialog that puts the focus on its first button does not */
  let moved=-1e9;for(const t of['pointerdown','wheel','keydown'])doc.defaultView.addEventListener(t,e=>{cardLeave();if(t==='pointerdown')tipHush();else tipLeave();if(t==='keydown'&&/^(Tab|Arrow)/.test(e.key))moved=performance.now()},{capture:true,passive:true});
  doc.addEventListener('focusin',e=>{const t=e.target;if(performance.now()-moved>300||!t.matches(':focus-visible'))return;if(t.hint)t.setAttribute('aria-description',t.hint);const c=t.matches('.al')&&t.querySelector('.cov');if(c)cardStart(c,480);else tipStart(t.querySelector('.cut')||t,true)})};
hovers(document);
for(const k of['state','song'])HD.on(k,()=>{if(hot?.isConnected)dress(hot)});

/* ---- the time under the pointer, on the progress bar ---- and the line that is sung there. The lyrics are a big file, so they come only when the pointer stays on a song that has some */
{const line=$('line'),seek=$('seek'),ghost=el('span',null,line);ghost.id='ghost';ghost.hidden=true;let linesFor=null,lines_=[],wait;
  const timeAt=x=>{const r=seek.getBoundingClientRect(),half=line.classList.contains('on')?1.5:6,d=A[live].duration||cur?.d||0;return Math.max(0,Math.min(1,(x-r.left-half)/(r.width-2*half)))*d};
  const off=()=>{clearTimeout(wait);wait=null;ghost.hidden=true;$('seektip')?.remove()};let lastX=0;
  /* only where a click goes somewhere: beside the slider may be the reels of a tape */
  const beside=()=>{const r=seek.getBoundingClientRect();return lastX<r.left||lastX>r.right};
  const show=()=>{if(!cur||cur.gone||$('menu')||beside())return off();const t=timeAt(lastX),r=line.getBoundingClientRect();if(linesFor!==cur&&window.LYRICS){linesFor=cur;lines_=cur.ly&&window.LYRICS[cur.i]?inTime(linesOf(cur)):[]}
    ghost.hidden=false;ghost.style.left=lastX-r.left+'px';const f=$('seektip')||overIt('seektip',line);f.replaceChildren();el('b',fmt(Math.floor(t)),f);const x=linesFor===cur?lines_.findLast(x=>x.at<=t+.05):null;if(x?.t.trim())words(el('div',null,f,'cut'),x.t);settle(f,{left:lastX,width:0,top:r.top,bottom:r.bottom},true)};
  line.addEventListener('pointermove',e=>{if(e.pointerType==='touch')return;lastX=e.clientX;if(e.target.closest('#ticks button'))return off();show();if(!wait&&cur?.ly&&!window.LYRICS)wait=setTimeout(()=>withLyrics(()=>{if($('seektip'))show()}),350)});line.addEventListener('pointerleave',off);HD.on('song',off);
  line.oncontextmenu=e=>{if(!cur||cur.gone)return;e.preventDefault();off();const s=cur,t=e.clientX?timeAt(e.clientX):A[live].currentTime,at=fmt(Math.floor(t)),wave=!!waveKind();
    HD.menu(...where(e,line),[{t:'Play from '+at,i:'play',f:()=>goMark(s,t)},{t:'Bookmark '+at,i:'edit',f:()=>{HD.mark(s,Math.round(t*10)/10);HD.say('Bookmarked at '+at+'.',()=>editMark(s,Math.round(t*10)/10),'Add a note')}},null,{t:'Waveform',on:wave,f:()=>HD.setWavebar(!wave)},{t:'Shape of the progress',sub:()=>barPicks('prog').filter((x,i)=>i<3||bar_.arr!=='wide')},{t:'Colours of its sound',on:tintOn,f:()=>HD.setTinted(!tintOn)},...barWay()],seek)}}

/* ---- right-click on the player bar ---- */
$('btns').oncontextmenu=e=>{e.preventDefault();e.stopPropagation();const s=(m,t)=>({t,on:shuffle===m,f:()=>{HD.setShuffle(m)}}),r=(m,t)=>({t,on:repeat===m,f:()=>HD.setRepeat(m)}),z=(m,t)=>({t,on:sleepAt===m,f:()=>{if(sleepAt!==m)return sleepIn(m)();HD.sleep(null);HD.say('The sleep timer is off.')}});
  HD.menu(...where(e,$('btns')),[z('end','Stop after this song'),z('album','Stop after this album'),z(30,'Stop in 30 minutes'),...sleepAt>0?[{t:'Sleep timer off',on:false,f:()=>HD.sleep(null)}]:[],null,s('','Shuffle: off'),s('songs','Shuffle: songs'),s('albums','Shuffle: albums'),null,r('','Repeat: off'),r('all','Repeat: all'),r('one','Repeat: this song'),null,{t:'Buttons here',sub:()=>BARMID.map(([k,t])=>({t,on:bar_[k],f:()=>setBar({[k]:!bar_[k]})}))},...barWay().slice(1)],$('pp'))};
$('volu').oncontextmenu=e=>{e.preventDefault();e.stopPropagation();const v=$('vol'),to=n=>({t:n+'%',on:+v.value===n&&!muted,f:()=>{v.value=n;v.oninput();v.onchange()}}),l=$('level');
  HD.menu(...where(e,$('volu')),[to(25),to(50),to(75),to(100),null,{t:'Volume levelling',i:'vol',sub:[...l.options].map(o=>({t:o.textContent,on:l.value===o.value,f:()=>{l.value=o.value;l.onchange()}}))},...snd.on?[{t:'Equaliser',on:eq.on,f:()=>{HD.setEq({on:!eq.on});HD.refresh('eq')}}]:[],{t:'Open the equaliser',i:'eq',key:keyName(HD.KEYS.eq),f:()=>need('eq')},null,{t:'Volume here',sub:()=>barPicks('vol')},...barWay().slice(1)],$('volb'))};
