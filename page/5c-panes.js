/* ---- how the panels look ---- one setting, "panels", holds the style and only what differs from it. It counts in every tab.
   What is folded, and which panels are tabs in one place, belongs to a layout and is kept there */
const PANESTYLES={snug:['Close','Low headings, thin gaps',{gap:3,head:'low',skin:'card'}],cards:['Cards','Boxes with room between them',{gap:6,head:'full',skin:'card'}],flat:['Lines','One surface, only lines between',{gap:1,head:'low',skin:'flat'}],
  glass:['Glass','A light of the accent colour shines through',{gap:6,head:'full',skin:'glass'}],outline:['Outline','Only a frame around each',{gap:6,head:'full',skin:'outline'}],calm:['Calm','No boxes. Headings come when you point at the top',{gap:16,head:'hover',skin:'bare'}]};
/* the lists of choices, the first of each as it is at first */
const PANECHOICES={skin:[['card','Cards'],['flat','Lines'],['glass','Glass'],['outline','Outline'],['bare','None']],head:[['low','Low'],['full','Normal'],['hover','When needed']],btns:[['always','Always'],['point','When pointing']],
  sview:[['album','By album'],['table','Table'],['two','Two lines']],ahead:[['low','One row'],['high','Two rows']],sline:[['stripes','Stripes'],['lines','Lines'],['none','Nothing']],fput:[['under','Under'],['beside','Beside'],['tabs','Tabs']],
  aword:[['under','Under it'],['over','On it'],['none','None'],['spine','On a spine']],agap:[[12,'Normal'],[4,'Close']],qform:[['two','Two lines'],['one','One line'],['big','Large']],dcov:[['beside','Beside'],['top','Above'],['behind','Behind'],['none','None']],lalign:[['left','Left'],['centre','Centred']],lrest:[['dim','Dimmed'],['faint','Faint'],['same','As bright']]};
const PANETICKS={lock:false,merge:true,scov:true,sone:false,fbar:true,fnum:true,ayear:true,aby:true,aone:true,qsing:true,qalbum:false,qleft:true,llit:false};
/* [least, most, at first]. 0 is "as in Settings > Look", or as the panel had it before */
const PANESIZES={gap:[1,20,3],srow:[22,46,0],frow:[22,46,0],lsize:[12,36,0],lspace:[130,240,175],hsize:[90,240,136]};
/* what these panels show, in the order they have at first */
const PANEPARTS={dparts:{names:'Singers, music, lyrics',film:'Film, director, cast',sound:'Sound and volume',played:'Played and added',file:'File and folder',versions:'Versions of this song',songs:'Songs of this album, always at the bottom',more:'More by the composer'},
  hrows:{start:'Start something',mix:'Your mix for today',day:'On this day',week:'Your week',added:'New',old:'Not played for a long time',new:'Never played',year:'Your year'}},PANEOFF={dparts:'doff',hrows:'hoff'};
/* what somebody pinned to Home (8ac-pins.js): "list:name", "rule:name", "smart:name", "search:name", "al:folder" or "who:name". Each has a row of its own among the others, "pin:" and the same, and the albums share one, "pinned". New rows come after the first one */
const PINNED=/^(list|rule|smart|search|al|who):./s,PINSKEPT=60,pinRows=pins=>[...new Set(pins.map(p=>p.startsWith('al:')?'pinned':'pin:'+p))],partKeys=(k,pins)=>[...Object.keys(PANEPARTS[k]),...k==='hrows'?pinRows(pins):[]];
const withPins=(rows,pins)=>{const all=pinRows(pins),l=rows.filter(x=>PANEPARTS.hrows[x]||all.includes(x)),fresh=all.filter(x=>!l.includes(x));l.splice(l.indexOf('start')+1,0,...fresh);return l};
const paneFirst=style=>({style,...Object.fromEntries([...Object.entries(PANECHOICES).map(([k,l])=>[k,l[0][0]]),...Object.entries(PANESIZES).map(([k,x])=>[k,x[2]]),...Object.keys(PANEPARTS).flatMap(k=>[[k,Object.keys(PANEPARTS[k])],[PANEOFF[k],[]]])]),hpins:[],...PANETICKS,...PANESTYLES[style][2]});
/* only what is right is taken, one by one */
const paneRead=()=>{const had=setting('panels'),o=had&&typeof had==='object'?had:{},p=paneFirst(Object.hasOwn(PANESTYLES,o.style)?o.style:'snug');
  for(const k in PANECHOICES)if(PANECHOICES[k].some(c=>c[0]===o[k]))p[k]=o[k];for(const k in PANETICKS)if(typeof o[k]==='boolean')p[k]=o[k];for(const k in PANESIZES){const[lo,hi]=PANESIZES[k];if(o[k]>=lo&&o[k]<=hi)p[k]=Math.round(o[k])}
  if(Array.isArray(o.hpins))p.hpins=[...new Set(o.hpins)].filter(x=>typeof x==='string'&&PINNED.test(x)).slice(0,PINSKEPT);
  for(const k in PANEPARTS){const all=Object.keys(PANEPARTS[k]),off=PANEOFF[k];if(Array.isArray(o[k])){const l=[...new Set(o[k])].filter(x=>all.includes(x));p[k]=[...l,...all.filter(x=>!l.includes(x))]}if(Array.isArray(o[off]))p[off]=partKeys(k,p.hpins).filter(x=>o[off].includes(x))}
  if(p.hpins.length){const all=partKeys('hrows',p.hpins),had=Array.isArray(o.hrows)?[...new Set(o.hrows)].filter(x=>all.includes(x)):[];p.hrows=withPins([...had,...Object.keys(PANEPARTS.hrows).filter(x=>!had.includes(x))],p.hpins)}return p};
let pane_=paneRead();
/* these change only the style sheet, so nothing has to be drawn again */
const PANELIGHT=['style','gap','skin','btns'];
const paneKept=()=>{const first=paneFirst(pane_.style),kept={};for(const k in pane_)if(k==='style'||JSON.stringify(pane_[k])!==JSON.stringify(first[k]))kept[k]=pane_[k];return Object.keys(kept).length>1||kept.style!=='snug'?kept:undefined};
const setPanes=o=>{const was=pane_;pane_={...pane_,...o};HD.store.change('settings',s=>({...s,panels:paneKept()}),{});dressPanes();const moved=Object.keys(o).filter(k=>JSON.stringify(was[k])!==JSON.stringify(o[k]));
  if(moved.some(k=>k==='head'||k==='merge'||k==='lock'))layout(false);else if(moved.some(k=>!PANELIGHT.includes(k)))HD.refresh();paintPaneSet()};
/* a style brings its gap, headings and background. What was chosen for each panel stays */
HD.paneStyle=k=>setPanes({...PANESTYLES[k][2],style:k});
/* with a finger there is nothing to point with, so what comes when pointing is always there */
const points=!matchMedia('(hover:none)').matches,paneHead=()=>pane_.head==='hover'&&(!points||narrow.matches)?'low':pane_.head;
/* a skin draws the panels and their headings itself, and has other colours for text on the page behind them. So a panel keeps its ground there, and the filter its heading */
const skinned=()=>!(document.documentElement.dataset.shape in{oli:1,undefined:1}),merges=()=>pane_.merge&&paneHead()!=='hover'&&!skinned();let dressed='';
function dressPanes(){const b=document.body,o=pane_,had=setting('panels'),want=['k-'+(skinned()&&o.skin!=='flat'?'card':o.skin),'h-'+paneHead(),...o.btns==='point'&&points?['b-point']:[],...o.lock?['lock']:[]],is=[...b.classList].filter(c=>/^[khb]-|^lock$/.test(c));
  /* only when something differs: this runs with every song, and a new class on the page means working out the whole page again */
  if(is.join()!==want.join()){b.classList.remove(...is);b.classList.add(...want)}
  /* a skin may have a gap of its own, which counts until one is chosen here */
  const gap=!skinned()||had?.gap||had?.style?o.gap+'px':'';if(b.style.getPropertyValue('--pgap')!==gap)b.style.setProperty('--pgap',gap);
  const now=[skinned(),merges()].join();if(now!==dressed){const first=!dressed;dressed=now;paintPaneSet();if(!first&&drawn.size)layout(false)}}
const songH=()=>pane_.srow||rowH(),nameH=()=>Math.max(pane_.frow||rowH(),finger.matches?44:0);
/* parts of a panel in their order, without those that are hidden */
const paneParts=k=>pane_[k].filter(x=>!pane_[PANEOFF[k]].includes(x));

/* ---- arrangements that are there already ---- behind the + beside the tabs */
const READY=()=>[['Browse',[col(17,['filter',1]),col(55,['songs',1]),col(28,['queue',50],['details',50])]],['Covers',[col(70,['albums',1]),col(30,['songs',55],['queue',45])]],['Listen',[col(44,['details',1]),col(56,['queue',1])]],
  ['Read along',[col(66,['lyrics',1]),col(34,['queue',50],['details',50])]],['Only songs',[col(100,['songs',1])]]];
/* a small picture of an arrangement */
const paneMap=cols=>{const m=el('span',null,null,'pmap');m.setAttribute('aria-hidden',true);for(const c of cols){const d=el('span',null,m);d.style.flexGrow=c.w;for(const p of c.p.filter(p=>P[p.k]))el('i',null,d,'songs albums home lyrics'.includes(p.k)?'main_':'').style.flexGrow=p.h*100}return m};
const newItems=()=>[{t:'This arrangement, as a new tab…',pic:()=>paneMap(lay().cols),f:newLayout},null,{head:'Ready-made'},...READY().map(([name,cols])=>({t:name,pic:()=>paneMap(cols),f:()=>HD.ui.ready(name)}))];
