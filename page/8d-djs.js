/* ---- the DJs ---- each has one idea and says why it picked a song. next(last song, what the DJ remembers, a test for songs that may be used) gives {s, why}, or nothing when it has no more */
const some_=(ss,weight=()=>1)=>{let best,most=-1;for(const s of ss){const x=Math.random()**(1/(weight(s)*(1+(fav.has(s.i)?2:0)+Math.max(0,(rate[s.i]||0)-3))));if(x>most){most=x;best=s}}return best};
const elsewhere=(ss,last)=>{const l=ss.filter(s=>s.al!==last.al);return l.length?l:ss};
const DJS=HD.DJS={
  biographer:{name:'The Biographer',about:'One composer, from the first years to the last.',next(last,m,ok){const{by}=choice(),told=m.told??=[];m.who??=keysOf(last,'c')[0];
    for(let tries=0;tries<2;tries++){for(;;){const mine=(by.c.get(m.who)||[]).filter(s=>yearOf(s)>=(m.year||1)&&!(yearOf(s)===m.year&&m.n>=2)&&ok(s)),y=mine.reduce((y,s)=>Math.min(y,yearOf(s)),1/0),s=some_(mine.filter(s=>yearOf(s)===y));
        if(s){m.n=y===m.year?m.n+1:1;m.year=y;return{s,why:nameOf('c',m.who)+', '+y,alone:true}}
        if(m.who)told.push(m.who);const left=choice().all.filter(s=>yearOf(s)&&keysOf(s,'c').length&&!keysOf(s,'c').some(x=>told.includes(x))&&ok(s)),one=some_(left);m.year=m.n=0;m.who=one&&keysOf(one,'c')[0];if(!m.who)break}
      told.length=0;m.who=keysOf(last,'c')[0]}}},
  matchmaker:{name:'The Matchmaker',about:'The same singer again, but with another composer.',next(last,m,ok){const{by,all}=choice(),new_=s=>keysOf(s,'c').length&&!shared(last,s,'c')&&ok(s),singers=mixed(keysOf(last,'a').filter(x=>x!=='chorus')).sort((p,q)=>(p===m.who)-(q===m.who));
    for(const who of singers){const s=some_((by.a.get(who)||[]).filter(new_),s=>keysOf(s,'a').length>1?3:1);if(s){m.who=who;return{s,why:nameOf('a',who)+' again, now with '+s.c[0]}}}
    const s=some_(all.filter(s=>s.a.length&&new_(s)));return s&&{s,why:'Now '+s.a[0]+', with '+s.c[0],alone:true}}},
  traveller:{name:'The Time Traveller',about:'One song from each year. After the last year it starts again at the first.',next(last,m,ok){const{by}=choice(),years=[...by.y.keys()].sort((p,q)=>p-q),now=yearOf(last);
    for(const y of[...years.filter(y=>y>now),...years.filter(y=>y<now)]){const s=some_(by.y.get(y).filter(ok));if(s)return{s,why:toYear(last,s)}}}},
  archaeologist:{name:'The Archaeologist',about:'Songs you never played, by the composers you play the most.',next(last,m,ok){const{by,all}=choice(),n=new Map(),fresh=s=>!plays[s.i]&&!HD.timesOf(s.i).length&&ok(s);for(const i of allTimes().keys()){const s=HD.byId.get(i);if(s)for(const c of keysOf(s,'c'))n.set(c,(n.get(c)||0)+1)}
    const names=[...n].map(([c,k])=>[Math.random()**(1/k),c]).sort((p,q)=>q[0]-p[0]);for(const[,c]of names){const s=some_(elsewhere((by.c.get(c)||[]).filter(fresh),last));if(s)return{s,why:'Never played, by '+nameOf('c',c),alone:true}}
    const s=some_(all.filter(fresh));return s&&{s,why:'Never played'+(s.c[0]?', by '+s.c[0]:''),alone:true}}},
  chain:{name:'The Chain',about:'Each song shares one thing with the last one, and never the same thing twice in a row.',next(last,m,ok){const{by,all}=choice();
    for(const k of mixed(['a','c','l','y']).filter(k=>k!==m.kind)){const key=k==='y'?yearOf(last):some_(keysOf(last,k).filter(x=>x!=='chorus').map(i=>({i})))?.i,l=key&&(by[k].get(key)||[]).filter(s=>s.al!==last.al&&ok(s));if(l?.length){m.kind=k;return{s:some_(l),why:k==='y'?'Same year: '+key:LINKS[k]+': '+nameOf(k,key)}}}
    m.kind=null;const s=some_(all.filter(ok));return s&&{s,why:'A new chain',alone:true}}}};

let dj=null;HD.djOn=()=>dj?.key||null;function sendHome(){dj=null}
/* songs you like. Not by the composers of "but", if there are others */
function goodStart(but=[]){const ok=s=>!but.some(x=>x===s||shared(x,s,'c')),all=choice().all.filter(ok),l=all.filter(s=>fav.has(s.i)||rate[s.i]>=4||playsOf(s)[0]>=3||HD.timesOf(s.i).length>=3);return some_(l.length?l:all)}
/* five more songs of the DJ, and none with a title of the last hundred */
function fillUp(count=5){const was=dj,titles=queue.slice(-100).map(e=>titleOf(e.s)),es=[];let last=queue.findLast(e=>!e.s.gone)?.s;if(!last)return;const start=dj.start??=keysOf(last,'lang'),ok=s=>!titles.includes(titleOf(s))&&keysOf(s,'lang').some(x=>start.includes(x));
  while(es.length<count){const e=dj.next(last,dj.memory,ok);if(!e)break;es.push(e.alone?{s:e.s,why:e.why}:because(e,last));last=e.s;titles.push(titleOf(last));if(titles.length>100)titles.shift()}
  if(es.length<count){HD.say(was.name+' has no more songs, and went home.');sendHome()}if(es.length){base.push(...es);queue.push(...es)}changed()}
const callIn=(key,memory={})=>dj={key,...DJS[key],memory,skips:0};
/* from this song, or the one that plays, or one you like */
HD.dj=(key,song=cur)=>{if(!song?.al||song.gone)song=goodStart();if(!song)return HD.say('There are no songs for a DJ here.');HD.setRepeat('');lineUp([{s:song,why:''}]);callIn(key);fillUp()};
HD.surprise=()=>{const keys=Object.keys(DJS),key=keys[Math.floor(Math.random()*keys.length)];HD.dj(key,goodStart());if(dj)HD.say(dj.name+' starts with '+cur.t+'.')};
/* three songs in a row that you skip: the ones lined up go, and it starts over from something else */
function skipped(auto){if(!dj)return;if(auto||counted){dj.skips=0;return}if(++dj.skips<3)return;const had=queue.slice(Math.max(0,pos-2),pos+1).map(e=>e.s).filter(s=>s.al),now=queue[pos],mine=e=>e.why&&queue.indexOf(e)>pos,out=new Set(queue.filter(mine));queue=queue.filter(e=>!out.has(e));base=base.filter(e=>!out.has(e));
  const s=goodStart(had),name=dj.name;if(!s)return fillUp();callIn(dj.key,{told:[...new Set(had.flatMap(s=>keysOf(s,'c')))]});const e={s,why:'Something else'};base.push(e);queue.push(e);fillUp(4);if(dj)HD.say(name+' tries something else.')}

/* ---- the window to choose one ---- */
HD.openDJs=song=>{const d=$('djs'),box=d.querySelector('.picks');box.replaceChildren();for(const k in DJS){const b=el('button',null,box,'pick');el('b',DJS[k].name,b);el('span',DJS[k].about,b,'m');b.onclick=()=>{d.close();HD.dj(k,song);if(dj)HD.say(dj.name+' is on.')}}d.showModal();box.firstChild.focus()};
