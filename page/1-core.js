const HD=window.HD={};
/* what page.html put on for the start is only for the copy that lies over the page. The page itself begins with nothing on */
for(const e of[document.documentElement,document.body]){e.className=e===document.body?'':'boot';e.style.cssText='';for(const k of['theme','shape','prog'])delete e.dataset[k]}
/* ---- small helpers ---- */
const $=i=>document.getElementById(i),el=(t,x,p,c)=>{const e=document.createElement(t);if(x!=null)e.textContent=x;if(c)e.className=c;if(p)p.append(e);return e};
/* something new comes in softly. It never changes its place, and nothing waits for it. Not while Oli starts, and not when the computer asks for less motion */
const lessMotion=matchMedia('(prefers-reduced-motion:reduce)'),fadeIn=(e,ms=160)=>{if(e?.isConnected&&!lessMotion.matches&&!document.documentElement.classList.contains('boot'))e.animate([{opacity:0,offset:0}],{duration:ms,easing:'ease-out'})};
/* a small jump for what was just switched on */
const pop=(e,delay=0)=>{if(e&&!lessMotion.matches)e.animate([{transform:'scale(1)'},{transform:'scale(1.4)',offset:.4},{transform:'scale(1)'}],{duration:280,delay,easing:'ease-out'})};
/* grey lines where a text is going to be. They come after a moment (style.css), so that a short wait shows nothing */
const linesSoon=(par,say)=>{const e=el('div',null,par,'soon');e.setAttribute('role','status');el('span',say,e,'say_');for(const w of[62,48,70,55,0,66,40,58])el('i',null,e).style.width=w+'%';return e};
/* one set of icons on a 24 x 24 grid: 'lines|always solid|solid when the button is on' */
const ICONS={mute:'M5 9.5v5h3l4 3.5V6L8 9.5zM15.5 9.5l5 5M20.5 9.5l-5 5',quiet:'M4 12c2-3.6 4.7-5.4 8-5.4s6 1.8 8 5.4c-2 3.6-4.7 5.4-8 5.4S6 15.6 4 12zM12 9.7a2.3 2.3 0 1 0 0 4.6 2.3 2.3 0 0 0 0-4.6zM5 19 19 5',both:'M9 6.5a5.5 5.5 0 1 0 0 11 5.5 5.5 0 0 0 0-11zM15 6.5a5.5 5.5 0 1 0 0 11 5.5 5.5 0 0 0 0-11z',repeatpart:'M4 7v10M20 7v10M8 12h8M8 12l2.5-2.5M8 12l2.5 2.5M16 12l-2.5-2.5M16 12l-2.5 2.5',filter:'M4 6.5h16M7 12h10M10 17.5h4',grow:'M13.5 4.5h6v6M19.5 4.5 13 11M10.5 19.5h-6v-6M4.5 19.5 11 13',shrink:'M19 11h-6V5M13 11l6.5-6.5M5 13h6v6M11 13l-6.5 6.5',sides:'M9.5 4.5h5A1.5 1.5 0 0 1 16 6v12a1.5 1.5 0 0 1-1.5 1.5h-5A1.5 1.5 0 0 1 8 18V6a1.5 1.5 0 0 1 1.5-1.5zM4.5 7v10M19.5 7v10',after:'M4 4.5V9a3 3 0 0 0 3 3h6.5M10.5 9l3 3-3 3M17 12h3.5M9 5.5h11.5M4 18.5h16.5',tolist:'M4 6h16M4 11h11M4 16h7M18 13v6M15 16h6',folder:'M4 7.5a2 2 0 0 1 2-2h3.6l2 2.4H18a2 2 0 0 1 2 2V17a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2z',goto:'M5 12h13M12.5 6.5 18 12l-5.5 5.5',spot:'M12 3.5v3M12 17.5v3M3.5 12h3M17.5 12h3M12 7.5a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9z||M12 10.5a1.5 1.5 0 1 0 0 3 1.5 1.5 0 0 0 0-3z',only:'M4.5 6h15L14 13v5.5l-4-2V13z',out:'M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16zM6.5 6.5l11 11',copy:'M9 8.5h9a1.5 1.5 0 0 1 1.5 1.5v9A1.5 1.5 0 0 1 18 20.5H9A1.5 1.5 0 0 1 7.5 19v-9A1.5 1.5 0 0 1 9 8.5zM16.5 5.5V5A1.5 1.5 0 0 0 15 3.5H6A1.5 1.5 0 0 0 4.5 5v9A1.5 1.5 0 0 0 6 15.5',lock:'M6.5 11h11v8.5h-11zM8.5 11V8a3.5 3.5 0 0 1 7 0v3',person:'M12 4.5a3.7 3.7 0 1 0 0 7.4 3.7 3.7 0 0 0 0-7.4zM4.8 19.5c.7-3.2 3.6-5 7.2-5s6.5 1.8 7.2 5',queues:'M8.5 4.8H18a2 2 0 0 1 2 2V14M6 8.5h8.5a2 2 0 0 1 2 2V18a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-7.5a2 2 0 0 1 2-2zM7.5 12.5h5.5M7.5 16h3.5',edit:'M4.5 19.5l.9-4L16 4.9a1.7 1.7 0 0 1 2.4 0l.7.7a1.7 1.7 0 0 1 0 2.4L8.5 18.6zM14.3 6.6l3.1 3.1',pin:'M12 15v6M8 4h8M9 4v5.5L6.5 13v2h11v-2L15 9.5V4',mark:'||M7.5 4.5h9a1 1 0 0 1 1 1v14l-5.5-4-5.5 4v-14a1 1 0 0 1 1-1z',back:'M5.2 9.2A7.8 7.8 0 1 1 4.2 13M4.8 4.8v4.6h4.6',ahead:'M18.8 9.2A7.8 7.8 0 1 0 19.8 13M19.2 4.8v4.6h-4.6',clock:'M12 3.8a8.2 8.2 0 1 0 0 16.4 8.2 8.2 0 0 0 0-16.4zM12 7.5V12l3 2',heart:'||M12 20C9 17.8 4 14.2 4 9.8A4.3 4.3 0 0 1 12 7.5a4.3 4.3 0 0 1 8 2.3C20 14.2 15 17.8 12 20z',right:'M9.5 6.5 15 12l-5.5 5.5',left:'M14.5 6.5 9 12l5.5 5.5',up:'M6.5 14.5 12 9l5.5 5.5',down:'M6.5 9.5 12 15l5.5-5.5',play:'|M8 5.8v12.4a.8.8 0 0 0 1.2.7l10-6.2a.8.8 0 0 0 0-1.4l-10-6.2a.8.8 0 0 0-1.2.7z',pause:'|M8 5h1.5a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1H8a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1zM14.5 5H16a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1h-1.5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1z',next:'M6 6v12l9-6zM18.5 6v12',prev:'M18 6v12l-9-6zM5.5 6v12',shuf:'M3 7h2.5c5.5 0 6.5 10 12 10H21M3 17h2.5c1.8 0 3.1-1.1 4.2-2.5M13.8 9.5C14.8 8.1 16 7 17.5 7H21M18 4l3 3-3 3M18 14l3 3-3 3',rep:'M4 11.5V10a3 3 0 0 1 3-3h13M17 4l3 3-3 3M20 12.5V14a3 3 0 0 1-3 3H4M7 20l-3-3 3-3',vol:'M4 9.5v5h3.5L12 18.5v-13L7.5 9.5zM15.5 9.2a4 4 0 0 1 0 5.6M18.2 6.8a7.4 7.4 0 0 1 0 10.4',mute:'M4 9.5v5h3.5L12 18.5v-13L7.5 9.5zM16 9.7l4.6 4.6M20.6 9.7 16 14.3',x:'M7 7l10 10M17 7 7 17',plus:'M12 5.5v13M5.5 12h13',dots:'|M5.5 10.5a1.5 1.5 0 1 0 0 3 1.5 1.5 0 0 0 0-3zM12 10.5a1.5 1.5 0 1 0 0 3 1.5 1.5 0 0 0 0-3zM18.5 10.5a1.5 1.5 0 1 0 0 3 1.5 1.5 0 0 0 0-3z',moon:'||M19.8 14.2A8.2 8.2 0 1 1 9.8 4.2a6.6 6.6 0 0 0 10 10z',mini:'M5.5 5h13A2.5 2.5 0 0 1 21 7.5v9a2.5 2.5 0 0 1-2.5 2.5h-13A2.5 2.5 0 0 1 3 16.5v-9A2.5 2.5 0 0 1 5.5 5z||M12.5 12h5v3.5h-5z',full:'M4 9V6a2 2 0 0 1 2-2h3M15 4h3a2 2 0 0 1 2 2v3M20 15v3a2 2 0 0 1-2 2h-3M9 20H6a2 2 0 0 1-2-2v-3',gear:'M4 7.5h9M18 7.5h2M4 16.5h2M11 16.5h9M18 7.5a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0zM11 16.5a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0z',size:'M13.5 4.5h6v6M10.5 19.5h-6v-6M19 5l-5.5 5.5M5 19l5.5-5.5',undo:'M5 9h9.5a5 5 0 0 1 0 10H10M8.5 5.5 5 9l3.5 3.5',cols:'M5.5 5h13A1.5 1.5 0 0 1 20 6.5v11a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 17.5v-11A1.5 1.5 0 0 1 5.5 5zM9.3 5v14M14.7 5v14',panels:'M5.5 5h13A1.5 1.5 0 0 1 20 6.5v11a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 17.5v-11A1.5 1.5 0 0 1 5.5 5zM10 5v14M10 12h10',endless:'M12 12c-1.9-2.6-3.3-3.8-5.2-3.8a3.8 3.8 0 0 0 0 7.6c1.9 0 3.3-1.2 5.2-3.8s3.3-3.8 5.2-3.8a3.8 3.8 0 0 1 0 7.6c-1.9 0-3.3-1.2-5.2-3.8z',bin:'M4.5 7h15M9.5 7V5a1 1 0 0 1 1-1h3a1 1 0 0 1 1 1v2M6.5 7l.7 11.6A1.5 1.5 0 0 0 8.7 20h6.6a1.5 1.5 0 0 0 1.5-1.4L17.5 7M10.3 11v5M13.7 11v5',mic:'M6 11.5a6 6 0 0 0 12 0M12 17.5V21||M12 3.5a3 3 0 0 1 3 3v5a3 3 0 0 1-6 0v-5a3 3 0 0 1 3-3z',grip:'M5 9.5h14M5 14.5h14',queue:'M4 6.5h16M4 12h9M4 17.5h7||M15.5 12.7v6.6l5-3.3z',rules:'M9.5 5l1.5 4 4 1.5-4 1.5-1.5 4L8 12l-4-1.5L8 9zM17.5 13.5v6M14.5 16.5h6',help:'M12 3.5a8.5 8.5 0 1 0 0 17 8.5 8.5 0 0 0 0-17zM9.7 9.7a2.4 2.4 0 1 1 3.7 2c-.9.6-1.4 1-1.4 1.9M12 16.6v.01',hold:'M4 19.5h16M4 15c2.5 0 2.5-8 5.3-8s2.7 5 5.3 5c2 0 2.4-2 5.4-2',freeze:'M12 3.5v17M4.6 7.8l14.8 8.4M19.4 7.8 4.6 16.2M9.8 5l2.2 2.2L14.2 5M9.8 19l2.2-2.2 2.2 2.2',lyrics:'M6 4.5h12A2.5 2.5 0 0 1 20.5 7v7a2.5 2.5 0 0 1-2.5 2.5h-5.5L8 20.2v-3.7H6A2.5 2.5 0 0 1 3.5 14V7A2.5 2.5 0 0 1 6 4.5zM7.5 8.8h9M7.5 12.2h5.5',timer:'M12 6.7a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM12 10v3.7l2.6 1.6M9.8 3.3h4.4M12 3.3v3.4',find:'M11 4.5a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13zM15.8 15.8 20 20',most:'M4 6.5h9M4 12h6.5M4 17.5h4M17.5 5.5v13M14.5 15.5l3 3 3-3',az:'M4 11l3.2-7 3.2 7M5.1 8.7h4.2M4.5 14h5.4l-5.4 6h5.4M17.5 5.5v13M14.5 15.5l3 3 3-3',details:'M12 3.5a8.5 8.5 0 1 0 0 17 8.5 8.5 0 0 0 0-17zM12 11v5.5M12 7.6v.01',bars:'M5 19.5v-7M12 19.5v-14M19 19.5v-10',eq:'M6 4.5v6M6 14.5v5M12 4.5v2M12 10.5v9M18 4.5v8M18 16.5v3||M6 10.5a2 2 0 1 0 0 4 2 2 0 0 0 0-4zM12 6.5a2 2 0 1 0 0 4 2 2 0 0 0 0-4zM18 12.5a2 2 0 1 0 0 4 2 2 0 0 0 0-4z',spectrum:'M4 19.5v-5M8 19.5v-10M12 19.5V4.5M16 19.5v-8M20 19.5v-4',note:'M9.5 17.5V6.2L19 4.5v11M9.5 17.5a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0zM19 15.5a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0z',download:'M12 4v11M8 11.5l4 4 4-4M4.5 19.5h15',check:'M5 12.5l4.5 4.5L19 7.5',cloud:'M7 18.5h10.5a4 4 0 0 0 .8-7.9A5.5 5.5 0 0 0 7.6 8.8 4.2 4.2 0 0 0 7 18.5z',home:'M4 10.5 12 4l8 6.5V19a1.5 1.5 0 0 1-1.5 1.5H14.5V14h-5v6.5H5.5A1.5 1.5 0 0 1 4 19z',albums:'M4.5 4.5h6v6h-6zM13.5 4.5h6v6h-6zM4.5 13.5h6v6h-6zM13.5 13.5h6v6h-6z',library:'M4.5 6h15M4.5 12h15M4.5 18h10',playlists:'M4 8v10.5A1.5 1.5 0 0 0 5.5 20H16M9 4h9.5A1.5 1.5 0 0 1 20 5.5V15a1.5 1.5 0 0 1-1.5 1.5H9A1.5 1.5 0 0 1 7.5 15V5.5A1.5 1.5 0 0 1 9 4zM13.7 12.2V7l2.8-.6||M13.7 12.2a1.6 1.6 0 1 1-3.2 0 1.6 1.6 0 0 1 3.2 0z'};
const ic=n=>{const NS='http://www.w3.org/2000/svg',s=document.createElementNS(NS,'svg');s.setAttribute('viewBox','0 0 24 24');s.setAttribute('aria-hidden','true');ICONS[n].split('|').forEach((d,i)=>{if(!d)return;const p=document.createElementNS(NS,'path');p.setAttribute('d',d);if(i)p.setAttribute('class',i>1?'on':'f');s.append(p)});return s};
const put=(b,n,label)=>{b.replaceChildren(ic(n));if(label){b.setAttribute('aria-label',label);b.tip=label}return b};
/* a button in the title of a panel */
const action=(tools,c,n,label,f)=>{const b=put(el('button',null,tools,'ic '+c),n,label);if(f)b.onclick=f;return b};
/* what a panel says when it has nothing to show: say(icon, text, [button, what it does], ...) or say() to take it away */
const nothing=par=>{const e=el('div',null,par,'none');e.say=(n,t,...acts)=>{e.hidden=!n;e.replaceChildren();if(!n)return e;e.append(ic(n));el('p',t,e);if(acts.length){const r=el('div',null,e,'row');for(const[b,f]of acts)el('button',b,r,'btn').onclick=f}return e};return e.say()};
/* how far the coloured part of a slider reaches */
const fill=e=>e.style.setProperty('--p',(e.value-e.min)/(e.max-e.min));document.addEventListener('input',e=>e.target.type==='range'&&fill(e.target),true);
/* a row of choices: [[value, name]]. now() tells which one it is */
const options=(id,all,now,set)=>{const box=$(id);box.setAttribute('role','group');box.setAttribute('aria-label',box.previousElementSibling.textContent);for(const[v,t]of all){const b=el('button',t,box);b.onclick=()=>{set(v);box.paint()};b.v=v}box.paint=()=>{const n=now();for(const b of box.children)b.setAttribute('aria-pressed',b.v===n)};box.paint()};
const tickList=(id,all,has,set)=>{for(const[k,t]of all){const l=el('label',null,$(id)),i=el('input',null,l);i.type='checkbox';i.dataset.k=k;i.checked=has(k);el('span',t,l);i.onchange=()=>set(k,i.checked)}};
/* a list whose lines are ticked, dragged, or moved with arrows. all() gives the keys in order, name(k) what a line says and its icon, and move(k, to) puts one before another, or at the end. drop(k) gives what takes a line away, if it can go. Gives the function that shows it as it is now */
const orderList=(box,kind,{all,name,has,set,move,drop})=>{let shown='';const type='text/x-oli-'+kind;return()=>{const now=all();if(now.join()!==shown){shown=now.join();const at=box.contains(document.activeElement)?document.activeElement.dataset.at:null;box.replaceChildren();
    now.forEach((k,i)=>{const row=el('div',null,box),[t,icon]=name(k),l=el('label',null,row),c=el('input',null,l);row.draggable=true;c.type='checkbox';c.dataset.k=c.dataset.at=k;c.onchange=()=>set(k,c.checked);if(icon)l.append(ic(icon));el('span',t,l,/^l\d$/.test(k)?'m':'');
      for(const[d,word]of[[-1,'up'],[1,'down']]){const b=put(el('button',null,row,'ic'),word,t+': '+word);b.dataset.at=k+word;b.disabled=!now[i+d];b.onclick=()=>move(k,d<0?now[i-1]:now[i+2])}
      const off=drop?.(k);if(off){const b=put(el('button',null,row,'ic'),'x',t+': take it off');b.dataset.at=k+'x';b.onclick=off}
      row.ondragstart=e=>{e.dataTransfer.setData(type,k);e.dataTransfer.effectAllowed='move'};row.ondragover=e=>{if(!e.dataTransfer.types.includes(type))return;e.preventDefault();const r=row.getBoundingClientRect(),low=e.clientY>r.top+r.height/2;row.classList.toggle('over',!low);row.classList.toggle('after',low)};row.ondragleave=()=>row.classList.remove('over','after');
      row.ondrop=e=>{const from=e.dataTransfer.getData(type),low=row.classList.contains('after');row.classList.remove('over','after');if(!now.includes(from))return;e.preventDefault();const to=low?now[i+1]:k;if(from!==k&&from!==to)move(from,to)}});
    if(at)(q=>q?.disabled?[...q.parentNode.querySelectorAll('.ic')].find(b=>!b.disabled):q)([...box.querySelectorAll('[data-at]')].find(e=>e.dataset.at===at))?.focus({preventScroll:true})}
  for(const c of box.querySelectorAll('input'))c.checked=has(c.dataset.k)}};
const fmt=s=>{s=Math.max(0,Math.round(s||0));const h=Math.floor(s/3600),m=Math.floor(s/60)%60;return(h?h+':'+String(m).padStart(2,'0'):m)+':'+String(s%60).padStart(2,'0')};
const many=(n,w)=>n.toLocaleString('en')+' '+w+(n===1?'':'s'),sum=ss=>ss.reduce((n,s)=>n+(s.d||0),0);
/* from a day on in weeks, days and hours, without those that are none: 5 w 6 d 23 h */
const long=s=>{const m=Math.round(s/60),h=Math.floor(m/60);return m<60?m+' min':h<24?h+' h '+m%60+' min':[[Math.floor(h/168),'w'],[Math.floor(h/24)%7,'d'],[h%24,'h']].filter(([n])=>n).map(([n,u])=>n.toLocaleString('en')+' '+u).join(' ')};
const compare=new Intl.Collator('en',{sensitivity:'base',numeric:true}).compare;
const enc=p=>p.split('/').map(encodeURIComponent).join('/'),within=(a,file)=>a.p?a.p+'/'+file:file,TOP='Top folder';
/* lower case, no accents, no punctuation. Tamil vowel signs are marks too, so only Latin accents go. */
HD.fold=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').normalize('NFC').toLowerCase().replace(/[^\p{L}\p{M}\p{N}]+/gu,' ').trim();
/* "A. R. Rahman" is found as "a r rahman" and as "ar rahman" */
const index=parts=>{const x=HD.fold(parts.filter(Boolean).join(' ')),j=x.replace(/(?<=^| )(\p{L}) (?=\p{L}(?: |$))/gu,'$1');return' '+(j===x?x:x+' '+j)};
let msgTimer;const message=$('msg');HD.say=(t,undo,label='Undo')=>{const m=message,was=m.hidden,top=[...document.querySelectorAll('dialog[open]')].at(-1)||document.fullscreenElement||document.body;if(m.parentNode!==top)top.append(m);m.textContent=t;m.hidden=false;if(was)fadeIn(m);if(undo)el('button',label,m).onclick=()=>{m.hidden=true;undo()};clearTimeout(msgTimer);msgTimer=setTimeout(()=>m.hidden=true,undo?9000:4000)};
/* a small question. Gives the text typed, or the button chosen, or null */
const dialog=(title,value,buttons)=>new Promise(done=>{const d=$('dlg'),input=d.querySelector('input'),row=d.querySelector('.row');d.querySelector('h2').textContent=title;input.hidden=value==null;input.value=value??'';row.replaceChildren();d.returnValue='';
  buttons.forEach((b,i)=>{const e=el('button',b,row,i?'':'go');e.value=b});const no=el('button','Cancel',row);no.type='button';no.onclick=()=>d.close('');
  d.onclose=()=>done(d.returnValue?(value==null?d.returnValue:input.value):null);d.showModal();if(value!=null)input.select()});
HD.ask=(title,value='')=>dialog(title,value,['OK']);

/* ---- saved in this browser ---- */
const memory={},KEEP=['fav','plays','lists','smart','rate','rules','presets','phones','log','timed','marks','skips','mood','names','tops','drills','daily','tonic','mute'],watchers=[];let warned=false; // memory is only used when the browser is full
/* whose data it is: '' for that of this browser, or the id of a profile at a shared server (8z-people.js). Everyone has a place of their own for these, so people can share a device. All else, such as the look, is the device's */
const EACH=new Set([...KEEP,'queue','place','queues','recent','changedAt','exportedAt','copiedAt','uncopied','brainz','brainzwait','look','ui','ui-preview']);let PROFILE='';
/* the part of the settings that is the look. The rest is about the device: its volume, its speakers, the quality, and what may go to others. Each profile has a look of its own on each device, under "look", and the one of the device until something is changed.
   It is read and written as part of "settings", so that nothing else has to know. The layouts are kept in the same way */
const LOOKKEYS=['simple','skin','skinage','skinown','skinletters','skinpattern','acc','hue','theme','black','light','corner','contrast','row','fs','panels','bar','baroff','wavebar','waveh','menuoff','keys','letterStrip','start','tinted','live','looks','visual','viz','stage','mini','letters','singpic'],LAYOUTS=['ui','ui-preview'];
const lookOf=o=>Object.fromEntries(Object.entries(o||{}).filter(([k,v])=>LOOKKEYS.includes(k)&&v!==undefined)),notLook=o=>Object.fromEntries(Object.entries(o||{}).filter(([k])=>!LOOKKEYS.includes(k))),isMap=x=>!!x&&typeof x==='object'&&!Array.isArray(x);
const storeAt=k=>'hdplayer:'+(PROFILE&&EACH.has(k)?'@'+PROFILE+':':'')+k;
const readAt=at=>{if(at in memory)return memory[at];try{return JSON.parse(localStorage.getItem(at))}catch(e){return null}};
HD.store={get(key,start){if(key==='log')return logs.list??start;if(PROFILE&&key==='settings'){const o=readAt('hdplayer:settings'),own=readAt(storeAt('look'));return isMap(own)?{...notLook(o),...lookOf(own)}:o??start}
    return readAt(storeAt(key))??(PROFILE&&LAYOUTS.includes(key)?readAt('hdplayer:'+key):null)??start},
  put(key,v){if(key==='settings'){const same=JSON.stringify(lookOf(this.get(key)))===JSON.stringify(lookOf(v));if(PROFILE){if(!same)this.put('look',lookOf(v));v={...lookOf(readAt('hdplayer:settings')),...notLook(v)}}if(!same)HD.lookChanged?.()}
    const at=storeAt(key);try{localStorage.setItem(at,JSON.stringify(v));delete memory[at]}catch(e){memory[at]=v;if(!warned&&KEEP.includes(key)){warned=true;HD.say('Your changes are not being saved: this browser has no room for them.')}}},
  /* always starts from what is stored now, so that two open tabs don't undo each other */
  change(key,fn,start){let v;if(key==='log')v=logs.change(fn,start);else{v=fn(this.get(key,start));this.put(key,v)}if(KEEP.includes(key)){if(!this.get('changedAt'))this.put('changedAt',Math.floor(Date.now()/1000));watchers.forEach(f=>f(key))}return v}};
addEventListener('storage',e=>{if(e.key==='hdplayer:logged')return logs.heard(e.newValue);const k=KEEP.find(k=>storeAt(k)===e.key);if(k)watchers.forEach(f=>f(k))});
/* the profile of each server that was opened here: {address: {id, name, key, owner}}, or {none: true} for someone who just listens */
const whos=()=>{const w=HD.store.get('who');return w&&typeof w==='object'&&!Array.isArray(w)?w:{}},whoAt=cfg=>{const w=cfg?.kind==='http'?whos()[cfg.base||'']:null;return w?.key&&/^\w+$/.test(w.id)?w.id:''};

/* ---- what was played ---- "log": [when it started, song, seconds heard]. It only grows, so it has a database, with a record for each play and room for a lifetime.
   It is read once, at the start, and changes that come before are made again on what it holds. "logtail" has what is on its way there, since a page that closes may not get it done.
   Without a database it is in localStorage, as it once was, and the oldest go after LOGSIZE */
const LOGSIZE=20000,logs=HD.logs={list:null,saved:Promise.resolve(),late:[],db:null,plain:false,turn:0,arrived:[]};
{const read=key=>{try{const l=JSON.parse(localStorage.getItem(key));return Array.isArray(l)?l.filter(e=>Array.isArray(e)&&Number.isFinite(e[0])&&typeof e[1]==='string'):[]}catch(e){return[]}},drop=key=>{try{localStorage.removeItem(key)}catch(e){}};
  const open=()=>new Promise((done,no)=>{const q=indexedDB.open('olilog',1);q.onupgradeneeded=()=>q.result.createObjectStore('log');q.onerror=()=>no(q.error);q.onsuccess=()=>{q.result.onversionchange=()=>q.result.close();done(q.result)}});
  /* does work(store) and says when it is on the disk */
  const inDb=(mode,work)=>new Promise((done,no)=>{const t=logs.db.transaction('log',mode);let out;t.oncomplete=()=>done(out);t.onabort=t.onerror=()=>no(t.error);out=work(t.objectStore('log'))});
  const all=async(who=PROFILE)=>{const at=IDBKeyRange.bound([who],[who,[]]),[k,v]=await inDb('readonly',o=>[o.getAllKeys(at),o.getAll(at)]).then(r=>r.map(q=>q.result));return k.map((e,i)=>[e[1],e[2],v[i]])};
  /* [what is new or different, what is gone] between two lists. Most of the time only the end is another */
  const between=(was,now)=>{let a=0,b=0;const n=Math.min(was.length,now.length);while(a<n&&was[a]===now[a])a++;while(b<n-a&&was[was.length-1-b]===now[now.length-1-b])b++;
    const key=e=>e[0]+'|'+e[1],had=new Map(was.slice(a,was.length-b).map(e=>[key(e),e])),put=[];for(const e of now.slice(a,now.length-b)){const k=key(e);if(had.get(k)?.[2]!==e[2])put.push(e);had.delete(k)}return[put,[...had.values()]]};
  let tail=[];const keepTail=who=>{const at='hdplayer:'+(who?'@'+who+':':'')+'logtail';try{if(tail.length)localStorage.setItem(at,JSON.stringify(tail));else localStorage.removeItem(at)}catch(e){}};
  const write=(was,now)=>logs.saved=write_(was,now),write_=(was,now)=>{const[put,gone]=between(was,now),who=PROFILE;if(!put.length&&!gone.length)return Promise.resolve();
    const mine=put.length+gone.length<=20?[...put,...gone.map(e=>[e[0],e[1],null])]:[];tail.push(...mine);keepTail(who);
    return inDb('readwrite',o=>{for(const e of put)o.put(e[2],[who,e[0],e[1]]);for(const e of gone)o.delete([who,e[0],e[1]])}).then(()=>{if(who===PROFILE){tail=tail.filter(e=>!mine.includes(e));keepTail(who)}try{localStorage.setItem('hdplayer:logged',JSON.stringify([who,Math.random()]))}catch(e){}},
      e=>{if(!warned){warned=true;HD.say('Your changes are not being saved: '+(e?.name==='QuotaExceededError'?'this browser has no room for them.':'the browser does not write them down.'))}})};
  const plain=()=>{logs.plain=true;logs.list=null;const l=read(storeAt('log'));if(l.length)logs.list=l;for(const[f,start]of logs.late.splice(0))logs.change(f,start)};
  logs.change=(f,start)=>{const was=logs.list,now=f(was??start);logs.list=now;logs.turn++;
    if(logs.plain){logs.list=now.slice(-LOGSIZE);try{localStorage.setItem(storeAt('log'),JSON.stringify(logs.list))}catch(e){}}else if(logs.db&&!logs.late)write(was??[],now);else logs.late?.push([f,start]);return logs.list};
  /* that of somebody else in this browser */
  logs.of=who=>logs.db?all(who):Promise.resolve([]);
  /* reads what is there for PROFILE. The list of an earlier Oli comes along, once */
  logs.load=()=>logs.ready=(async()=>{logs.late=[];tail=[];const who=PROFILE,old=read(storeAt('log')),end=read(storeAt('logtail'));logs.list=old.length?old:null;
    try{logs.db??=await open();const has=await all();if(who!==PROFILE)return;const m=new Map([...old,...has].map(e=>[e[0]+'|'+e[1],e]));for(const e of end)e[2]===null?m.delete(e[0]+'|'+e[1]):m.set(e[0]+'|'+e[1],e);
      let l=[...m.values()];if(old.length||end.length)l.sort((p,q)=>p[0]-q[0]);let now=l;for(const[f,start]of logs.late)now=f(now.length?now:start);logs.late=null;logs.list=now?.length?now:null;
      const done=write(has,now??[]);if(old.length||end.length)done.then(()=>{if(old.length)drop(storeAt('log'));if(end.length&&!tail.length)drop(storeAt('logtail'))})}
    catch(e){if(who===PROFILE)plain()}
    if(logs.list)logs.arrived.forEach(f=>f())})();
  /* another tab has written something. What is written here meanwhile comes after what is read, so then it is read again */
  logs.heard=async v=>{if(!logs.db||logs.late)return;try{if(JSON.parse(v)[0]!==PROFILE)return}catch(e){return}let turn,l;do{turn=logs.turn;l=await all()}while(turn!==logs.turn);logs.list=l.length?l:null;watchers.forEach(f=>f('log'))}}
PROFILE=whoAt(HD.store.get('source',null));logs.load();
/* the first time this version opens: set aside a copy of what the earlier player saved, before anything is written */
if(HD.store.get('before2')==null){const old={};for(const k of['fav','plays','lists','smart','settings','queue','place','changedAt','exportedAt']){const v=HD.store.get(k);if(v!=null)old[k]=v}
  try{localStorage.setItem('hdplayer:before2',JSON.stringify(old))}catch(e){HD.say('There is no room in this browser for a copy of what the earlier player saved. Your data is still there.')}}
/* and bring over, once, what was set in the prototype */
{const proto=k=>{try{return JSON.parse(localStorage.getItem('hdproto:'+k))}catch(e){return null}},[rates,counts,st]=['rate','plays','state'].map(proto);
  if((rates||counts||st)&&!HD.store.get('fromPrototype')){HD.store.put('fromPrototype',true);if('fromPrototype'in memory)delete memory.fromPrototype;else{ // no room: try again next time
    
    if(rates)HD.store.change('rate',r=>({...rates,...r}),{});if(counts)HD.store.change('plays',p=>{const o={...p};for(const i in counts)o[i]=[(o[i]?.[0]||0)+counts[i][0],Math.max(o[i]?.[1]||0,counts[i][1])];return o},{});
    if(st){const{cur,layouts,facets,cols,sort,tile,eq,look:l}=st;if(!HD.store.get('ui'))HD.store.put('ui',{cur,layouts,facets,cols,sort,tile});if(eq?.b&&!HD.store.get('eq'))HD.store.put('eq',{on:!!eq.on,name:eq.name,bands:eq.b});
      if(l)HD.store.change('settings',s=>({acc:l.acc,row:l.row,fs:l.fs,theme:l.theme,...s}),{})}}}}
const setting=(k,start)=>HD.store.get('settings',{})[k]??start,setSetting=(k,v)=>HD.store.change('settings',s=>({...s,[k]:v}),{});

/* ---- the library ---- */
let LIB=null,every=[],FILMS={},filmOf={},hasFilms=false,groupCache={};HD.byId=new Map();
const libraryWatchers=[];HD.onLibrary=f=>libraryWatchers.push(f);
function indexLibrary(library,infoObj){
  window.LIBRARY=LIB=library||null;window.INFO=infoObj||{};
  every=LIB?LIB.albums:[];FILMS=window.INFO?.films||{};filmOf=window.INFO?.songs||{};hasFilms=Object.keys(FILMS).length>0;HD.byId=new Map();
  for(const k in FILMS){const f=FILMS[k];f.d??=[];f.k??=[];f.x_=index([f.t,...f.d,...f.k])+initials([...f.d,...f.k])}
  for(const a of every){indexAlbum(a);for(const s of a.s){const had=HD.byId.get(s.i);if(!had||(had.al.under&&!a.under))HD.byId.set(s.i,s)}}
  groupCache={};for(const f of libraryWatchers)try{f()}catch(e){}}
/* "S. P. Balasubrahmanyam" is found by SPB too. Two spaces go before each of these, so that they are not taken for words that sound like something */
const initials=names=>{let o='';for(const n of names){const w=HD.fold(n).split(' ');if(w.length>2&&w.length<7&&w.every(x=>/^[a-z]/.test(x)))o+='  '+w.map(x=>x[0]).join('')}return o};
/* what a song and its album are found by */
function indexAlbum(a){a.p??='';a.by??=[];a.t??='';a.under=a.p.startsWith('_');delete a.noCover;delete a.dirs_;
    for(const s of a.s){s.al=a;s.a??=[];s.c??=[];s.l??=[];s.g??=[];delete s.k_;const f=filmOf[s.i];if(f){s.film=FILMS[f[0]];s.sure=!f[1]}else{delete s.film;delete s.sure}s.x_=index([s.t,a.t,a.y,...s.a,...s.c,...s.l])+initials(new Set([...s.a,...s.c,...s.l]))+(s.film?.x_||'')}
    a.x_=index([a.t,a.y,...a.by])+initials(a.by)}
if(window.LIBRARY)indexLibrary(window.LIBRARY,window.INFO);
/* "S.P." and "S. P." are the same person, and those that were joined in the check-up are too (4d-names.js). The spelling used most is the one shown. */
const keyOf=n=>{const k=HD.fold(n)||n;return oneName.get(k)||k};
/* key -> {name, songs, rank by name}, for one of the filters */
const groups=k=>groupCache[k]??=(()=>{const F=FILTERS[k],m=new Map();for(const s of HD.songs)for(const n of new Set(F.of(s))){const key=F.plain?n:keyOf(n);let g=m.get(key);if(!g)m.set(key,g={key,names:new Map()});g.names.set(n,(g.names.get(n)||0)+1)}
  for(const g of m.values())g.name=F.label?F.label(g.key):[...g.names].sort((p,q)=>q[1]-p[1])[0][0];
  const by=F.order||((p,q)=>compare(p.name,q.name));[...m.values()].sort(by).forEach((g,i)=>g.rank=i);return m})();
function choose(){groupCache={};const all=setting('hidden',false);HD.albums=every.filter(a=>all||!a.under);HD.songs=HD.albums.flatMap(a=>a.s);
  /* place in the library by album, then disc and track */
  let n=0;for(const a of [...HD.albums].sort((p,q)=>compare(p.t,q.t)||compare(p.p,q.p)))for(const s of a.s)s.r_=n++;if(typeof forget==='function')forget()}
/* a small cover, from the sheets the build makes. Without them the image itself, and without that the initial */
/* a sheet with 64 covers comes from the disk once. Until then the boxes are plain, and then their covers fade in */
const sheets=new Map(),onSheet=(src,box)=>{let who=sheets.get(src);if(who===true)return;if(!who){sheets.set(src,who=[]);const i=new Image(),go=()=>{sheets.set(src,true);for(const b of who){b.classList.remove('waits');fadeIn(b,220)}};i.src=src;i.decode().then(go,go)}box.classList.add('waits');who.push(box)};
HD.onLibrary(()=>sheets.clear());
/* the place of a small cover on its sheet */
const sheetOf=(a,s,box)=>{const n=a.v-1,put=src=>{if(!src)return;s.backgroundImage='url("'+src+'")';s.backgroundSize='800%';s.backgroundPosition=n%8/7*100+'% '+Math.floor(n%64/8)/7*100+'%';if(box)onSheet(src,box)};
  const u=HD.source.sheetUrl(Math.floor(n/64),LIB?.built);if(typeof u==='string'){put(u);return u}if(u?.then)u.then(put,()=>{});return''};
const coverAddress=a=>a.pic||HD.source.coverUrl(a),setCoverImg=(g,a,fail)=>{const u=coverAddress(a);if(typeof u==='string'){if(u)g.src=u;else fail?.()}else if(u?.then)u.then(x=>x?g.src=x:fail?.(),()=>fail?.());else fail?.()};
HD.cover=(a,px,par)=>{const box=el('div',null,par,'cov');box.setAttribute('aria-hidden','true');if(px)box.style.width=box.style.height=px+'px';
  const initial=()=>{const b=box.querySelector('.bars');box.textContent=(a?.t.match(/[\p{L}\p{N}]/u)||['♪'])[0].toUpperCase();if(b)box.append(b)};
  if(a?.v)sheetOf(a,box.style,box);
  else if(a?.c&&!a.noCover){const g=el('img',null,box);g.alt='';g.loading='lazy';g.decoding='async';g.onerror=()=>{a.noCover=true;initial()};setCoverImg(g,a,initial)}else initial();return box};
/* the moving bars on the cover of the song that plays */
const beats=(row,on)=>{const c=row.querySelector('.cov,.nr'),b=c?.querySelector('.bars');if(!on)b?.remove();else if(c&&!b){const d=el('span',null,c,'bars');for(let i=0;i<3;i++)el('i',null,d)}};
