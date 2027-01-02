/* ---- when songs were played ---- here, and before Oli as far as that is known */
HD.now=()=>new Date();
let HEARD=window.INFO?.heard||{};let known_=null;watchers.push(k=>{if(k==='plays'||k==='log')known_=null});HD.onLibrary(()=>{HEARD=window.INFO?.heard||{};known_=null});logs.arrived.push(()=>{known_=null;HD.refresh('stats','home')});
/* id -> times in seconds, first to last. Two notes within 10 minutes are one play */
const allTimes=()=>known_??=(()=>{const m=new Map(),add=(i,t)=>{const l=m.get(i);l?l.push(t):m.set(i,[t])};
  for(const i in HEARD)for(const t of HEARD[i])add(i,t);for(const[t,i]of HD.store.get('log',[]))add(i,t);for(const i in plays)if(plays[i][1])add(i,plays[i][1]);
  for(const[i,l]of m){l.sort((p,q)=>p-q);m.set(i,l.filter((t,n)=>!n||t-l[n-1]>600))}return m})();
HD.timesOf=i=>allTimes().get(i)||[];

/* ---- what Home suggests ---- */
/* the film that more than half of an album's songs are surely from */
const filmIn=a=>{const n=new Map();for(const s of a.s)if(s.sure&&s.film)n.set(s.film,(n.get(s.film)||0)+1);for(const[f,k]of n)if(k*2>a.s.length)return f};
/* pressings and copies of one film count as one: [the one with most songs, every one of them]. They have the same film, or the same title and year */
const works=()=>groupCache.works??=(()=>{const m=new Map();for(const a of HD.albums)if(!a.under){const keys=[filmIn(a),HD.fold(a.t)+'|'+(a.y||'').slice(0,4)].filter(Boolean),[l=[],other]=new Set(keys.map(k=>m.get(k)).filter(Boolean));l.push(a);
      if(other){l.push(...other);for(const[k,x]of m)if(x===other)m.set(k,l)}for(const k of keys)m.set(k,l)}
  return[...new Set(m.values())].map(l=>[l.reduce((p,q)=>q.s.length>p.s.length?q:p),l])})();
/* albums of 4 songs or more, each in the pressing you know best: when one was last played, how many of its songs were, and how much it is liked */
const lookBack=()=>works().filter(([al])=>al.s.length>=4).map(([al,all])=>{const had=new Set();let last=0,liked=0,most=0;
  for(const a of all){let n=0;for(const s of a.s){const t=HD.timesOf(s.i).at(-1);if(t){n++;had.add(HD.fold(s.t));last=Math.max(last,t)}liked+=(fav.has(s.i)?2:0)+Math.max(0,(rate[s.i]||0)-3)}if(n>most&&a.s.length>=4){most=n;al=a}}return{al,last,had:had.size,liked}});
HD.neglected=()=>{const now=HD.now()/1000;return lookBack().filter(x=>x.last&&(x.had>=3||x.liked)&&welcomeAl(x.al)).map(x=>({...x,days:Math.floor((now-x.last)/86400)})).filter(x=>x.days>=60).map(x=>({...x,weight:chanceOfAl(x.al)}))
  .sort((p,q)=>(q.had+q.liked)*q.days*q.weight-(p.had+p.liked)*p.days*p.weight).slice(0,40).map(({al,days,weight})=>({al,days,weight}))};
/* the composers you play most come up more often */
HD.neverPlayed=()=>{const n=new Map();for(const i of allTimes().keys()){const s=HD.byId.get(i);if(s)for(const c of keysOf(s,'c'))n.set(c,(n.get(c)||0)+1)}
  return lookBack().filter(x=>!x.last&&welcomeAl(x.al)).map(({al})=>{const by=new Map();for(const s of al.s)for(const c of keysOf(s,'c'))by.set(c,(by.get(c)||0)+1);
    return{al,weight:(1+Math.max(0,...[...by].filter(([,k])=>k*2>=al.s.length).map(([c])=>n.get(c)||0)))*chanceOfAl(al)}})};
const isoDay=d=>d.getFullYear()+'-'+pad(d.getMonth()+1)+'-'+pad(d.getDate());
/* films with an exact date and a sure match, each with the album that has most of its songs */
const dated=()=>groupCache.dated??=(()=>{const m=new Map();for(const s of HD.songs)if(s.sure&&s.film?.r&&!s.al.under){const f=s.film,k=f.t+'|'+f.r,x=m.get(k)||{title:f.t,on:f.r,albums:new Map()};x.albums.set(s.al,(x.albums.get(s.al)||0)+1);m.set(k,x)}
  return[...m.values()].map(x=>({title:x.title,on:x.on,al:[...x.albums].sort((p,q)=>q[1]-p[1])[0][0],albums:[...x.albums.keys()]}))})();
/* today, or else the nearest day within a week that has a film */
HD.onThisDay=()=>{const now=HD.now(),today=isoDay(now),known=a=>a.s.some(s=>rate[s.i]||HD.timesOf(s.i).length);
  for(const n of[0,...[1,2,3,4,5,6,7].flatMap(n=>[n,-n])]){const d=new Date(now.getFullYear(),now.getMonth(),now.getDate()+n),y=d.getFullYear(),days=[isoDay(d).slice(5)];
    if(days[0]==='02-28'&&new Date(y,1,29).getMonth()!==1)days.push('02-29');
    const films=dated().filter(x=>days.includes(x.on.slice(5))&&x.on<=today&&welcomeAl(x.al)).map(x=>({al:x.al,title:x.title,years:y-x.on.slice(0,4),on:x.on,known:x.albums.some(known)}));
    if(films.length)return{date:d,films:films.sort((p,q)=>q.known-p.known||compare(q.on,p.on)).map(({al,title,years})=>({al,title,years}))}}
  return{date:now,films:[]}};
/* films of the days around this one, the nearest first: [the days from here, album, title, years, date] */
HD.nearThisDay=()=>{const now=HD.now(),here=HD.onThisDay(),had=new Set(here.films.map(f=>f.al)),out=[];for(const x of dated()){if(had.has(x.al)||!welcomeAl(x.al))continue;const[,m,d]=x.on.split('-').map(Number);let best=null;for(const y of[now.getFullYear()-1,now.getFullYear(),now.getFullYear()+1]){const at=new Date(y,m-1,d),n=Math.round((at-new Date(here.date.getFullYear(),here.date.getMonth(),here.date.getDate()))/864e5);if(!best||Math.abs(n)<Math.abs(best.n))best={n,at,y}}
    if(best.n&&Math.abs(best.n)<8&&best.y>=+x.on.slice(0,4))out.push({n:best.n,al:x.al,title:x.title,years:best.y-x.on.slice(0,4),date:best.at,known:x.albums.some(a=>a.s.some(s=>rate[s.i]||HD.timesOf(s.i).length))})}
  return out.sort((p,q)=>Math.abs(p.n)-Math.abs(q.n)||q.known-p.known||q.years-p.years)};
/* the albums that were played last, the last one first, and of one film only the pressing that was played last. After 60 days they are among those not played for a long time */
const justPlayed=()=>{const from=HD.now()/1000-60*86400,m=new Map();for(const[i,l]of allTimes()){const t=l.at(-1),al=HD.byId.get(i)?.al;if(al&&t>from&&!(m.get(al)>=t))m.set(al,t)}
  const film=new Map(works().flatMap(([,all])=>all.map(a=>[a,all]))),had=new Set();return[...m].sort((p,q)=>q[1]-p[1]).map(x=>x[0]).filter(a=>{const k=film.get(a)||a;return!had.has(k)&&had.add(k)})};
/* albums that came in the last month, the newest first. Not when it is most of the library, as after the first build */
const lately=()=>{const from=HD.now()/1000-30*86400,l=HD.albums.filter(a=>!a.under&&a.m>from);return l.length*4>HD.albums.length?[]:l.sort((p,q)=>q.m-p.m||byName(p,q))};
/* some of the items, by chance, but the same ones for the same seed. Each has its own luck, so that one that goes leaves the others alone */
const luck=t=>{let h=2166136261;for(const c of t)h=Math.imul(h^c.codePointAt(),16777619);h=h+0x6d2b79f5|0;h=Math.imul(h^h>>>15,1|h);h=h+Math.imul(h^h>>>7,61|h)^h;return((h^h>>>14)>>>0)/4294967296};
HD.draw=(items,n,seed)=>items.map((x,i)=>[luck(seed+'|'+(x.al?.p??i))**(1/(x.weight||1)),x]).sort((p,q)=>q[0]-p[0]).slice(0,n).map(x=>x[1]);

/* ---- your week ---- how long you listened on each of the last seven days, from the log. The last one is today: [the day, seconds] */
HD.week=()=>{const now=HD.now(),days=Array.from({length:7},(_,n)=>[new Date(now.getFullYear(),now.getMonth(),now.getDate()-6+n),0]),at=new Map(days.map(d=>[isoDay(d[0]),d])),from=days[0][0]/1000,log=HD.store.get('log',[]);
  for(let i=log.length-1;i>=0&&log[i][0]>=from-86400;i--){const d=at.get(isoDay(new Date(log[i][0]*1000)));if(d)d[1]+=log[i][2]}return days};
const paintWeek=par=>{const days=HD.week(),all=days.reduce((n,d)=>n+d[1],0);if(all<60)return;const most=Math.max(...days.map(d=>d[1])),word=d=>d.toLocaleDateString('en-GB',{weekday:'long'}),s=el('section',null,par),h=el('header',null,s),best=days.find(d=>d[1]===most)[0];s.dataset.r='week';el('h3','Your week',h);
  const b=el('button',null,s,'week');b.onclick=()=>need('stats');b.hint='Opens your statistics';el('span',long(all)+(days.filter(d=>d[1]).length>1?', the most '+(best===days[6][0]?'today':'on '+word(best)):''),b,'m');const plot=el('span',null,b,'wplot');plot.setAttribute('role','img');plot.setAttribute('aria-label',days.filter(d=>d[1]).map(d=>word(d[0])+' '+long(d[1])).join(', '));
  days.forEach(([d,n],i)=>{const c=el('span',null,plot),bar=el('i',null,c);bar.style.height=n?'max(3px,calc((100% - 24px)*'+n/most+'))':0;el('span',i===6?'Today':d.toLocaleDateString('en-GB',{weekday:'short'}),c,'m s');c.tip=word(d)+': '+(n?long(n):'nothing')})};

/* ---- the Home panel ---- */
HD.panel('home','Home',body=>{const box=el('div',null,body),goOn=el('section',null,box),begin=el('section',null,box),rest=el('div',null,box),back_=el('section',null,box),turn={};let day='',allFilms=false,timer;box.id='home';back_.dataset.r='back';goOn.dataset.r='continue';begin.dataset.r='start';el('h3','Start something',el('header',null,begin));el('h3','Jump back in',el('header',null,goOn));const left_=el('div',null,goOn,'goon'),jumps=el('div',null,goOn,'covers');const ways=el('div',null,begin,'ways'),all_=el('button','Shuffle everything',ways,'btn go');all_.onclick=()=>HD.shuffleAll();all_.hint='Without dialogues, karaoke, themes, instrumentals and what is shorter than 100 seconds';for(const[t,f]of[['Journey',()=>HD.openJourney()],['Pick a DJ',()=>HD.openDJs()],['Surprise me',()=>HD.surprise()],['Guess the song',()=>HD.game()],['Calm or lively',()=>HD.openMood()]])el('button',t,ways,'btn').onclick=f;
  /* one click opens the songs in another tab, so it waits for a second one */
  const tile=(al,par,second,name)=>{let wait;const open=()=>HD.only('al',al.p),b=albumTile(al,par,second,name);b.al=al;b.onclick=e=>{clearTimeout(wait);if(e.detail===2)HD.play(al.s,0);else if(e.detail)wait=setTimeout(()=>{open();late(al)},260);else open()}};
  /* a slow second click still plays the album, not what is under the mouse by now */
  const late=al=>{const f=e=>{if(e.detail!==2)return;e.stopImmediatePropagation();e.preventDefault();if(e.type==='click')HD.play(al.s,0)};for(const t of['click','dblclick']){addEventListener(t,f,true);setTimeout(()=>removeEventListener(t,f,true),400)}};
  const row=(key,title,tiles)=>{const s=el('section',null,rest),h=el('header',null,s);s.dataset.r=key;el('h3',title,h);const c=el('div',null,s,'covers');for(const x of tiles)tile(x[0],c,...x.slice(1));return h};
  const some=(key,title,items,second)=>{if(!items.length)return;const n=across(),from=(turn[key]||0)*n%items.length,all=HD.draw(items,items.length,day+key),h=row(key,title,[...all,...all].slice(from,from+Math.min(n,items.length)).map(x=>[x.al,second(x)]));
    if(items.length>n)action(h,'others','shuf','Show others',()=>{turn[key]=(turn[key]||0)+1;paint()})};
  /* as many covers as fit in one row, and not fewer than six */
  const room=()=>{const c=getComputedStyle(box);return box.clientWidth-parseFloat(c.paddingLeft)-parseFloat(c.paddingRight)},row_=half=>Math.max(1,Math.floor(((half&&two()?(room()-WAY)/2:room())+14)/(pane_.hsize+14))),wide=()=>Math.max(6,row_());let fits='';const across=()=>{fits=wide()+'|'+row_(true)+two();return wide()};new ResizeObserver(()=>{if(box.clientWidth&&fits&&wide()+'|'+row_(true)+two()!==fits)paint()}).observe(box);
  /* in a wide panel the short parts stand in two columns, and the rows of covers go across both. Parts that follow each other fill the left column first and then the right one, as they are read and as the Tab key goes */
  const WAY=32,HALF=['continue','start','day','week'],two=()=>!narrow.matches&&room()>=960;
  /* a week that would have a line for itself goes up, beside what was played last */
  const besideStart=(keys,has)=>{const l=keys.filter(has),i=l.indexOf('week'),half=k=>HALF.includes(k);if(!two()||i<0||!l.includes('start')||half(l[i-1])||half(l[i+1]))return l;l.splice(i,1);l.splice(l.indexOf('start')+1,0,'week');return l};
  const place_=()=>{const on=two();box.classList.toggle('halves',on);const all=[goOn,...rest.children,back_];for(const s of all)s.style.gridArea='';if(!on)return;let line=1,run=[];const lay=()=>{const left=Math.ceil(run.length/2);/* covers at the left, and what is low beside them */if(run.length===3&&run[0]===goOn)run.forEach((s,i)=>s.style.gridArea=i?line+i-1+'/2':line+'/1/span 2');else run.forEach((s,i)=>s.style.gridArea=run.length<2?line+'/1/auto/-1':i<left?line+i+'/1':line+i-left+'/2');line+=left;run=[]};
    for(const s of all){if(s.hidden)continue;if(HALF.includes(s.dataset.r))run.push(s);else{lay();s.style.gridArea=line+++'/1/auto/-1'}}lay()};
  let begun=false;const isLeft=()=>!begun&&cur&&!cur.gone,paintGoOn=()=>{begun||=want;left_.hidden=!isLeft();const gone_=goOn.hidden;goOn.hidden=left_.hidden&&!jumps.children.length;if(gone_!==goOn.hidden)place_();left_.replaceChildren();if(left_.hidden)return;const a=A[live],d=left_;HD.cover(cur.al,64,d);const t=el('div',null,d);
    el('b',cur.t,t,'cut');el('div',list(cur.a),t,'m cut');el('div',fmt(a.readyState?a.currentTime:a.at||0)+' of '+fmt(cur.d),t,'m');el('button','Play',d,'btn go').onclick=()=>HD.toggle()};
  /* it stays as it is while songs play, or the covers would move. On a phone the row can be pushed to the side */
  let lately_=null,keeps=false;const paintJumps=()=>{if(!keeps||!lately_)lately_=justPlayed();const als=lately_.filter(a=>!isLeft()||a!==cur.al).slice(0,phone.matches?10:row_(true));if(als.length===jumps.children.length&&als.every((a,i)=>jumps.children[i].al===a))return;jumps.replaceChildren();for(const a of als)tile(a,jumps,[a.y?.slice(0,4),list(a.by)].filter(Boolean).join(' · '))};
  /* a browser that was emptied has nothing of yours. The copy can bring it back */
  const paintBack=()=>{back_.replaceChildren();back_.hidden=!HD.empty()||setting('fresh',false);if(back_.hidden)return;el('h3','Were you here before?',el('header',null,back_));el('p','Nothing of yours is saved in this browser. If you have a copy of your favourites, playlists and plays, Oli can bring them back.',back_,'m');const r=el('div',null,back_,'ways');el('button','Bring back a copy…',r,'btn go').onclick=HD.bringBack;el('button','No, I am new here',r,'btn').onclick=()=>{setSetting('fresh',true);paintBack();place_()}};
  const paint=()=>{box.style.setProperty('--hs',pane_.hsize+'px');const y=box.scrollTop,way=begin.contains(document.activeElement)?document.activeElement:null,on=!way&&rest.contains(document.activeElement)?document.activeElement:null,part=on?.closest('section'),nth=part?[...part.querySelectorAll('.al')].indexOf(on):-1,now=HD.now(),{date,films}=HD.onThisDay();if(day!==isoDay(now)){day=isoDay(now);allFilms=false;for(const k in turn)delete turn[k]}rest.replaceChildren();const n=across();all_.hidden=!HD.songs.length;paintJumps();paintGoOn();paintBack();
    const said=date.toLocaleDateString('en-GB',{day:'numeric',month:'long'});
    if(films.length){const few=two()?2*row_(true):Math.max(8,n),line_=two()?row_(true):Math.min(8,n),near=films.length<line_?HD.nearThisDay().slice(0,line_-films.length):[],h=row('day',(isoDay(date)===day?'On this day, ':'On ')+said+(near.length?', and around it':''),[...(allFilms?films:films.slice(0,few)).map(({al,title,years})=>[al,date.getFullYear()-years+', '+(years?many(years,'year')+' ago':'this year'),title]),...near.map(x=>[x.al,x.date.toLocaleDateString('en-GB',{day:'numeric',month:'short'})+' '+(x.date.getFullYear()-x.years),x.title])]);if(films.length>few&&!allFilms)el('button','Show all '+films.length,h,'btn all').onclick=()=>{allFilms=true;paint()}}
    HD.mixRow(rest,n);paintWeek(rest);const added=lately();if(added.length)row('added','New since '+dayName(new Date(Math.min(...added.map(a=>a.m))*1000)),added.slice(0,n).map(a=>[a,many(a.s.length,'song')]));
    some('old','Not played for a long time',HD.neglected(),x=>many(Math.round(x.days/30.44),'month'));
    some('new','Never played',HD.neverPlayed(),x=>[x.al.y,list(x.al.by)].filter(Boolean).join(' · '));
    HD.paintYear?.(rest);HD.paintPins(rest,n,tile);const none_=!rest.children.length,made_=new Map([...rest.children].map(x=>[x.dataset.r,x]));made_.set('start',begin);rest.replaceChildren(...besideStart(paneParts('hrows'),k=>made_.has(k)).map(k=>made_.get(k)));way?.focus({preventScroll:true});if(none_)el('p','Nothing to suggest yet. Albums of 4 songs or more show up here.',rest,'m');place_();box.scrollTop=y;
    if(on){const s=[...rest.children].find(s=>s.dataset.r===part.dataset.r),all=[...s?.querySelectorAll('.al')||[]];(nth<0?s?.querySelector('button:not(.al)')||all[0]:all.find(b=>b.al===on.al)||all[Math.min(nth,all.length-1)]||box.querySelector('.al'))?.focus({preventScroll:true})}};
  box.onkeydown=e=>{const all=[...box.querySelectorAll('.al')],i=all.indexOf(document.activeElement);if(i<0||e.altKey||e.ctrlKey||!e.key.startsWith('Arrow'))return;e.preventDefault();e.stopPropagation();
    const r=all[i].getBoundingClientRect(),down=e.key==='ArrowDown',near=()=>all.map(b=>[b,b.getBoundingClientRect()]).filter(([,q])=>down?q.top>=r.bottom:q.bottom<=r.top).sort(([,p],[,q])=>(down?p.top-q.top:q.top-p.top)||Math.abs(p.left-r.left)-Math.abs(q.left-r.left))[0]?.[0];
    (e.key==='ArrowLeft'?all[i-1]:e.key==='ArrowRight'?all[i+1]:near())?.focus()};
  const midnight=()=>{clearTimeout(timer);const d=HD.now();timer=setTimeout(()=>{HD.refresh('home');midnight()},new Date(d.getFullYear(),d.getMonth(),d.getDate()+1,0,0,1)-d)};midnight();
  document.addEventListener('visibilitychange',()=>{if(!document.hidden&&isoDay(HD.now())!==day)HD.refresh('home')});
  for(const k of['state','song'])HD.on(k,()=>{if(HD.ui.shown('home'))paintGoOn()});watchers.push(k=>{if(['plays','fav','rate'].includes(k)){keeps=true;HD.refresh('home');keeps=false}else if(!back_.hidden){paintBack();place_()}});
  /* a song that ends adds to the week */
  watchers.push(k=>{if(k==='log'&&HD.ui.shown('home')){const old=rest.querySelector('[data-r=week]'),had=old?.contains(document.activeElement);if(!old||paneParts('hrows').includes('week')){const n=el('div');paintWeek(n);if(old&&n.firstChild){n.firstChild.style.gridArea=old.style.gridArea;old.replaceWith(n.firstChild);if(had)rest.querySelector('.week').focus({preventScroll:true})}}}});return{paint}});
