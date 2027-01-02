/* ---- the mix of today ---- songs you like, songs you have not heard for long, and songs by composers you play that you never heard, each with its reason.
   It is made once a day and kept under "daily", {day: [[song, why]]}, so that it stays the same all day and on all devices of a profile. What is often skipped comes less, and what is not to be suggested goes at once */
const MIXLONG=30,MIXLEAST=12;
const makeMix=day=>{const now=HD.now()/1000,by=new Map(),liked=[],old=[],fresh=[];for(const i of allTimes().keys()){const s=HD.byId.get(i);if(s)for(const c of keysOf(s,'c'))by.set(c,(by.get(c)||0)+1)}
  for(const s of HD.songs){if(!s.al||s.al.under||!isSong(s)||!welcome(s))continue;const at=HD.timesOf(s.i),last=at.at(-1)||0,days=(now-last)/86400,likes=fav.has(s.i)||rate[s.i]>=4,c=keysOf(s,'c').reduce((p,c)=>(by.get(c)||0)>(by.get(p)||0)?c:p,'');
    if(rate[s.i]&&rate[s.i]<3)continue;
    if(last&&days>=60)old.push({s,weight:at.length+(likes?4:0),why:'Last heard in '+new Date(last*1000).toLocaleDateString('en-GB',{month:'short',year:'numeric'})});
    else if(likes&&days>=2)liked.push({s,weight:rate[s.i]||4,why:rate[s.i]===5?'You gave it five stars':'You like it'});else if(!last&&by.get(c))fresh.push({s,weight:by.get(c),why:'New to you: '+nameOf('c',c)})}
  if(liked.length+old.length<6)return[];
  const titles=new Set(),albums=new Map(),out=[],take=(l,n)=>{for(const x of l.map(x=>[luck(day+'|'+x.s.i)**(1/(x.weight*chanceOf(x.s))),x]).sort((p,q)=>q[0]-p[0])){if(n<=0)return;const{s}=x[1],k=HD.fold(s.t);if(titles.has(k)||albums.get(s.al)>1)continue;titles.add(k);albums.set(s.al,(albums.get(s.al)||0)+1);out.push(x[1]);n--}};
  take(liked,10);take(old,12);take(fresh,8);for(const l of[old,liked,fresh])take(l,MIXLONG-out.length);if(out.length<MIXLEAST)return[];
  /* the kinds take turns, and the same voice does not come twice in a row where that can be helped */
  const why=new Map(out.map(x=>[x.s,x.why])),order=out.sort((p,q)=>luck(day+'+'+p.s.i)-luck(day+'+'+q.s.i)),done=[];while(order.length){const last=done.at(-1)?.s,other=x=>x.s.al!==last.al,i=last?[x=>other(x)&&!sharedKeys(x.s,last,'a'),other,()=>true].map(f=>order.findIndex(f)).find(i=>i>=0):0;done.push(...order.splice(i,1))}
  return done.map(x=>[x.s.i,why.get(x.s)])};
/* today's songs that are still here: [{s, why}] */
HD.dailyMix=()=>{const day=isoDay(HD.now()),read_=()=>{const l=HD.store.get('daily',{})[day];return Array.isArray(l)?l.map(([i,why])=>({s:HD.byId.get(i),why})).filter(x=>x.s&&!x.s.gone&&welcome(x.s)):[]};let l=read_();
  if(l.length<MIXLEAST&&HD.songs.length){const made=makeMix(day);if(!made.length)return[];HD.store.change('daily',()=>({[day]:made}),{});l=read_()}return l};
HD.playMix=(from=0)=>{const l=HD.dailyMix();if(l.length)lineUp(l.slice(from).map(x=>({...x})),true)};
/* its row on Home */
HD.mixRow=(par,n)=>{const l=HD.dailyMix();if(!l.length)return;const s=el('section',null,par),h=el('header',null,s),c=el('div',null,s,'covers');s.dataset.r='mix';el('h3','Your mix for '+HD.now().toLocaleDateString('en-GB',{weekday:'long'}),h);
  const go=el('button','Play',h,'btn all go_mix');go.hint=many(l.length,'song')+', '+long(sum(l.map(x=>x.s)))+'. Tomorrow there is another one';go.onclick=()=>HD.playMix();action(h,'others','tolist','Save it as a playlist',()=>newList(l.map(x=>x.s)));
  l.slice(0,n).forEach(({s,why},i)=>{const b=albumTile(s.al,c,why,s.t);b.al=s.al;b.hint='Plays the mix from here';b.onclick=()=>HD.playMix(i)})};
