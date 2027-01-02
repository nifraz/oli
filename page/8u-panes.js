/* ---- choosing how the panels look ---- styles in Settings > Panels, and for one panel a small box beside it, from its "…" menu */
/* the choices as lines of a box. Each line gives a function to "paints", which shows what is chosen now */
const paneLines=(box,paints)=>{const line=(name,cls='')=>{const l=el('div',null,box,'ln '+cls);el('span',name,l);return l};
  return{line,pick(name,k,all=PANECHOICES[k]){const l=line(name),o=el('div',null,l,'ops');o.id='pane_'+k;options(o.id,all,()=>pane_[k],v=>setPanes({[k]:v}));paints.push(o.paint);return l},
    ticks(name,all){const l=line(name,'top'),o=el('div',null,l,'ticks_');for(const[k,t]of all){const a=el('label',null,o),i=el('input',null,a);i.type='checkbox';i.dataset.k=k;el('span',t,a);i.onchange=()=>setPanes({[k]:i.checked});paints.push(()=>i.checked=pane_[k])}return l},
    /* now() is what it stands at while nothing is chosen. The slider is never made anew, so that it can be held */
    slide(name,k,now=()=>0,{range:[lo,hi]=PANESIZES[k],get=()=>pane_[k]||now(),set=v=>setPanes({[k]:v})}={}){const l=line(name),r=el('input',null,l);r.type='range';r.id='pane_'+k;r.min=lo;r.max=hi;r.setAttribute('aria-label',name);r.oninput=()=>set(+r.value);paints.push(()=>{r.value=get();fill(r)});return l},
    order(k,more={}){const o=el('div',null,box,'order');o.id='pane_'+k;const off=PANEOFF[k];paints.push(orderList(o,k,{all:()=>pane_[k],name:x=>[PANEPARTS[k][x]],...more,has:x=>!pane_[off].includes(x),set:(x,yes)=>setPanes({[off]:yes?pane_[off].filter(y=>y!==x):[...pane_[off],x]}),move:(x,to)=>{const l=pane_[k].filter(y=>y!==x),i=to?l.indexOf(to):-1;l.splice(i<0?l.length:i,0,x);setPanes({[k]:l})}}))}}};

const SHEETS={
  songs(b,p){b.pick('Show','sview');el('p','“By album” counts while the songs are sorted by album. Any other order, or a search, shows the table.',b.box,'m s');const h=b.pick('Album heading','ahead');p.push(()=>{for(const x of h.lastChild.children)x.disabled=pane_.sview!=='album'});b.slide('Row height','srow',rowH);b.pick('Between rows','sline');b.ticks('In the rows',[['scov','Covers']]);b.ticks('Versions',[['sone','One line for all versions of a song']])},
  filter(b,p){b.ticks('Heading',[['merge','No heading of its own']]);b.pick('Lists','fput');b.slide('Row height','frow',rowH);b.ticks('In the rows',[['fbar','Bars'],['fnum','Numbers']])},
  albums(b){b.slide('Cover size','tile',undefined,{range:[80,260],get:()=>UI.tile,set:v=>{UI.tile=v;saveUI();HD.refresh('albums');paintPaneSet()}});b.pick('Name of the album','aword');b.ticks('Below it',[['ayear','Year'],['aby','Composer']]);b.ticks('Versions',[['aone','One cover for all versions of an album']]);b.pick('Space between','agap')},
  queue(b){b.pick('Rows','qform');b.ticks('Shown',[['qsing','Singers'],['qalbum','Album and year'],['qleft','Time left']])},
  details(b){b.pick('Cover','dcov');el('p','What it shows, in this order',b.box,'m s');b.order('dparts')},
  lyrics(b){b.slide('Text size','lsize',()=>Math.round(setting('fs',13)*1.2));b.slide('Line spacing','lspace');b.pick('Lines','lalign');b.pick('Lines not sung now','lrest');b.ticks('Behind them',[['llit','Light']])},
  home(b){el('p','What it shows, in this order',b.box,'m s');b.order('hrows',{all:()=>pane_.hrows.filter(rowHere),name:x=>[rowName(x)],drop:x=>PANEPARTS.hrows[x]?null:()=>unpinRow(x)});b.slide('Cover size','hsize')}};
/* which choices belong to a panel, for the way back */
const SHEETKEYS={songs:['sview','ahead','srow','sline','scov','sone'],filter:['merge','fput','frow','fbar','fnum'],albums:['aword','ayear','aby','aone','agap'],queue:['qform','qsing','qalbum','qleft'],details:['dcov','dparts','doff'],lyrics:['lsize','lspace','lalign','lrest','llit'],home:['hrows','hoff','hpins','hsize']};
let sheetPaints=[],sheetEnd=null;const paneSets=[];
function paintPaneSet(){for(const f of paneSets)f();for(const f of sheetPaints)f()}
function paneSheet(k){sheetEnd?.();need(k);if(!paneSheet.has(k)||!HD.ui.shown(k))return;const f=el('div',null,document.fullscreenElement||document.body,'pop'),root=P[k].root,back=document.activeElement,h=el('header',null,f),name=el('h2','Look of '+P[k].title,h),box=el('div',null,f,'pg');f.id='plook';f.dataset.k=k;f.setAttribute('role','dialog');name.id='plookt';f.setAttribute('aria-labelledby',name.id);
  put(el('button',null,h,'ic shut'),'x','Close (Esc)').onclick=()=>sheetEnd();sheetPaints=[];SHEETS[k]({...paneLines(box,sheetPaints),box},sheetPaints);
  /* back to how the panel is at first */
  const first=()=>paneFirst(pane_.style),all=SHEETKEYS[k],same=el('button','Back to how it was at first',box,'btn');same.onclick=()=>{const had=Object.fromEntries(all.map(x=>[x,pane_[x]])),f=first();setPanes(Object.fromEntries(all.map(x=>[x,f[x]])));HD.say(P[k].title+' looks as at first.',()=>setPanes(had))};sheetPaints.push(()=>{const f=first();same.hidden=all.every(x=>JSON.stringify(f[x])===JSON.stringify(pane_[x]))});for(const p of sheetPaints)p();
  /* beside the panel, so that it stays in sight */
  const r=root.getBoundingClientRect(),W=f.offsetWidth,H=f.offsetHeight,x=r.right+6+W<=innerWidth-4?r.right+6:r.left-6-W>=4?r.left-6-W:Math.max(4,Math.min(r.right-W-8,innerWidth-W-4));f.style.left=x+'px';f.style.top=Math.max(4,Math.min(r.top,innerHeight-H-44))+'px';f.style.maxHeight=innerHeight-f.offsetTop-4+'px';
  const shut=e=>{if(e.type==='pointerdown'?!e.target.closest?.('#plook,#msg,#menu,#submenu'):e.key==='Escape'&&!$('menu')){if(e.type==='keydown'){e.preventDefault();e.stopPropagation()}sheetEnd()}};
  sheetEnd=()=>{for(const t of['pointerdown','keydown'])removeEventListener(t,shut,true);f.remove();sheetPaints=[];sheetEnd=null;if(back?.isConnected)back.focus({preventScroll:true})};for(const t of['pointerdown','keydown'])addEventListener(t,shut,true);f.querySelector('.pg button:not(:disabled),.pg input')?.focus({preventScroll:true})}
paneSheet.has=k=>Object.hasOwn(SHEETS,k)&&!!P[k];
HD.on('layout',()=>{if(sheetEnd&&!HD.ui.shown($('plook').dataset.k))sheetEnd()});

/* ---- Settings > Panels ---- */
{const box=$('set').querySelector('[data-s=panels]'),b=paneLines(box,paneSets),cards=el('div',null,box,'styles');cards.id='panestyles';cards.setAttribute('role','group');cards.setAttribute('aria-label','Style');
  for(const k in PANESTYLES){const[name,said,o]=PANESTYLES[k],c=el('button',null,cards),p=el('span',null,c,'pic panes_ p-'+o.skin+' q-'+o.head);c.dataset.k=k;p.style.setProperty('--g',Math.min(8,o.gap)+'px');for(let i=0;i<3;i++)el('i',null,p);el('b',name,c);el('span',said,c,'m s');c.onclick=()=>HD.paneStyle(k)}
  paneSets.push(()=>{for(const c of cards.children)c.setAttribute('aria-pressed',c.dataset.k===pane_.style)});
  const keys=['gap','skin','head','btns'],like=()=>{const f=paneFirst(pane_.style);return Object.fromEntries(keys.map(k=>[k,f[k]]))},same=el('button','Back to this style',box,'btn');same.id='panesame';same.onclick=()=>{const had=Object.fromEntries(keys.map(k=>[k,pane_[k]]));setPanes(like());HD.say('The panels are as the style has them.',()=>setPanes(had))};paneSets.push(()=>same.hidden=Object.entries(like()).every(([k,v])=>pane_[k]===v));
  const own=el('p','The skin draws the panels itself. Of the backgrounds only “Lines” counts here, and the filter keeps its heading.',box,'m s');paneSets.push(()=>own.hidden=!skinned());b.pick('Background','skin');b.slide('Space between','gap');b.pick('Headings','head');b.pick('Buttons in them','btns');
  const side=b.line('Panels at a side'),ops=el('div',null,side,'ops');ops.id='pane_sides';options(ops.id,[[false,'Under each other'],[true,'Tabs in one place']],()=>{const all=sideCols().filter(c=>c.p.length>1),n=all.filter(c=>c.t).length;return all.length&&n===all.length?true:n?null:false},v=>HD.ui.sides(v));HD.on('layout',ops.paint);
  b.ticks('Safe from accidents',[['lock','Lock the panels']]);el('p','A double-click on a heading folds the panel. Its “…” menu can enlarge it for a while.',box,'m s');
  el('h3','One panel',box);const l=b.line('Look of','top'),row=el('div',null,l,'ops');for(const k in SHEETS)if(P[k])el('button',P[k].title,row).onclick=()=>{$('set').hidden=true;paneSheet(k)}}
dressPanes();paintPaneSet();
