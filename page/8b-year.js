/* ---- a year ---- counted by different songs, since of the time before Oli only the last play of each may be known */
const YEARSONGS=50;
HD.year=y=>{const from=new Date(y,0,1)/1000,spring=new Date(y,3,1)/1000,to=new Date(y+1,0,1)/1000,all=[];for(const[i,l]of allTimes()){const s=HD.byId.get(i);if(s)for(const t of l)if(t>=from&&t<to)all.push([t,s])}
  all.sort((p,q)=>p[0]-q[0]);const list=[...new Set(all.map(x=>x[1]))],months=Array.from({length:12},()=>new Set()),hours=Array.from({length:24},()=>new Set()),days=new Map(),albums=new Map();
  for(const[t,s]of all){const d=new Date(t*1000),k=isoDay(d);months[d.getMonth()].add(s);hours[d.getHours()].add(s);if(!days.has(k))days.set(k,{date:d,songs:new Set()});days.get(k).songs.add(s)}
  for(const s of list)albums.set(s.al,(albums.get(s.al)||0)+1);
  const top=k=>{const n=new Map();for(const s of list)for(const key of keysOf(s,k))n.set(key,(n.get(key)||0)+1);return[...n].map(([key,n])=>({key,name:nameOf(k,key),n})).sort((p,q)=>q.n-p.n||compare(p.name,q.name))};
  const deep=[...albums].filter(([a])=>a.s.length>=4).map(([al,n])=>({al,n,of:al.s.length})).sort((p,q)=>q.n/q.of-p.n/p.of||q.n-p.n)[0],busy=[...days.values()].sort((p,q)=>q.songs.size-p.songs.size)[0];
  /* albums from the start of the year that were not played again, in any pressing */
  const early=new Set(all.filter(x=>x[0]<spring).map(x=>x[1])),back=works().map(([al,same])=>{const ss=same.flatMap(a=>a.s);return{al,n:ss.filter(s=>early.has(s)).length,last:Math.max(0,...ss.map(s=>HD.timesOf(s.i).at(-1)||0))}}).filter(x=>x.n>=2&&x.last<spring&&HD.now()/1000-x.last>=60*86400).sort((p,q)=>q.n-p.n)[0];
  const n=new Map();for(const[t,i]of HD.store.get('log',[]))if(t>=from&&t<to&&HD.byId.has(i))n.set(i,(n.get(i)||0)+1);const often=[...n].filter(x=>x[1]>1).map(([i,n])=>({song:HD.byId.get(i),n})).sort((p,q)=>q.n-p.n);
  return{year:y,songs:list.length,albums:albums.size,seconds:sum(list),composers:top('c'),singers:top('a'),decades:top('dec'),deepest:deep||null,months:months.map(x=>x.size),busiest:busy?{date:busy.date,n:busy.songs.size}:null,hours:hours.map(x=>x.size),
    back:back?.al||null,most:often.length>=20?often:null,lost:window.INFO?.lost?.[y]||0,list}};
/* year -> how many different songs were heard in it */
const yearCounts=()=>{const n=new Map();for(const[i,l]of allTimes())if(HD.byId.has(i))for(const y of new Set(l.map(t=>new Date(t*1000).getFullYear())))n.set(y,(n.get(y)||0)+1);return n};
HD.years=()=>[...yearCounts()].filter(x=>x[1]>=YEARSONGS).map(x=>x[0]).sort((p,q)=>q-p);

/* ---- its window ---- one thing on each page. It says songs, not plays, since that is what is counted */
const songsOf=n=>many(n,'song'),MONTH=n=>new Date(2020,n,1).toLocaleDateString('en-GB',{month:'long'});
const tally=(par,l)=>{const box=el('div',null,par);for(const x of l){const d=el('div',null,box,'tally');el('b',x.name,d,'cut');const t=el('span',null,d,'bar');el('i',null,t).style.width=x.n/l[0].n*100+'%';el('span',count(x.n),d,'num')}};
HD.openYear=y=>{const d=$('year'),box=d.querySelector('.page'),prior=d.querySelector('.prior'),onward=d.querySelector('.onward'),pick=d.querySelector('.years'),Y=HD.year(y),years=HD.years(),pages=[],answers=new Map();let at=0,quiet=0,questions=0;
  d.querySelector('h2').textContent='Your '+y;pick.hidden=years.length<2;pick.replaceChildren();for(const x of years)el('option',x,pick).value=x;pick.value=y;pick.onchange=()=>HD.openYear(+pick.value);
  const h=t=>el('h3',t,box),p=(t,c)=>el('p',t,box,c),big=t=>p(t,'big'),button=(t,f)=>el('button',t,box,'btn').onclick=f,play=(ss,i)=>{d.close();HD.play(ss,i)};
  const film=(al,text)=>{const row=el('div',null,box,'goon');HD.cover(al,0,row);const t=el('div',null,row);el('b',al.t,t);el('div',[al.y,list(al.by)].filter(Boolean).join(' · '),t,'m');el('p',text,t);el('button','Play the album',t,'btn').onclick=()=>play(al.s,0)};
  const note=()=>Object.keys(HEARD).length&&p('Of the time before Oli, only the last play of each song is known, so a song you came back to counts at the later date.','m');
  pages.push(()=>{h(y===HD.now().getFullYear()?'So far this year':'In '+y);big(songsOf(Y.songs));p('from '+many(Y.albums,'album')+'. Each heard once, that is '+long(Y.seconds)+' of music.')});
  /* a question about the first of a list. Those with as many songs as the first are right too, so they are never a wrong choice */
  const quiz=(ask,answer,l)=>{if(!l.length)return;const first=l[0],others=l.slice(1,8).filter(x=>x.n<first.n),asks=others.length>=3,choices=asks?HD.draw([first,...HD.draw(others,3,y+ask)],4,y+ask+'order'):[];if(asks)questions++;
    pages.push(()=>{h(asks?ask:answer);if(asks&&!answers.has(ask)){const row=el('div',null,box,'choices');for(const x of choices)el('button',x.name,row,'btn choice').onclick=()=>{answers.set(ask,x);turn(0);box.focus()};return}
      const said=answers.get(ask);if(said)p(said===first?'Right, it is '+first.name+'.':'Not '+said.name+'. It is '+first.name+'.','said');tally(box,l.slice(0,5));p('Songs you played, each counted once','m')})};
  quiz('Which composer did you play the most songs by?','The composers you played the most songs by',Y.composers);
  quiz('Which singer did you hear in the most songs?','The singers you heard in the most songs',Y.singers);
  quiz('Which decade are most of your songs from?','The decades your songs are from',Y.decades);
  if(Y.deepest)pages.push(()=>{h('The album you went deepest into');film(Y.deepest.al,'You played '+Y.deepest.n+' of its '+songsOf(Y.deepest.of)+'.')});
  if(Y.busiest)pages.push(()=>{columns(box,'Month by month',Y.months,{name:MONTH,said:songsOf,head:['Month','Songs'],ends:[0,3,6,9].map(MONTH)});p('Your busiest day was '+Y.busiest.date.toLocaleDateString('en-GB',{day:'numeric',month:'long'})+', with '+songsOf(Y.busiest.n)+'.');note()},
    ()=>{columns(box,'The time of day you listen',Y.hours,{name:hours,said:songsOf,head:['Hour','Songs'],ends:DAYTIME});note()});
  if(Y.back)pages.push(()=>{h('Time to go back?');film(Y.back,'You played it at the start of the year, and not since.')});
  if(Y.most)pages.push(()=>{h('The songs you played the most in Oli');const ol=el('ol',null,box);for(const x of Y.most.slice(0,5)){const li=el('li',null,ol);el('b',x.song.t,li);el('span',' '+many(x.n,'time'),li,'m')}});
  pages.push(()=>{h('That was your '+y);if(questions){big([...answers].filter(([ask,x])=>x.right).length+' of '+questions);p('right in the quiz')}
    button('Play my year',()=>{setMode('');play(Y.list,0)});if(Y.lost)p(songsOf(Y.lost)+' you played before Oli '+(Y.lost===1?'is':'are')+' not in this library, or could not be matched.','m')});
  for(const l of[Y.composers,Y.singers,Y.decades])if(l[0])l[0].right=true;
  const turn=n=>{const to=at+n;if(to<0||to>=pages.length)return;at=to;box.replaceChildren();box.style.setProperty('--from',n<0?'-24px':'24px');box.scrollTop=d.scrollTop=0;prior.hidden=!at;onward.hidden=at===pages.length-1;d.querySelector('.count').textContent=at+1+' of '+pages.length;pages[at]();
    if(d.open&&(!document.activeElement||document.activeElement===document.body||document.activeElement.hidden))box.focus()};
  prior.onclick=()=>turn(-1);onward.onclick=()=>turn(1);
  box.onclick=e=>{if(!e.target.closest('button,details')&&!box.querySelector('.choice'))turn(1)};
  d.onkeydown=e=>{if(e.target===pick||e.altKey||e.ctrlKey||e.metaKey)return;const n={ArrowRight:1,ArrowLeft:-1,PageDown:1,PageUp:-1}[e.key];if(n){e.preventDefault();turn(n)}};
  /* one page for each turn of the wheel, however many steps it has. A page that is too long scrolls first */
  d.onwheel=e=>{if(e.ctrlKey||!e.deltaY)return;const down=e.deltaY>0,more=down?d.scrollTop+d.clientHeight<d.scrollHeight-1:d.scrollTop>0;if(more){quiet=e.timeStamp;return}e.preventDefault();if(e.timeStamp-quiet>250)turn(down?1:-1);quiet=e.timeStamp};
  d.onclose=()=>{const on=document.activeElement;if(!on||on===document.body||d.contains(on))document.querySelector('#home .year button')?.focus()};
  if(!d.open)d.showModal();turn(0);box.focus()};
/* on Home: a card in December, and in January for the year before. Otherwise one line */
HD.paintYear=par=>{const now=HD.now(),m=now.getMonth(),years=HD.years(),y=m===0?now.getFullYear()-1:now.getFullYear(),card=(m===11||m===0)&&years.includes(y);if(!years.length)return;const s=el('section',null,par,'year');s.dataset.r='year';
  if(!card){el('button','Look back at your '+years[0],s,'btn').onclick=()=>HD.openYear(years[0]);return}
  el('h3','Your '+y,el('header',null,s));const d=el('div',null,s,'goon');el('div',songsOf(yearCounts().get(y))+(m===11?' so far':'')+'. How well do you know your year?',d);el('button','Open',d,'btn').onclick=()=>HD.openYear(y)};
