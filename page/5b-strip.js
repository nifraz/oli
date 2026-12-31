/* ---- a strip of letters beside a long list, to go to a place in it ----
   A mark is a letter, a decade or another step: {k: what the strip shows, i: where it begins, n: how many, say: in words, sub: its parts, at: name of the i-th} */
const AZ=[...'#ABCDEFGHIJKLMNOPQRSTUVWXYZ'],bare_=t=>t.replace(/\p{Cf}/gu,'').normalize('NFD').replace(/\p{M}/gu,''),isLetter=c=>/^[a-z]$/i.test(c||'');
/* "#" is for numbers and signs, "அ" for Tamil and other scripts. A Latin letter outside A to Z, such as Ø, counts to the one it is sorted after */
const letterOf=t=>{const c=[...bare_(t)][0]||'';return isLetter(c)?c.toUpperCase():/\p{Script=Latin}/u.test(c)?AZ.findLast(l=>l==='#'||compare(l,c)<=0):/\p{L}/u.test(c)?'அ':'#'};
/* names that begin alike, up to so many letters. The biggest group is split again while it holds a fifth of the letter, up to 17 parts */
const alikeRuns=(names,from,to,len)=>{const out=[];for(let i=from;i<to;i++){const t=bare_(names[i]);let k='';for(let j=0;j<len;j++){const c=t[j];if(!isLetter(c)){if(j)k+='.';break}k+=j?c.toLowerCase():c.toUpperCase()}const p=out.at(-1);p?.k===k?p.n++:out.push({k,i,n:1,len})}return out};
const partsOf=(names,m)=>{if(!isLetter(m.k)||m.n<60)return[];const out=alikeRuns(names,m.i,m.i+m.n,2),few=l=>l.reduce((o,x)=>{const p=o.at(-1);if(p&&x.n<m.n/40)p.n+=x.n;else o.push(x);return o},[]);
  for(let n=0;n<4;n++){const big=out.reduce((p,q)=>q.n>p.n?q:p);if(big.n<m.n/5||big.len>3||big.k.endsWith('.'))break;const more=few(alikeRuns(names,big.i,big.i+big.n,big.len+1));if(more.length<2||out.length+more.length>18)break;out.splice(out.indexOf(big),1,...more)}return out.length>1?out:[]};
/* names must be sorted by "compare". Those that are empty come last */
HD.letterMarks=(names,back)=>{const at=new Map(),known=new Map();names.forEach((t,i)=>{let k='…';if(t){k=known.get(t);if(!k)known.set(t,k=letterOf(t))}const m=at.get(k);m?m.n++:at.set(k,{k,i,n:1})});
  const ks=[...AZ];if(at.has('அ'))ks.push('அ');if(back)ks.reverse();if(at.has('…'))ks.push('…');const words={'#':'Numbers and signs','அ':'Tamil and other letters','…':'Nothing written'};
  return ks.map(k=>{const m=at.get(k)||{k,i:-1,n:0};let sub;return Object.defineProperty(Object.assign(m,{say:words[k]||k,at:i=>names[i]}),'sub',{get:()=>sub??=partsOf(names,m)})})};
/* of(value) gives [what the strip shows, in words, its part] */
const stepMarks=(values,of)=>{const out=[];values.forEach((x,i)=>{const[k,say,part]=x?of(x):['…','Nothing written'];let m=out.at(-1);if(m?.say===say)m.n++;else out.push(m={k,say,i,n:1,sub:[]});if(part!=null){const p=m.sub.at(-1);p?.k===part?p.n++:m.sub.push({k:part,i,n:1})}});for(const m of out)if(m.sub.length<2)m.sub=[];return out};
const decade=y=>[String(y)[2]+'0s',String(y).slice(0,3)+'0s',String(y).slice(0,4)];
/* by year, or by month when it is all within two years. The names of the months are here because the browser takes seconds to write 14,000 dates */
const MONTHS=['January','February','March','April','May','June','July','August','September','October','November','December'];
const dateMarks=v=>{const days=v.map(t=>t?new Date(t*1000):0),far=new Set(days.filter(Boolean).map(d=>d.getFullYear())).size>2;return stepMarks(days,d=>{const y=d.getFullYear(),m=MONTHS[d.getMonth()],short=m.slice(0,3);return far?['’'+pad(y%100),String(y),short]:[short,m+' '+y,d.getDate()+' '+short]})};
const OFTEN=[100,50,20,10,5,2,1],STEPS={q:()=>[],y:v=>stepMarks(v,decade),r:v=>stepMarks(v,x=>[x+'★',many(x,'star')]),last:dateMarks,ad:dateMarks,
  d:v=>stepMarks(v,x=>{const m=Math.floor(x/60);return m>=10?['10+','10 minutes and more',m+' min']:[String(m),m?many(m,'minute'):'Under a minute',fmt(Math.floor(x/15)*15)]}),
  pl:v=>stepMarks(v,x=>{const b=OFTEN.find(b=>x>=b);return b===1?['1','Played once']:[b+'+','Played '+b+' times or more',b<10?x+' times':null]})};
/* the marks for a sorted column of the song table, or none where they would be of no use */
const columnMarks=(k,dir,values)=>STEPS[k]?STEPS[k](values):COLUMNS[k].by?[]:HD.letterMarks(values,dir<0);

/* one small window for all strips: the parts of a letter, or the letter itself, big, while the list moves */
let fly=null,flySoon,flyOf=null,flyAt=null;const shutFly=()=>{clearTimeout(flySoon);fly?.remove();fly=null;flyOf?.();flyOf=null};
const flyOut=(id,strip,cell,fill)=>{shutFly();fly=el('div',null,document.body,'pop');fly.id=id;flyAt=strip;fill(fly);const s=strip.getBoundingClientRect(),c=cell.getBoundingClientRect(),right=s.right+4;fly.style.left=(right+fly.offsetWidth<innerWidth?right:Math.max(4,s.left-fly.offsetWidth-4))+'px';fly.style.top=Math.max(4,Math.min(innerHeight-fly.offsetHeight-4,c.top+c.height/2-fly.offsetHeight/2))+'px'};
HD.on('layout',shutFly);addEventListener('keydown',e=>{if(e.key==='Escape'&&fly){shutFly();e.stopPropagation()}},true);addEventListener('pointerdown',e=>{if(fly&&!e.target.closest?.('#parts,.abc'))shutFly()},true);
/* the strip that was used last gets the keys */
let stripNow=null;
/* L is the list from HD.rows. "word" names what it holds, first() is the first one that counts on screen and row(i) the row of the i-th. changed() hears when the strip comes or goes, land(i) after a key */
HD.strip=(L,{word,first=()=>L.top(),row=i=>i,changed,land})=>{const s=el('div',null,null,'abc'),sc=L.sc;s.hidden=true;s.setAttribute('aria-hidden',true);sc.before(s);let M=[],cells=[],on=-1,held=false,last=-1,size=0,aim=null;
  /* at the end of a list, or in a row that begins with another letter, the one that was asked for stays marked */
  const top=()=>aim&&Math.abs(sc.scrollTop-aim[1])<1?aim[0]:first();
  const label=()=>{const step=Math.max(1,Math.ceil(12/((s.clientHeight-8)/M.length)));cells.forEach((e,i)=>e.textContent=i===on||i%step===0?M[i].k:'·')};
  const here=()=>{if(s.hidden)return;const t=top(),now=M.findLastIndex(m=>m.n&&m.i<=t),at=now<0?M.reduce((a,m,i)=>m.n&&(a<0||m.i<M[a].i)?i:a,-1):now;if(at!==on){cells[on]?.classList.remove('on');on=at;cells[on]?.classList.add('on');label()}if(flyOf===let_)for(const b of fly.querySelectorAll('button'))b.classList.toggle('on',b.from<=t&&t<b.to)};
  const go=i=>{L.go(row(i));aim=[i,sc.scrollTop];here()};
  /* not for a list that is short, or fits on the screen, or is so low that only every third letter could be read */
  const fit=()=>{const yes=setting('letterStrip',true)&&size>50&&M.filter(m=>m.n).length>2&&sc.scrollHeight>sc.clientHeight+1&&sc.clientHeight/M.length>6.5;if(yes===s.hidden){s.hidden=!yes;if(!yes&&flyOf===let_)shutFly();changed?.(yes?s.offsetWidth:0)}if(yes)label();here()};
  const let_=()=>{for(const e of cells)e.classList.remove('at')};
  const parts=i=>{const m=M[i];if(!m.n)return shutFly();flyOut('parts',s,cells[i],box=>{el('div',m.say+' · '+many(m.n,word),box,'m');for(const x of m.sub){const b=el('button',null,box);b.tabIndex=-1;el('b',x.k.endsWith('.')?x.k.slice(0,-1)+' …':x.k,b);el('span',m.at?.(x.i)||'',b,'cut m');el('span',count(x.n),b,'m num');b.from=x.i;b.to=x.i+x.n;b.onclick=()=>go(x.i)}
      box.onpointerenter=()=>clearTimeout(flySoon);box.onpointerleave=()=>flySoon=setTimeout(shutFly,250)});flyOf=let_;cells[i].classList.add('at');here()};
  const big=(i,k,x)=>{flyOut('letter',s,cells[i],box=>{el('b',k===M[i].k&&!M[i].at?M[i].say:k.endsWith('.')?k.slice(0,-1)+' …':k,box);const d=el('div',null,box);if(M[i].at)el('div',M[i].at(x.i)||'',d,'cut');el('div',many(x.n,word),d,'m')});if(!held)flySoon=setTimeout(shutFly,900)};
  const under=e=>{const i=cells.findIndex(c=>e.clientY<c.getBoundingClientRect().bottom);return i<0?cells.length-1:i};
  /* a letter without songs leads to the nearest that has some */
  const near=i=>{for(let d=0;d<M.length;d++)for(const j of[i+d,i-d])if(M[j]?.n)return j};
  /* the letter, and once more its next part */
  const further=i=>{const m=M[i],t=top(),x=i===on&&m.sub.find(x=>x.i>t);go(x?x.i:m.i);big(i,x?x.k:m.k,x||m);return x?x.i:m.i};
  s.onpointerdown=e=>{if(e.button)return;e.preventDefault();stripNow=self;s.setPointerCapture(e.pointerId);last=near(under(e));if(e.pointerType!=='mouse'&&last===on)return void further(last);held=true;shutFly();go(M[last].i)};
  s.onpointermove=e=>{const i=under(e);if(held){const j=near(i);if(j!==last){last=j;go(M[j].i);big(j,M[j].k,M[j])}return}if(e.buttons||e.pointerType!=='mouse')return;clearTimeout(flySoon);if(!cells[i].classList.contains('at'))flySoon=setTimeout(parts,flyOf?110:280,i)};
  s.onpointerup=s.onpointercancel=()=>{if(held&&fly)shutFly();held=false};s.onpointerleave=()=>{if(held)return;clearTimeout(flySoon);if(flyOf)flySoon=setTimeout(shutFly,250)};
  s.onwheel=e=>{if(!e.ctrlKey)sc.scrollTop+=e.deltaY*(e.deltaMode?33:1)};
  sc.addEventListener('scroll',here);for(const t of['pointerdown','focusin'])sc.addEventListener(t,()=>stripNow=self);let tall=0;new ResizeObserver(()=>{if(tall!==sc.clientHeight){tall=sc.clientHeight;fit()}}).observe(sc);
  const self={fit,shown:()=>s.isConnected&&!s.hidden,
    /* n things in the list, and their marks, which are only worked out for a list that is long enough */
    set(n,marks){if(fly&&flyAt===s)shutFly();size=n;M=n>50&&setting('letterStrip',true)?marks():[];on=-1;aim=null;s.replaceChildren();s.classList.toggle('wide',M.some(m=>m.k.length>2));cells=M.map(m=>el('span','',s,m.n?'':'no'));if(!s.hidden)changed?.(s.offsetWidth);fit()},
    key(c){const i=M.findIndex(m=>m.k===c);if(i<0||!M[i].n)return;const to=further(i);if(sc.contains(document.activeElement))land?.(to)}};return self};
/* Shift and a letter. Without a strip they are what the letter is alone, as they are with caps lock */
function stripKey(e){if(!e.shiftKey||!isLetter(e.key)||e.ctrlKey||e.metaKey||e.altKey||e.defaultPrevented||document.querySelector('dialog[open]')||$('menu')||/^(SELECT|TEXTAREA|INPUT)$/.test(e.target.tagName))return false;
  const s=[stripNow,songList?.letters,albumLetters].find(s=>s?.shown());if(!s)return false;e.preventDefault();s.key(e.key.toUpperCase());return true}
