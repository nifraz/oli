/* ---- playlists that fill themselves ---- a rule is {name, all, when: [{f, op, v}], limit, order}, saved under "rules" */
const DAYS={played:{name:'Last played',of:s=>plays[s.i]?.[1]||0},added:{name:'Added',of:s=>s.m||0}};
const NUMBERS={rate:{name:'Rating',unit:'stars',of:s=>rate[s.i]||0},plays:{name:'Plays',unit:'times',of:s=>plays[s.i]?.[0]||0},length:{name:'Length',unit:'minutes',of:s=>(s.d||0)/60}};
const named=k=>k!=='al'&&k!=='rate'&&!!FILTERS[k],OPS=f=>NUMBERS[f]?{atleast:'is at least',atmost:'is at most'}:DAYS[f]?{within:'is in the last',notwithin:'is not in the last'}:f==='fav'?{is:'is'}:{is:'is',not:'is not'};
const ORDERS={album:'By album',random:'In any order',newest:'Newest first',most:'Most played first',least:'Longest unheard first'};
/* what one condition asks of a song. A condition this page doesn't know matches nothing */
function meets({f,op,v}){if(!(named(f)||NUMBERS[f]||DAYS[f]||f==='fav')||!Object.hasOwn(OPS(f),op))return()=>false;
  if(f==='fav')return s=>fav.has(s.i)===!!v;if(NUMBERS[f]){const{of}=NUMBERS[f];return op==='atleast'?s=>of(s)>=v:s=>of(s)<=v}
  if(DAYS[f]){const{of}=DAYS[f],from=Date.now()/1000-v*86400;return s=>of(s)>=from===(op==='within')}
  const key=toKey(f,String(v));return s=>keysOf(s,f).includes(key)===(op==='is')}
HD.rule=r=>{const tests=r.when.map(meets),n=+r.limit>0?+r.limit:1/0,p=s=>plays[s.i]||[0,0];
  const ss=HD.songs.filter(s=>!tests.length||(r.all===false?tests.some(t=>t(s)):tests.every(t=>t(s)))).sort(inOrder);
  const by={newest,most:(a,b)=>p(b)[0]-p(a)[0]||p(b)[1]-p(a)[1],least:(a,b)=>p(a)[1]-p(b)[1]}[r.order];
  return(r.order==='random'?mixed(ss):by?ss.sort(by):ss).slice(0,n)};
const rules=()=>HD.store.get('rules',[]),ruleSongs=name=>{const r=rules().find(r=>r.name===name);return r?HD.rule(r):[]};
/* why a rule finds nothing: often a name that has left the library */
const noMatch=name=>{const gone=rules().find(r=>r.name===name)?.when.find(w=>named(w.f)&&w.op==='is'&&!groups(w.f).has(toKey(w.f,String(w.v))));return gone?gone.v+' is not in the library now, so no song matches.':'No song matches these rules now.'};
/* old: the rule to change. first and called: for a new one, a condition and a name to begin with */
function editRule(old,first,called){const d=$('rule'),box=d.querySelector('.whens'),name=d.querySelector('.name'),all=d.querySelector('.all'),order=d.querySelector('.order'),limit=d.querySelector('.limit');
  const fields={...Object.fromEntries(Object.keys(FILTERS).filter(k=>known(k)&&named(k)).map(k=>[k,FILTERS[k].name])),...Object.fromEntries([...Object.entries(NUMBERS),...Object.entries(DAYS)].map(([k,x])=>[k,x.name])),fav:'Favourite'};
  const options=(s,o,v)=>{s.replaceChildren();for(const k in o)el('option',o[k],s).value=k;if(v!=null)s.value=v;if(!s.value)s.selectedIndex=0};
  const hidden=old?old.when.filter(w=>!fields[w.f]):[],read=()=>({name:name.value.trim(),all:all.value==='all',when:[...[...box.children].map(r=>r.read()).filter(w=>w.v!==''&&w.v!=null),...hidden],limit:Math.max(0,Math.floor(+limit.value||0)),order:order.value});
  const hits=()=>d.querySelector('.hits').textContent=many(HD.rule(read()).length,'song').replace(/song$/,'song matches now').replace(/songs$/,'songs match now');
  const add=w=>{const r=el('div',null,box,'when row'),f=el('select',null,r,'f'),op=el('select',null,r,'op'),slot=el('span',null,r,'slot');f.setAttribute('aria-label','What');op.setAttribute('aria-label','How');options(f,fields,w.f);
    const value=v=>{slot.replaceChildren();const k=f.value,F=FILTERS[k],few=named(k)&&F.plain&&k!=='folder';let e;
      if(k==='fav'||few){e=el('select',null,slot,'v');const o=k==='fav'?{yes:'yes',no:'no'}:{'':'Choose…',...Object.fromEntries([...groups(k).values()].sort(F.order||((p,q)=>p.rank-q.rank)).map(g=>[g.key,g.name]))};if(few&&v)o[v]??=v;options(e,o,k==='fav'?v===false?'no':'yes':v??'')}
      else if(named(k)){e=el('input',null,slot,'v');e.placeholder='Name';e.value=v??'';const l=el('datalist',null,slot);l.id='names'+Math.random();e.setAttribute('list',l.id);for(const g of[...groups(k).values()].sort((p,q)=>p.rank-q.rank))el('option',null,l).value=k==='folder'?g.key:g.name}
      else{e=el('input',null,slot,'v');e.type='number';e.min=0;e.step=k==='length'?'any':1;e.value=v??'';el('span',NUMBERS[k]?.unit||'days',slot,'m')}e.setAttribute('aria-label','Value');e.onkeydown=v=>{if(v.key==='Enter')v.preventDefault()}};
    const kind=v=>{options(op,OPS(f.value),v?.op);value(v?.v)};kind(w);f.onchange=()=>kind();
    r.read=()=>{const v=slot.querySelector('.v').value.trim(),k=f.value;return{f:k,op:op.value,v:k==='fav'?v==='yes':named(k)||v===''?v:+v}};
    put(el('button',null,r,'ic rm'),'x','Remove this condition').onclick=()=>{r.remove();hits()}};
  d.querySelector('h2').textContent=old?'Edit rules':'New playlist from rules';box.replaceChildren();name.value=old?.name||called||'';all.value=old?.all===false?'any':'all';options(order,ORDERS,old?.order);limit.value=+old?.limit>0?old.limit:'';d.querySelector('.kept').textContent=hidden.length?'Also kept, but not shown: '+list(hidden.map(w=>FILTERS[w.f]?.name||w.f))+'.':'';
  for(const w of old?old.when.filter(w=>fields[w.f]):[first||{f:'c'}])add(w);hits();d.oninput=d.onchange=hits;d.querySelector('.more').onclick=()=>{add({f:'a'});box.lastChild.querySelector('.f').focus();hits()};d.querySelector('.no').onclick=()=>d.close();
  d.querySelector('form').onsubmit=e=>{e.preventDefault();const r=read();if(!r.name){name.focus();return}
    HD.store.change('rules',rs=>{const i=old?rs.findIndex(x=>x.name===old.name):-1;r.name=free(r.name,rs.filter((_,n)=>n!==i));if(i<0)return[...rs,r];const src=HD.query.source;if(src.kind==='rule'&&src.name===old.name)src.name=r.name;return rs.with(i,r)},[]);
    d.close();HD.setSource({kind:'rule',name:r.name})};
  d.showModal();d.scrollTop=0;if(!old)name.focus()}

/* ---- songs like another one ---- */
const LEFTOUT=/dialogue|theme|\bbgm\b|karaoke|instrumental|original score/i,sharedKeys=(p,q,k)=>{const other=keysOf(q,k);let n=0;for(const x of keysOf(p,k))if(x!=='chorus'&&other.includes(x))n++;return n};
HD.likeness=(p,q)=>{const years=p.al.y&&q.al.y?Math.abs(p.al.y.slice(0,4)-q.al.y.slice(0,4)):99;
  return 3*Math.min(2,sharedKeys(p,q,'a'))+(sharedKeys(p,q,'c')?3:0)+(sharedKeys(p,q,'l')?1:0)+(years<=3?2:years<=8?1:0)+(rate[q.i]||0)/2+(sharedKeys(p,q,'lang')?1:-3)+moodFit(p,q)};
/* songs with the same mood fit better, once both are measured */
const moodFit=(p,q)=>{const a=rushOf(p),b=a==null?null:rushOf(q);return b==null?0:2-4*Math.abs(a-b)};
/* some of the best, so that no two mixes are the same. A title comes only once: many songs are on several albums */
HD.like=(song,count,out=queue.map(e=>e.s))=>{if(!song.al)return[];const ids=new Set(out.map(s=>s.i)),titles=new Set([song,...out].map(s=>HD.fold(s.t))),best=[];
  for(const[,s]of HD.songs.filter(s=>s!==song&&!ids.has(s.i)&&!(s.d<100)&&!LEFTOUT.test(s.t)&&!LEFTOUT.test(s.al.t)).map(s=>[HD.likeness(song,s)+Math.random()*4-6*(1-chanceOf(s)),s]).sort((p,q)=>q[0]-p[0])){const t=HD.fold(s.t);if(titles.has(t))continue;titles.add(t);best.push(s);if(best.length>=3*count)break}
  return spread(mixed(best).slice(0,count).map(s=>({s})),[{s:song}]).map(e=>e.s)};
HD.startMix=song=>{const more=HD.like(song,30,[]);if(!more.length)return HD.say('No similar songs were found.');
  lineUp([song,...more].map(s=>({s})));HD.say('A mix of songs like '+song.t+'.')};
/* the endless queue: ten more when fewer than four are left */
let endless=setting('endless',false);const topUp=()=>{if(repeat||!cur||queue.length-pos>4)return;if(dj){fillUp();if(dj)return}if(!endless)return;const ss=HD.like(cur,10);if(ss.length)HD.addToQueue(ss)};
HD.endless=on=>{endless=on;setSetting('endless',on);if(want)topUp();panel()};/* finding them takes a moment, so the song starts first */
let topUpSoon;HD.on('song',()=>{clearTimeout(topUpSoon);topUpSoon=setTimeout(()=>{if(want)topUp()},400)});

/* ---- the sleep timer ---- */
const FADE=30; // seconds
let sleepAt=null,sleepLeft=0,sleepTimer,hush=1;const sleepText=()=>'Sleep timer'+(sleepAt==='end'?': after this song':sleepAt==='album'?': after this album':sleepAt==='songs'?': after '+(sleepLeft>1?sleepLeft+' more songs':'this song'):sleepAt?': '+Math.max(1,Math.ceil((sleepAt-Date.now())/60000))+' min left':'');
const paintSleep=()=>put($('sleep'),'timer',sleepText()).setAttribute('aria-pressed',!!sleepAt);
/* minutes, or "end" for after this song, "album" for after its album, "songs" for after so many, or null for off */
HD.sleep=(when,n=3)=>{clearTimeout(sleepTimer);sleepAt=when>0?Date.now()+when*60000:when||null;sleepLeft=n;if(hush<1){hush=1;volume()}if(when>0){const ms=when*60000,fade=Math.min(FADE*1000,ms/2);sleepTimer=setTimeout(()=>hushDown(fade),ms-fade)}paintSleep()};
/* it gets quiet slowly, and is silent at the time that was asked for */
const hushDown=ms=>{const end=sleepAt,go=()=>{const x=Math.max(0,(end-Date.now())/ms);if(!sounding())hush=1;else{hush=x*x;volume()}if(x>0){sleepTimer=setTimeout(go,60);return}sleepAt=null;paintSleep();if(sounding()){HD.toggle();HD.say('The sleep timer stopped the music.')}hush=1;setTimeout(volume,200)};go()};
/* whether the music stops when this song is over */
const lastOne=()=>{if(sleepAt==='end')return true;if(sleepAt==='songs')return sleepLeft<=1;if(sleepAt!=='album')return false;const n=repeat==='one'?-1:follows();return n<0||queue[n].s.al!==cur?.al},sleepCount=()=>{if(sleepAt==='songs'){sleepLeft--;paintSleep()}};
/* the song is over and nothing may follow. The next one waits for the play button */
function sleepNow(){HD.sleep(null);const n=repeat==='one'?pos:follows();want=false;A[live].pause();n<0?paintState():load(n,false);HD.say('The sleep timer stopped the music.')}
paintSleep();$('sleep').onpointerenter=paintSleep;
$('sleep').onclick=()=>{menuUnder($('sleep'),[{t:'Off',on:!sleepAt,f:()=>HD.sleep(null)},null,...[15,30,60].map(m=>({t:m+' minutes',f:sleepIn(m)})),...Object.entries(SLEEPS).map(([k,t])=>({t:'After '+t,on:sleepAt===k,f:sleepIn(k)}))])};
const SLEEPS={end:'this song',album:'this album',songs:'3 songs'},sleepIn=m=>()=>{HD.sleep(m);HD.say('The music stops '+(m>0?'in '+m+' minutes.':'after '+SLEEPS[m]+'.'))};

/* ---- the mini player ---- a small window that stays on top */
let mini=null;
HD.mini=async()=>{const api=window.documentPictureInPicture;if(!api)return HD.say('This browser has no mini player.');if(mini){mini.win.close();return}
  let win;try{win=await api.requestWindow({width:380,height:150})}catch(e){return HD.say('The browser did not open the mini player.')}
  const doc=win.document,html=doc.documentElement;for(const s of document.querySelectorAll('style'))doc.head.append(doc.importNode(s,true));doc.title='Oli';const body=doc.body;body.className='mini';let line,left;
  mini={win,look(){html.dataset.theme=document.documentElement.dataset.theme;html.style.cssText=document.documentElement.style.cssText},
    time(){if(!line||line.held)return;const a=A[live],d=a.duration||cur?.d||0;line.value=cur&&d?a.currentTime/d*1000:0;fill(line);left.textContent=fmt(cur?Math.floor(a.currentTime):0)+' / '+fmt(d)},
    paint(){body.replaceChildren();if(cur)HD.cover(cur.al,96,body);const d=el('div',null,body,'t');el('b',cur?.t||'Nothing is playing',d,'cut');el('span',cur?list(cur.a):'',d,'m cut');
      const r=el('div',null,d,'row'),b=(n,label,c,f)=>{put(el('button',null,r,'ic '+c),n,label).onclick=f};b('prev','Previous','prev',()=>HD.step(-1));b(sounding()?'pause':'play',sounding()?'Pause':'Play','pp',()=>HD.toggle());b('next','Next','next',()=>HD.step(1));if(cur?.al)heart(cur,r);left=el('span','',r,'time');
      line=el('input',null,d);line.type='range';line.min=0;line.max=1000;line.setAttribute('aria-label','Position');line.oninput=()=>{line.held=true;fill(line)};line.onchange=()=>{const a=A[live];line.held=false;if(cur&&a.duration)a.currentTime=line.value/1000*a.duration};notches(line,n=>jump(n*5));this.time()}};
  mini.look();mini.paint();hovers(doc);win.addEventListener('keydown',onKey);win.addEventListener('pagehide',()=>{mini=null;$('mini').setAttribute('aria-pressed',false)});$('mini').setAttribute('aria-pressed',true)};
for(const k of['song','state'])HD.on(k,()=>mini?.paint());watchers.push(k=>k==='fav'&&mini?.paint());
put($('mini'),'mini','Mini player').onclick=()=>HD.mini();$('mini').hidden=!window.documentPictureInPicture;

/* ---- full screen ---- the same view without the browser around it. Nothing is laid out anew, so what is changed there stays, and the lists stay where they are */
const root_=document.documentElement,wholeScreen=matchMedia('(display-mode:fullscreen)');
HD.full=()=>document.fullscreenElement?document.exitFullscreen():wholeScreen.matches?HD.say('Press F11 to leave full screen.'):root_.requestFullscreen().catch(()=>HD.say('The browser did not allow full screen.'));
/* F11 gives the same view, so the button is lit then too */
const paintFull=()=>{const f=document.fullscreenElement,on=f===root_||!f&&wholeScreen.matches;put($('full'),'full',on?'Leave full screen':'Full screen').setAttribute('aria-pressed',on)};
document.addEventListener('fullscreenchange',()=>{P.spectrum?.root?.classList.remove('idle');(document.fullscreenElement||document.body).append(message);$('looks')?.remove();paintFull()});
wholeScreen.onchange=paintFull;paintFull();$('full').onclick=()=>HD.full();

/* ---- statistics ---- "log" holds [when it started, song, seconds heard] for each song that counted as played. The last one grows while it plays */
const LOGSIZE=20000;let entry=null;
HD.on('played',s=>{entry=[Math.floor(startedAt/1000),s.i,Math.round(heard)];HD.store.change('log',l=>[...l,entry].slice(-LOGSIZE),[])});
function note(){const n=Math.round(heard);if(!entry||entry[2]===n)return;const was=entry;entry=[was[0],was[1],n];HD.store.change('log',l=>{const i=l.findLastIndex(e=>e[0]===was[0]&&e[1]===was[1]);return i<0?l:l.with(i,entry)},[])}
addEventListener('pagehide',note);
/* the last so many days, or null for all time. That takes in the plays from before there was a log */
HD.stats=days=>{const from=days==null?-1/0:Date.now()/1000-days*86400,log=HD.store.get('log',[]).filter(e=>e[0]>=from),n=new Map(),time=new Map(),hours=Array(24).fill(0);let seconds=0;const more=(m,k,x)=>m.set(k,(m.get(k)||0)+x);
  for(const[at,i,s]of log){more(n,i,1);more(time,i,s);hours[new Date(at*1000).getHours()]+=s;seconds+=s}if(days==null)for(const i in plays)n.set(i,Math.max(n.get(i)||0,plays[i][0]));
  const all={s:new Map(),al:new Map(),a:new Map(),c:new Map()},add=(m,key,name,k,i)=>{const o=m.get(key)||{key,name,n:0,time:0};o.n+=k;o.time+=time.get(i)||0;m.set(key,o)};
  for(const[i,k]of n){const s=HD.byId.get(i);if(!s)continue;add(all.s,i,s.t,k,i);add(all.al,s.al.p,s.al.t,k,i);for(const f of['a','c'])for(const key of keysOf(s,f))add(all[f],key,groups(f).get(key)?.name??FILTERS[f].of(s).find(x=>keyOf(x)===key),k,i)}
  const top=Object.fromEntries(Object.entries(all).map(([k,m])=>[k,[...m.values()].sort((p,q)=>q.n-p.n||q.time-p.time||compare(p.name,q.name)).slice(0,10)]));
  return{seconds,plays:[...n.values()].reduce((x,y)=>x+y,0),songs:n.size,top,hours}};
HD.panel('stats','Statistics',(body,tools)=>{const span=el('select',null,tools,'right'),box=el('div',null,body);box.id='stats';span.setAttribute('aria-label','How far back');for(const[v,t]of[['7','Last 7 days'],['30','Last 30 days'],['365','Last year'],['all','All time']])el('option',t,span).value=v;
  span.value=setting('span','30');if(!span.value)span.value='30';const paint=()=>{const log=HD.store.get('log',[]),every=span.value==='all',st=HD.stats(every?null:+span.value),open=box.querySelector('details')?.open,y=box.scrollTop;box.replaceChildren();draw(log,every,st);if(open&&box.querySelector('details'))box.querySelector('details').open=true;box.scrollTop=y},draw=(log,every,st)=>{
    const older=allTimes().size>0,redo=()=>paint();if(!log.length&&!Object.keys(plays).length&&!older)return nothing(box).say('bars','Your listening shows up here as you play songs.');if(!st.plays){if(!older)return nothing(box).say('bars','Nothing was played in this time.',...every?[]:[['Show all time',()=>{span.value='all';span.onchange()}]]);el('p',every?'Times and hours are recorded from the next song on.':'Nothing was played in this time.',box,'m');if(!every)el('button','Show all time',box,'btn all').onclick=()=>{span.value='all';span.onchange()};return diary(box,redo)}
    const tiles=el('dl',null,box,'tiles');for(const[t,v]of[['Listened',long(st.seconds)],['Songs played',count(st.plays)],['Different songs',count(st.songs)]]){const d=el('div',null,tiles);el('dt',t,d,'m');el('dd',v,d)}
    if(st.seconds)columns(box,'Time of day',st.hours,{name:hours,said:s=>s<60?many(Math.round(s),'second'):long(s),head:['Hour','Listened'],ends:DAYTIME});
    const lists=el('div',null,box,'tops');for(const[k,t]of[['s','Songs'],['al','Albums'],['a','Singers'],['c','Composers']]){const l=st.top[k];if(!l.length)continue;const d=el('section',null,lists,'top');el('h3',t,d);const ol=el('ol',null,d);
      l.forEach((x,i)=>{const li=el('li',null,ol),b=el('button',x.name,li,'cut');b.hint=k==='s'?'Play from here':'Show the songs';b.onclick=()=>k==='s'?HD.play(l.map(x=>HD.byId.get(x.key)),i):k==='al'?HD.only('al',x.key):HD.setOnly(k,x.key);el('span',many(x.n,'time'),li,'m num')})}
    const counted=Object.values(plays).reduce((n,p)=>n+p[0],0);if(every&&counted>log.length)el('p',log.length?'Times and hours are recorded since '+fullDay(log[0][0])+'. Earlier plays count only in these lists.':'Times and hours are recorded from the next song on. Earlier plays count only in these lists.',box,'m');diary(box,redo)};
  span.onchange=()=>{setSetting('span',span.value);paint()};watchers.push(k=>(k==='log'||k==='plays')&&HD.refresh('stats'));return{paint}});
/* a column for each value. Only the highest one shows its value until the pointer is on another; the table has them all */
const hour=n=>new Date(2020,0,1,n).toLocaleTimeString([],{hour:'numeric'}),hours=n=>hour(n)+' to '+hour(n+1);
function columns(par,title,values,{name,said,head,ends,share=1,pick,on=null}){const most=Math.max(...values),at=values.indexOf(most),f=el('figure',null,par,'hours');
  el('figcaption',title,f);const plot=el('div',null,f,'plot'),tip=el('div','',f,'tip');plot.style.gridTemplateColumns='repeat('+values.length+',1fr)';plot.setAttribute('role','img');plot.setAttribute('aria-label',title+'. The most: '+name(at)+', '+said(most)+'. The table has the rest.');
  values.forEach((s,n)=>{const c=el(pick?'button':'div',null,plot,'hour'),b=el('i',null,c);if(pick){c.dataset.n='y'+n;c.disabled=!s;c.setAttribute('aria-label',name(n)+': '+said(s));c.setAttribute('aria-pressed',n===on);c.onclick=()=>pick(n);c.onfocus=()=>point(n)}b.style.height=s?'max(2px,'+s/most*100+'%)':0;c.onpointerenter=()=>point(n);c.onpointerleave=()=>point(on??at)});if(pick){plot.removeAttribute('role');plot.classList.add('picks_')}
  /* a chart can be made before its window is open, and only then has a width */
  let last=on??at;const point=n=>{last=n;tip.textContent=name(n)+': '+said(values[n]);const p=f.getBoundingClientRect(),q=plot.children[n].getBoundingClientRect(),x=q.left+q.width/2-p.left;tip.style.left=Math.max(0,Math.min(p.width-tip.offsetWidth,x-tip.offsetWidth/2))+'px'};point(last);new ResizeObserver(()=>point(last)).observe(plot);
  const under=el('div',null,f,'m ends');under.style.gridTemplateColumns=share>1||pick?'repeat('+values.length+',1fr)':'repeat('+ends.length+',1fr)';ends.forEach((t,i)=>{const e=el('span',t,under);if(pick)e.style.gridColumn=i*share+1+'/span '+Math.min(share,values.length-i*share)});
  const d=el('details',null,f);el('summary','As a table',d,'m');const t=el('table',null,d),row=(tag,...x)=>{const r=el('tr',null,t);for(const v of x)el(tag,v,r)};row('th',...head);values.forEach((s,n)=>s&&row('td',name(n),said(s)))}
const DAYTIME=[0,6,12,18].map(hour);
