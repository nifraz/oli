/* ---- the player bar ---- its style, what is on it and in which order. One setting, "bar", holds the style and only what differs from it.
   The parts are always the same elements: a style is a grid in the style sheet and some sizes */
const BARSTYLES={two:['Two by two','Volume under the buttons, stars above the panels',{arr:'two',high:88,prog:'wave',look:'light',song:380}],
  row:['One row','Everything on one line',{arr:'row',high:88,prog:'wave',look:'light',song:300}],
  centre:['Centred','The buttons in the exact middle, above the progress',{arr:'centre',high:92,prog:'wave',look:'light',song:380}],
  wide:['Wide waveform','From edge to edge, all else below it',{arr:'wide',high:128,prog:'wave',look:'light',song:420}],
  slim:['Slim','Low, with the progress as a line on the edge',{arr:'row',high:52,prog:'edge',look:'light',song:380}],
  island:['Island','A round box that stands free',{arr:'two',high:92,prog:'wave',look:'float',song:360}]};
/* what can be at the right, in its first order. l1 and l2 are lines between groups */
const BARTOOLS={be:['Equaliser','eq'],bf:['Spectrum','spectrum'],l1:null,bl:['Lyrics','lyrics'],bd:['Details','details'],bq:['Playing','queue'],l2:null,sleep:['Sleep timer','timer'],mini:['Mini player','mini'],full:['Full screen','full'],bm:['Bookmark this moment','mark'],bsing:['Sing along','mic']};
const BARPANELS={be:'eq',bf:'spectrum',bl:'lyrics',bd:'details',bq:'queue'},BARLOW={row:48,two:84,centre:84,wide:104},BARHIGH=160,BARSONG=[220,560];
/* the lists of choices, the first of each as it is at first */
const BARCHOICES={place:[['bottom','Bottom'],['top','Top']],play:[['disc','Filled'],['ring','Ring'],['plain','Plain']],vol:[['slider','Slider'],['icon','Opens'],['none','None']],marks:[['both','Stars and heart'],['heart','Heart'],['none','None']],
  right:[['length','Length'],['left','Time left']],aud:[['beside','Beside the stars'],['under','Under the names'],['none','Nowhere']],narrow:[['fold','Goes into “More”'],['rows','A second row']],rest:[['more','Under “More”'],['none','Nowhere']],thick:[[false,'Fine'],[true,'Thick']],
  prog:[['wave','Waveform'],['stand','Standing'],['line','Line'],['edge','On the edge']],look:[['light','Light of the cover'],['plain','Plain'],['card','Like a panel'],['float','Island']],arr:[['row'],['two'],['centre'],['wide']]};
const BARLINES=[['singers','Singers'],['album','Film and year'],['composer','Composer'],['words','Lyricist']],BARFILE=[['format','Format'],['depth','Bits and kHz'],['rate','Bitrate'],['size','File size']],BARMID=[['shuf','Shuffle'],['rep','Repeat'],['ten','Back and forward 10 s']];
const barFirst=style=>({style,...BARSTYLES[style][2],place:'bottom',play:'disc',vol:'slider',marks:'both',right:'length',aud:'beside',narrow:'fold',rest:'more',thick:false,shuf:true,rep:true,ten:false,lines:BARLINES.map(x=>x[0]),audio:BARFILE.map(x=>x[0]),tools:Object.keys(BARTOOLS),off:['bf','sleep','mini','bm','bsing']});
/* only what is right is taken, one by one */
const barRead=()=>{const had=setting('bar'),o=had&&typeof had==='object'?had:{},b=barFirst(Object.hasOwn(BARSTYLES,o.style)?o.style:'two'),some=(v,all)=>Array.isArray(v)?all.filter(k=>v.includes(k)):null;
  /* one that was changed before 3.8 keeps its eight buttons, and what was hidden on it stays hidden */
  if(o.v!==2&&(had||setting('baroff')||setting('wavebar')!==undefined)){b.rest='none';b.off=['bm','bsing']}
  for(const k in BARCHOICES)if(BARCHOICES[k].some(c=>c[0]===o[k]))b[k]=o[k];for(const[k]of BARMID)if(typeof o[k]==='boolean')b[k]=o[k];for(const[k,lo,hi]of[['high',BARLOW.row,BARHIGH],['song',...BARSONG]])if(o[k]>=lo&&o[k]<=hi)b[k]=Math.round(o[k]);
  b.lines=some(o.lines,b.lines)||b.lines;b.audio=some(o.audio,b.audio)||b.audio;b.off=some(o.off,b.tools)||b.off;if(Array.isArray(o.tools)){const t=[...new Set(o.tools)].filter(k=>Object.hasOwn(BARTOOLS,k));b.tools=[...t,...b.tools.filter(k=>!t.includes(k))]}
  /* from before there were styles */
  if(!had){b.off=[...b.off,...some(setting('baroff',[]),b.tools)||[]];if(setting('wavebar',true)===false)b.prog='line'}return b};
let bar_=barRead();
/* a window that is very low, or a page that is much enlarged, keeps its height for the panels: there the bar is the slim one, whatever was chosen */
const lowWindow=matchMedia('(max-height:479.98px)'),barNow=()=>lowWindow.matches&&!phone.matches?{...bar_,...BARSTYLES.slim[2],place:bar_.place,ten:false}:simple()?simpleBar(bar_):bar_;const barOff=()=>bar_.off;
const setBar=o=>{bar_={...bar_,...o};const first=barFirst(bar_.style),kept={v:2};for(const k in bar_)if(k==='style'||JSON.stringify(bar_[k])!==JSON.stringify(first[k]))kept[k]=bar_[k];
  HD.store.change('settings',s=>({...s,bar:Object.keys(kept).length>2||kept.style!=='two'?kept:undefined,baroff:undefined,wavebar:undefined,waveh:undefined}),{});dressBar(true)};
/* a style brings its arrangement, height, progress and background. The rest stays as it was chosen */
HD.barStyle=k=>{const o=BARSTYLES[k][2];setBar({...o,style:k,high:barLines(bar_.aud,o)})};
/* the file under the names needs a fifth line, and so a higher bar, unless it is a low one with a single line */
const barLines=(aud,o)=>{const need=o.arr==='wide'?158:o.look==='float'?108:104;return aud==='under'&&o.high>=64&&o.high<need?need:o.high};
HD.setWavebar=v=>setBar({prog:v?'wave':'line'});const waveKind=()=>{const{prog}=barNow();return prog==='line'?'':prog==='stand'?'stand':'wave'};

const barButtons=()=>Object.keys(BARTOOLS).filter(k=>BARTOOLS[k]&&(!BARPANELS[k]||P[BARPANELS[k]])&&(k!=='mini'||window.documentPictureInPicture)).map(k=>[k,BARTOOLS[k][0]]);
const showButton=(k,yes)=>setBar({off:yes?bar_.off.filter(x=>x!==k):[...bar_.off,k]});

/* ---- fitting ---- all is shown first. While the progress is too short or two parts touch, one thing gives way, in this order.
   At the end, what did not have to go comes back. Nothing here depends on the song, so nothing moves with it */
const GIVES=['bsing','bm','sleep','bf','mini','song320','be','full','aud','vol','stars','song260','bd','bl','ten','shuf','rep','song200','bq'];
let barAt={cover:70,fits:3,arr:'two',thin:false,gone:new Set()},barKey='',barSaid='';
const barPhone=()=>narrow.matches;
const barTight=()=>{const wide=e=>e.clientWidth,text=$('now').clientWidth-barAt.cover-12;if(barAt.arr==='rows'?text<(innerWidth<560?130:220):barAt.thin?text<230:barAt.arr==='centre'?text<150:wide($('line'))<300)return true;if($('bar').scrollWidth>wide($('bar'))+1)return true;
  const r=['now','btns','volu','pos','marks','end'].map(i=>$(i)).filter(e=>e.getClientRects().length).map(e=>{const q=e.getBoundingClientRect(),o={l:q.left,r:q.right,t:q.top,b:q.bottom};
    /* what is in it may stick out on either side, also when it was pressed to no width at all */
    if(e.id!=='now')for(const c of e.children)if(c.offsetWidth&&getComputedStyle(c).position!=='absolute'){const x=c.getBoundingClientRect();o.l=Math.min(o.l,x.left);o.r=Math.max(o.r,x.right)}return o});
  return r.some((p,i)=>r.some((q,j)=>j>i&&p.l<q.r-1&&q.l<p.r-1&&p.t<q.b-1&&q.t<p.b-1))};
function barShow(){const o=barNow(),g=barAt.gone,b=$('bar'),can=new Set(barButtons().map(x=>x[0])),phone=barPhone(),here=o.tools.filter(k=>!BARTOOLS[k]||can.has(k)&&!(phone&&(k==='mini'||k==='full'))),/* a timer that runs is in sight */shown=here.filter(k=>!o.off.includes(k)||k==='sleep'&&!!sleepAt&&o.rest==='more'),folded=here.filter(k=>BARTOOLS[k]&&(shown.includes(k)?g.has(k):o.rest==='more'));
  let song=o.song;for(const k of g)if(k.startsWith('song'))song=Math.min(song,+k.slice(4));b.style.setProperty('--song',song+'px');
  $('volu').hidden=o.vol==='none'||phone;$('volu').classList.toggle('opens',o.vol==='icon'||g.has('vol'));b.classList.toggle('nostars',o.marks!=='both'||g.has('stars'));b.classList.toggle('noheart',o.marks==='none');b.classList.toggle('nofile',o.aud!=='beside'||!o.audio.length||g.has('aud'));
  $('shuf').hidden=!o.shuf||g.has('shuf');$('rep').hidden=!o.rep||g.has('rep');$('bback').hidden=$('ahead').hidden=!o.ten||g.has('ten');
  /* the line between two groups goes when one of them is empty */
  let seen=false,line=null;for(const k in BARTOOLS)$(k).hidden=true;for(const k of shown){if(!BARTOOLS[k]){if(seen)line=k;continue}if(g.has(k))continue;if(line)$(line).hidden=false;line=null;$(k).hidden=false;seen=true}
  const m=$('barmore');m.hidden=!folded.length;m.folded=folded;const said='More: '+folded.map(k=>BARTOOLS[k][0]).join(', ');if(said!==barSaid)put(m,'dots',barSaid=said)}
/* on a phone it is one row: the cover, the title and singers, play and next. All else is in the window of the song that plays, which a tap on it opens */
function dressBar(must){const o=barNow(),low=lowWindow.matches&&!phone.matches,small=phone.matches,w=innerWidth,fs=setting('fs',13),root=document.documentElement,key=[w,low,simple(),finger.matches,fs,root.dataset.shape,...['rad','gap','ff','fh'].map(k=>root.style.getPropertyValue('--'+k))].join();if(!must&&key===barKey)return;barKey=key;const b=$('bar'),grow=Math.max(1,fs/13);
  const rows=!low&&barPhone()||o.prog!=='edge'&&(w<940&&o.arr!=='wide'||w<=1200&&o.narrow==='rows'&&(o.arr==='row'||o.arr==='two')),arr=small?'phone':rows?'rows':o.arr==='row'&&w<1100&&o.prog!=='edge'?'two':o.arr,thin=small||o.prog==='edge'&&(arr==='row'||arr==='two'||arr==='centre');
  const high=Math.round(Math.max(o.high,BARLOW[arr]||0)*grow),pad=small?5:high<64&&!rows?6:9,room=small?46:rows?Math.round(70*grow):high-2*pad-(o.look==='float'?2:0),cover=arr==='wide'?room-Math.round((room-4)*.36)-4:room,wave=arr==='wide'?room-cover-4:arr==='centre'?room-42:rows?44:room;
  const was=[barAt.cover,barAt.fits].join();barAt={cover,wave:Math.max(16,wave),arr,thin,gone:new Set(),/* under a finger the names stand further apart */fits:Math.max(1,Math.floor((cover+3-1.4*fs)/(finger.matches?Math.max(24,1.302*fs):1.302*fs)))};
  b.className=['a-'+arr,'l-'+o.look,'p-'+(small?'plain':o.play),thin?'thin':''].join(' ').trim();document.body.classList.toggle('bartop',o.place==='top');for(const[k,v]of[['--cover',cover],['--pad',pad],['--wave',barAt.wave]])b.style.setProperty(k,v+'px');b.style.height=rows?'':high+'px';placeTimes();
  if($('end').lastChild!==$('barmore')||o.tools.some((k,i)=>$('end').children[i]!==$(k)))$('end').append(...o.tools.map(k=>$(k)),$('barmore'));
  const gone=barAt.gone;barShow();if(!small)for(const g of GIVES){if(!barTight())break;const wide=+g.slice(4);if(g.startsWith('song')?o.song<=wide||thin||rows||arr==='centre':g in BARTOOLS?$(g).hidden:g==='aud'?b.classList.contains('nofile'):g==='vol'?$('volu').hidden||o.vol!=='slider':g==='stars'?o.marks!=='both':!o[g])continue;gone.add(g);barShow()}
  for(const g of[...gone].reverse()){gone.delete(g);barShow();if(barTight()){gone.add(g);barShow()}}
  document.documentElement.style.setProperty('--barh',b.offsetHeight+parseFloat(getComputedStyle(b).marginTop)+parseFloat(getComputedStyle(b).marginBottom)+'px');
  if(must||was!==[cover,barAt.fits].join())showNow();paintBarSet();paintWave(true)}
addEventListener('resize',()=>dressBar());

/* ---- the song on it ---- */
const fileFacts=s=>{const h=k=>bar_.audio.includes(k),q=/^\d/.test(s.q||s.al?.q||'')?s.q||s.al.q:'';return[[h('format')&&s.f?.split('.').pop().toUpperCase(),h('depth')&&quality(q)],[h('rate')&&s.r&&count(s.r)+' kbps',h('size')&&s.z&&(s.z/1024).toFixed(1)+' MB']].map(l=>l.filter(Boolean).join(' · ')).filter(Boolean)};
/* the names of the next song fade in, and its cover when it is of another album */
let nowWas=null;function showNow(){const n=$('now'),r=$('marks'),was=nowWas;nowWas=cur;if(was!==cur)Promise.resolve().then(()=>{for(const e of n.children)if(!e.matches('.cov')||was?.al!==cur?.al)fadeIn(e,200)});n.replaceChildren();r.replaceChildren();titleSong();const{cover,fits}=barAt,tap=phone.matches&&!!cur;for(const[k,v]of[['role','button'],['tabindex',0],['aria-haspopup','dialog']])tap?n.setAttribute(k,v):n.removeAttribute(k);if(!cur){const c=el('div',null,n,'cov');c.style.width=c.style.height=cover+'px';c.append(ic('note'));el('span','Pick a song to start.',n,'m');paintState();paintTime();return}
  if(tap){HD.cover(cur.al,cover,n);const d=el('div',null,n);el('b',cur.t,d,'cut');el('div',list(cur.a)||cur.al?.t||'',d,'m s cut');paintState();paintTime();return}
  const s=cur,al=s.al,has=k=>bar_.lines.includes(k),named=(line,all,kind)=>people(all,kind,line,'in_');const pic=HD.cover(al,cover,n);if(al)opens(pic,al);const d=el('div',null,n);el('b',s.t,d,'cut');const parts=[];
  if(has('singers')&&s.a.length)parts.push(l=>named(l,s.a,'a'));if(al&&has('album'))parts.push(l=>{const b=el('button',al.t,l,'nm');b.album=al;b.onclick=()=>HD.only('al',al.p);if(al.y)l.append(' · '+al.y.slice(0,4))});
  if(al){const by=[['Music: ',s.c,'c',has('composer')],['Words: ',s.l,'l',has('words')]].filter(x=>x[3]&&x[1].length);if(by.length)parts.push(l=>by.forEach(([word,all,kind],i)=>{l.append((i?' · ':'')+word);named(l,all,kind)}))}
  const file=al?fileFacts(s):[];if(bar_.aud==='under'&&file.length)parts.push(l=>l.append(file.join(' · ')));
  /* what has no line of its own goes on the last one */
  let line;parts.forEach((f,i)=>{if(i<fits)line=el('div',null,d,'m s cut');else line.append(' · ');f(line)});
  if(al){const a=el('span',null,r,'file');for(const t of file)el('span',t,a);stars(s,r);heart(s,r)}paintState();paintTime()}
const paintRight=(at,d)=>$('t1').textContent=bar_.right==='left'&&cur?'−'+fmt(Math.max(0,Math.floor(d)-Math.floor(at))):fmt(d);
$('t1').hint='Click for the length or the time left';$('t1').onclick=()=>{setBar({right:bar_.right==='left'?'length':'left'})};
put($('bback'),'back','Back 10 seconds').onclick=()=>jump(-10);put($('ahead'),'ahead','Forward 10 seconds').onclick=()=>jump(10);put($('bm'),'mark','Bookmark this moment').onclick=()=>HD.markNow();put($('bsing'),'mic','Sing along').onclick=()=>HD.sing();
$('barmore').onclick=()=>menuUnder($('barmore'),$('barmore').folded.map(k=>{const[t,i]=BARTOOLS[k],a=TIPKEYS[k],p=BARPANELS[k];return{t,i,key:a&&HD.KEYS[a]?keyName(HD.KEYS[a]):'',...p?{on:HD.ui.shown(p)}:k==='mini'?{on:!!mini}:k==='sleep'?{on:!!sleepAt}:{on:false},...k==='sleep'?{sub:sleepItems}:{f:()=>$(k).click()}}}));

/* ---- its settings ---- */
/* small pictures of the styles: [left, top, width, height, kind], in hundredths of the width and pixels */
const BARPICS={two:[[3,12,13,28],[19,16,16,4],[19,25,20,3],[47,13,6,12,'a'],[43,32,14,3],[61,11,18,30,'w'],[83,16,13,4],[82,31,15,6]],row:[[3,12,13,28],[19,19,12,4],[19,28,14,3],[36,20,6,12,'a'],[44,25,8,3],[55,11,16,30,'w'],[74,24,9,4],[85,23,12,6]],
  centre:[[3,12,13,28],[19,18,12,4],[19,27,15,3],[47,6,6,12,'a'],[34,24,32,20,'w'],[83,14,13,4],[82,30,15,6]],wide:[[3,5,94,16,'w'],[3,27,9,20],[15,31,18,4],[15,39,14,3],[42,31,6,12,'a'],[78,35,19,6]],
  slim:[[0,24,38,2,'a'],[3,31,7,16],[13,34,18,4],[13,41,14,3],[45,33,6,12,'a'],[74,36,23,6]],island:[[3,6,94,40,'box'],[7,14,10,24],[20,18,14,4],[20,27,17,3],[45,14,6,12,'a'],[41,32,13,3],[58,13,18,26,'w'],[80,17,12,4],[79,30,14,5]]};
const barSet=$('set').querySelector('[data-s=bar]'),barPaints=[];const paintBarSet=()=>{for(const f of barPaints)f()};
{let into=barSet;const line=(name,cls='')=>{const l=el('div',null,into,'ln '+cls);el('span',name,l);return l},group=(name,note)=>{into=el('details',null,barSet,'more_');const h=el('summary',name,into);if(note)el('span',note,h,'m s')};
  const pick=(name,k,all=BARCHOICES[k],set=v=>setBar({[k]:v}))=>{const l=line(name),box=el('div',null,l,'ops');box.id='bar_'+k;options(box.id,all,()=>bar_[k],set);barPaints.push(box.paint);return box};
  const ticks=(name,id,all,has,set)=>{const l=line(name,'top'),box=el('div',null,l,'ticks_');box.id=id;tickList(id,all,has,set);barPaints.push(()=>{for(const i of box.querySelectorAll('input'))i.checked=has(i.dataset.k)})};
  const list=k=>[x=>bar_[k].includes(x),(x,yes)=>setBar({[k]:yes?[...bar_[k],x]:bar_[k].filter(y=>y!==x)})];
  /* the picture of the bar changes while the slider is held, so the slider itself is never made anew */
  const slide=(name,k,lo,hi)=>{const l=line(name),r=el('input',null,l);r.type='range';r.id='bar'+k;r.max=hi;r.setAttribute('aria-label',name);r.oninput=()=>setBar({[k]:+r.value});barPaints.push(()=>{r.min=lo();r.value=bar_[k];fill(r)});return l};
  const small=el('p','On a phone the player is always one row. Only the background, the place and the progress count there.',barSet,'m');small.id='barphone';barPaints.push(()=>small.hidden=!phone.matches);
  const cards=el('div',null,barSet,'styles');cards.id='barstyles';cards.setAttribute('role','group');cards.setAttribute('aria-label','Style');
  for(const k in BARSTYLES){const b=el('button',null,cards),p=el('span',null,b,'pic');b.dataset.k=k;for(const[x,y,w,h,c]of BARPICS[k]){const i=el('i',null,p,c);i.style.cssText='left:'+x+'%;top:'+y+'px;width:'+(c==='a'&&w===6?'12px':w+'%')+';height:'+h+'px'}el('b',BARSTYLES[k][0],b);el('span',BARSTYLES[k][1],b,'m s');b.onclick=()=>HD.barStyle(k)}
  barPaints.push(()=>{for(const b of cards.children)b.setAttribute('aria-pressed',b.dataset.k===bar_.style)});
  const same=el('button','Back to this style',barSet,'btn');same.id='barsame';same.onclick=()=>{const had=bar_;setBar(barFirst(bar_.style));HD.say('The player bar is as the style has it.',()=>setBar(had))};barPaints.push(()=>same.hidden=JSON.stringify(bar_)===JSON.stringify(barFirst(bar_.style)));
  slide('Height','high',()=>BARLOW[bar_.arr],BARHIGH);group('The song');const room=slide('Room for it','song',()=>BARSONG[0],BARSONG[1]);barPaints.push(()=>room.hidden=bar_.arr==='centre'||bar_.prog==='edge'&&bar_.arr!=='wide');ticks('Below its title','barlines',BARLINES,...list('lines'));
  pick('Sound of the file','aud',undefined,v=>setBar({aud:v,high:barLines(v,bar_)}));ticks('Shown of it','barfile',BARFILE,...list('audio'));
  group('Progress');const shape=pick('Shape','prog');barPaints.push(()=>shape.lastChild.disabled=bar_.arr==='wide');pick('Bars','thick');pick('Time at the right','right');ticks('Colours','bartint',[['tint','Of its sound: red is bass, yellow is the middle with the voice, blue is high']],()=>tintOn,(k,v)=>HD.setTinted(v));el('p','The waveform is drawn once a song has played for some seconds. It needs the sound tools.',into,'m s');
  group('Buttons');ticks('In the middle','barmid',BARMID,k=>bar_[k],(k,v)=>setBar({[k]:v}));pick('Play','play');pick('Volume','vol');pick('Rating','marks');
  group('At the right','Drag a line to change the order. What you hide keeps its key');pick('What is not ticked','rest');const order=el('div',null,into,'order');order.id='barticks';
  barPaints.push(orderList(order,'bar',{all:()=>{const can=new Set(barButtons().map(x=>x[0]));return bar_.tools.filter(k=>!BARTOOLS[k]||can.has(k))},name:k=>BARTOOLS[k]||['A line'],has:k=>!bar_.off.includes(k),set:showButton,move:(k,to)=>{const t=bar_.tools.filter(x=>x!==k),i=to?t.indexOf(to):-1;t.splice(i<0?t.length:i,0,k);setBar({tools:t})}}));
  group('Background and place');pick('Background','look');pick('Place in the window','place');pick('What does not fit','narrow')}

/* ---- right-click on it ---- each part has its own menu, and the way to the settings */
const barWay=()=>[null,{t:'Player bar…',i:'gear',f:()=>HD.settings('bar')}],barTicks=(all,k)=>all.map(([v,t])=>({t,on:bar_[k].includes(v),f:()=>setBar({[k]:bar_[k].includes(v)?bar_[k].filter(x=>x!==v):[...bar_[k],v]})})),barPicks=k=>BARCHOICES[k].map(([v,t])=>({t,on:bar_[k]===v,f:()=>setBar({[k]:v})}));
const songOnBar=(here,own)=>e=>{e.preventDefault();e.stopPropagation();const way=[own,...barWay().slice(1)];if(!cur?.al)return HD.menu(...where(e,here),way);
  songMenu(...where(e,here),[cur],null,()=>{A[live].currentTime=0;if(!sounding())HD.toggle()},[{t:'Show it in the list',i:'spot',key:keyName(HD.KEYS.spot),f:HD.spot},...way],'Start over')};
$('now').oncontextmenu=songOnBar($('now'),{t:'Names below the title',i:'edit',sub:()=>barTicks(BARLINES,'lines')});const onRating=songOnBar($('marks'),{t:'Stars and heart here',i:'heart',sub:()=>barPicks('marks')});
$('marks').oncontextmenu=e=>{if(!e.target.closest?.('.file'))return onRating(e);e.preventDefault();e.stopPropagation();HD.menu(...where(e,$('marks')),[{head:'Sound of the file'},...barTicks(BARFILE,'audio'),null,...barPicks('aud'),...barWay()])};
$('end').oncontextmenu=e=>{e.preventDefault();e.stopPropagation();HD.menu(...where(e,$('end')),[{head:'Buttons here'},...barButtons().map(([i,t])=>({t,on:!barOff().includes(i),f:()=>showButton(i,barOff().includes(i))})),...barWay()])};
/* what no part has answered */
$('bar').oncontextmenu=e=>{if(e.defaultPrevented)return;e.preventDefault();HD.menu(...where(e,$('bar')),[{head:'Style of the player bar'},...Object.entries(BARSTYLES).map(([k,[t]])=>({t,on:bar_.style===k,f:()=>HD.barStyle(k)})),...barWay()])};
