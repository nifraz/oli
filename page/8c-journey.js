/* ---- what journeys and DJs choose from ---- */
/* songs, by what they share. Not the short ones, dialogues, themes, background music and karaoke, nor what is set aside in folders with _ */
const choice=()=>groupCache.choice??=(()=>{const all=HD.songs.filter(s=>!s.al.under&&!(s.d<100)&&!LEFTOUT.test(s.t)&&!LEFTOUT.test(s.al.t)),by={a:new Map(),c:new Map(),l:new Map(),y:new Map()};
  for(const s of all)for(const k in by)for(const x of k==='y'?[yearOf(s)]:keysOf(s,k))if(x&&x!=='chorus')by[k].has(x)?by[k].get(x).push(s):by[k].set(x,[s]);return{all,by}})();
const yearOf=s=>+(s.al.y||'').slice(0,4)||0,titleOf=s=>s.ft_??=HD.fold(s.t),speaks=ss=>{const has=new Set(ss.flatMap(s=>keysOf(s,'lang')));return s=>keysOf(s,'lang').some(x=>has.has(x))};
/* the first thing of one kind that two songs share */
const shared=(p,q,k)=>{const other=keysOf(p,k);return keysOf(q,k).find(x=>x!=='chorus'&&other.includes(x))};
const LINKS={a:'Same singer',c:'Same composer',l:'Same lyricist'},toYear=(p,q)=>{const from=yearOf(p),to=yearOf(q);return to&&to!==from?(to<from?'Back to ':'On to ')+to:''};
const link=(p,q)=>{for(const k in LINKS){const key=shared(p,q,k);if(key)return LINKS[k]+': '+nameOf(k,key)}return toYear(p,q)};

/* ---- a journey from one song to another ---- each step fits both ends, by how near they are, then the step before it. The years go one way. The same seed gives the same journey */
HD.journey=(from,to,count=20,seed='')=>{const a=yearOf(from)||yearOf(to),b=yearOf(to)||a,way=b<a?-1:1,flat=Math.abs(b-a)<5,ok=speaks([from,to]),titles=new Set([titleOf(from),titleOf(to)]),albums=new Map(),out=[{s:from,why:''}],years=new Map();
  const tookFrom=al=>albums.set(al,(albums.get(al)||0)+1);tookFrom(from.al);tookFrom(to.al);
  for(const s of choice().all)if(ok(s)){const y=a?yearOf(s):0;if(a&&!y)continue;if(flat?a&&(y<Math.min(a,b)-3||y>Math.max(a,b)+3):(y-a)*way<0||(b-y)*way<0)continue;years.has(y)||years.set(y,[]);years.get(y).push([s,HD.likeness(from,s),HD.likeness(to,s)])}
  let last=from,at=flat?0:a;for(let i=1;i<count-1;i++){const t=i/(count-1),want=a+(b-a)*t;let near=[];
    /* the years around the one wanted, and more of them only when those have nothing left */
    for(let gap=3;!near.length&&gap<200;gap*=3)for(const roomy of[2,1/0]){for(const[y,l]of years)if((flat||(y-at)*way>=0)&&Math.abs(y-want)<=gap)for(const[s,p,q]of l)if(!titles.has(titleOf(s))&&(albums.get(s.al)||0)<roomy)near.push([(1-t)*p+t*q-.6*Math.abs(y-want)+(fav.has(s.i)?.5:0),s]);if(near.length)break}
    if(!near.length)break;near.sort((p,q)=>q[0]-p[0]);let best=null,most=-1/0;for(const[n,s]of near.slice(0,120)){const x=n+.7*HD.likeness(last,s)+3*luck(seed+'|'+s.i);if(x>most){most=x;best=s}}
    out.push({s:best,why:link(last,best)});titles.add(titleOf(best));tookFrom(best.al);last=best;if(!flat)at=yearOf(best)}
  out.push({s:to,why:link(last,to)});return out};

/* plays these from the first one. That one goes on without a break if it is what plays now */
function lineUp(es,once){setAside();sendHome();setMode('');if(once)HD.setRepeat('');if(es[0].s===cur&&!broken(A[live])){const e=queue[pos];e.why='';base=[e,...es.slice(1)];queue=[...base];pos=0;changed();if(!sounding())HD.toggle()}else{base=es;queue=[...es];failed=0;way=1;load(0,true)}}
/* a reason speaks of the song before it, so it goes when that is another song */
const because=(e,before)=>({...e,after:before?.i}),whyOf=i=>{const e=queue[i];return e?.why&&(e.after===undefined||queue[i-1]?.s.i===e.after)?e.why:''};HD.reasons=()=>queue.map((_,i)=>whyOf(i));

/* the best songs for what is typed: first the titles that begin with it, then the other titles, then films and singers */
const findSongs=typed=>{const t=HD.fold(typed),words=t.split(' ').filter(Boolean),had=new Set();if(!words.length)return[];
  return HD.songs.filter(s=>!s.al.under&&words.every(w=>s.x_.includes(' '+w))).map(s=>{const x=titleOf(s);return[x===t?0:x.startsWith(t)?1:words.every(w=>(' '+x).includes(' '+w))?2:3,s]}).sort((p,q)=>p[0]-q[0]||(rate[q[1].i]||0)-(rate[p[1].i]||0)||p[1].r_-q[1].r_)
    .map(x=>x[1]).filter(s=>{const k=titleOf(s)+'|'+HD.fold(s.al.t);return!had.has(k)&&had.add(k)}).slice(0,8)};
HD.openJourney=start=>{const d=$('journey'),q=c=>d.querySelector(c),[fromBox,to,found,steps,many_]=['.from','.to','.found','.steps','.many'].map(q);let from=start||(cur&&!cur.gone&&cur.al?cur:null),goal=null,turn=Math.random(),way=[];
  const place=s=>[s.al.t,s.al.y].filter(Boolean).join(', ');
  const look=(box,choose)=>{found.replaceChildren();const l=findSongs(box.value),typed=HD.fold(box.value);if(!l.length&&typed)found.textContent='No song has these words.';for(const s of l){const b=el('button',null,found);HD.cover(s.al,30,b);const t=el('span',null,b,'cut');el('b',s.t,t);el('span',' '+place(s),t,'m');b.onclick=()=>choose(s)}};
  const paintFrom=()=>{fromBox.replaceChildren();if(from){el('b',from.t,el('span',null,fromBox,'cut')).after(' '+place(from));el('button','Change',fromBox,'btn').onclick=()=>{from=null;walk();paintFrom();fromBox.querySelector('input').focus()};return}
    const box=el('input',null,fromBox);box.type='search';box.placeholder='A song, film or singer';box.setAttribute('aria-label','From');box.oninput=()=>look(box,s=>{from=s;found.replaceChildren();paintFrom();walk();goal||to.focus()})};
  const walk=()=>{way=from&&goal?HD.journey(from,goal,+many_.value,String(turn)):[];steps.replaceChildren();way.forEach(({s,why})=>{const li=el('li',null,steps,'step');el('span',s.al.y,li,'m num');HD.cover(s.al,34,li);const t=el('div',null,li);el('b',s.t,t,'cut').title=s.t;el('div',[s.al.t,why].filter(Boolean).join(' · '),t,'m s cut')});
    for(const c of['.other','.keep','.go'])q(c).hidden=!way.length;q('.hint').hidden=!!way.length};
  to.value='';found.replaceChildren();paintFrom();walk();
  to.oninput=()=>{goal=null;walk();look(to,s=>{if(s===from)return HD.say('A journey needs another song to go to.');goal=s;to.value=s.t;found.replaceChildren();walk();q('.go').focus()})};many_.onchange=walk;
  q('.other').onclick=()=>{turn=Math.random();walk()};q('.keep').onclick=()=>{const name=free(from.t+' to '+goal.t,HD.store.get('lists',[]));HD.addToList(name,way.map(x=>x.s));HD.say('Made the playlist '+name+'.')};
  q('.go').onclick=()=>{lineUp(way.map((x,i)=>because(x,way[i-1]?.s)),true);d.close();HD.say('A journey from '+from.t+' to '+goal.t+'.')};
  d.showModal();d.scrollTop=0;(from?to:fromBox.querySelector('input')).focus()};
