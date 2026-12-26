/* ---- guess the song ---- five seconds of a song, and four answers. It has a player of its own, and does not count as a play */
const FIVE=5;let game=null;
const canGuess=()=>choice().all.filter(s=>s.d>=120&&s.c.length&&!bad.has(s.i)&&(!strange(s)||HD.source.transcodes));
HD.game=()=>{const d=$('game'),box=d.querySelector('.page'),said=d.querySelector('.count'),from=d.querySelector('select'),all=canGuess(),heardOnes=all.filter(s=>HD.timesOf(s.i).length||plays[s.i]||fav.has(s.i));if(all.length<4)return HD.say('The game needs at least 4 songs.');
  const a=new Audio(),was=sounding();if(was)HD.toggle();let stop,blobUrl=null,loadTurn=0;const g=game={n:0,right:0,song:null,answers:[],said:null,audio:a};from.hidden=heardOnes.length<20;if(from.hidden)from.value='all';else from.value=setting('guess','known');
  const dropBlob=()=>{if(blobUrl){URL.revokeObjectURL(blobUrl);blobUrl=null}};
  const setSrc=(s,onReady)=>{const mine=++loadTurn;a.what=s;a.onloadedmetadata=onReady||null;dropBlob();
    if((HD.source.directStream||HD.source.kind==='file')&&!HD.offline?.has(s.i)){if(HD.source.usesCors)a.crossOrigin='anonymous';else a.removeAttribute('crossorigin');a.src=HD.source.whole?HD.source.whole(url(s)):url(s);return}
    a.removeAttribute('src');a.load();
    openSong(s).then(file=>{if(mine!==loadTurn||g!==game||a.what!==s)return;blobUrl=URL.createObjectURL(file);a.src=blobUrl},()=>{if(mine===loadTurn&&g===game)a.onerror()})};
  const quiet=()=>{clearTimeout(stop);a.pause();paint()},hear=whole=>{clearTimeout(stop);const s=g.song;a.volume=muted?0:(volume_/100)**2;const go=()=>{a.currentTime=(isFinite(a.duration)?a.duration:s.d||0)*.3;a.play().catch(()=>{});if(!whole){a.onplaying=()=>{a.onplaying=null;clearTimeout(stop);stop=setTimeout(quiet,FIVE*1000)}}else a.onplaying=null;paint()};if(a.what===s&&a.readyState)go();else setSrc(s,go)};
  a.onplay=a.onpause=()=>paint();a.onerror=()=>{if((!a.getAttribute('src')&&!a.what)||g!==game)return;if(++g.lost>3){box.replaceChildren();el('p','The songs would not play. Is the drive connected?',box,'m');return}bad.add(g.song.i);next()};
  const pool=()=>from.value==='known'&&!from.hidden?heardOnes:all;
  /* the wrong answers are near the right one: the same composer and time, but another film */
  const next=()=>{clearTimeout(stop);a.pause();const l=pool().filter(s=>s!==g.song&&!bad.has(s.i)),s=l[Math.floor(Math.random()*l.length)]||g.song,had=new Set([bare(s.t)]),films=new Set([bare(s.al.t)]),out=[];const lang=speaks([s]);
    for(const x of[...mixed(all.filter(x=>shared(s,x,'c')&&Math.abs(yearOf(x)-yearOf(s))<9)),...mixed(all.filter(x=>lang(x)&&Math.abs(yearOf(x)-yearOf(s))<15)),...mixed(all)]){const t=bare(x.t);if(had.has(t)||films.has(bare(x.al.t)))continue;had.add(t);films.add(bare(x.al.t));out.push(x);if(out.length===3)break}
    g.song=s;g.answers=mixed([s,...out]);g.said=null;setSrc(s,null);paint()};
  const tell=x=>{if(g.said)return;g.said=x;g.n++;if(x===g.song)g.right++;hear(true);paint();box.querySelector('.go')?.focus()};
  const paint=()=>{if(g!==game||!g.song)return;const at=[...box.querySelectorAll('button')].indexOf(document.activeElement);said.textContent=g.n?g.right+' of '+g.n+' right':'';box.replaceChildren();const r=el('div',null,box,'row'),on=!a.paused;
    if(g.said){el('button','Next',r,'btn go').onclick=next;el('button',on?'Stop':'Hear it',r,'btn').onclick=()=>on?quiet():hear(true);el('button','Play it in Oli',r,'btn').onclick=()=>{const s=g.song;d.close();HD.play(s.al.s,s.al.s.indexOf(s))}}else{const b=el('button',on?'Listen…':'Play five seconds',r,'btn go');b.onclick=()=>hear(false);el('button','Another one',r,'btn').onclick=next}
    const l=el('div',null,box,'answers');for(const x of g.answers){const right=g.said&&x===g.song,wrong=g.said===x&&!right,b=el('button',null,l,'answer'+(right?' right_':wrong?' wrong_':''));b.disabled=!!g.said;b.onclick=()=>tell(x);if(g.said)HD.cover(x.al,40,b);const t=el('span',null,b);el('b',x.t,t,'cut');el('span',g.said?[x.al.t,yearOf(x)||''].filter(Boolean).join(', '):x.al.t,t,'m cut');if(right||wrong)el('span',right?'✓ This one':'✗ Your answer',b,'tell_')}
    if(at>=0&&!g.said)box.querySelectorAll('button')[at]?.focus()};
  g.lost=0;g.next=next;from.onchange=()=>{setSetting('guess',from.value);next()};
  d.onclose=()=>{game=null;loadTurn++;clearTimeout(stop);a.pause();a.removeAttribute('src');a.load();dropBlob();if(was&&!sounding())HD.toggle()};next();d.showModal();box.querySelector('.go').focus()};
