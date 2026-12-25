/* ---- songs by the words that are sung ---- once in a visit, when Ctrl+K needs it, the lyrics are read into an index: for each song the sound of all its words, and where each line begins */
let sungIndex=null,sungAsked=null;
const unstamped=l=>STAMP.exec(l)?.[2]??l,soundsLike=t=>sounds(HD.fold(TAMIL.test(t)?HD.latin(t):t));
function readSung(then){if(sungIndex)return then();if(sungAsked)return sungAsked.push(then);sungAsked=[then];withLyrics(async()=>{const out=[],had=new Set();let began=performance.now();
    for(const s of HD.songs){if(!s.ly)continue;const text=window.LYRICS[s.i],k=versionKey(s)+(HD.versionsOf(s).length?'':s.i);if(!text||had.has(k))continue;had.add(k);let x='';const at=[];for(const l of text.split(/\r?\n/)){at.push(x.length);x+=soundsLike(unstamped(l))}out.push({s,x,at});
      /* in small pieces, so that typing and the music go on */
      if(performance.now()-began>12){await new Promise(r=>setTimeout(r));began=performance.now()}}
    sungIndex=out;const all=sungAsked;sungAsked=null;for(const f of all)f()})}
const longEnough=t=>soundsLike(t).length>4;
/* first the songs with these words one after the other, then those with all of them in lines beside each other. {n: how many songs, songs: [{s, line}]} */
HD.sungIn=(text,most=5)=>{const want=soundsLike(text),ws=want.split(' ').filter(Boolean),rare=[...ws].sort((p,q)=>q.length-p.length)[0],hits=[];if(!sungIndex||want.length<=4)return{n:0,songs:[]};
  for(const e of sungIndex){const{x,at}=e,lineOf=i=>{let a=0,b=at.length-1;while(a<b){const m=a+b+1>>1;if(at[m]<=i)a=m;else b=m-1}return a};let i=x.indexOf(want),n=0;if(i<0&&ws.length>1){n=1;for(let j=x.indexOf(' '+rare);j>=0;j=x.indexOf(' '+rare,j+1)){const l=lineOf(j),near=x.slice(at[l-1]??0,at[l+2]);if(ws.every(w=>near.includes(' '+w))){i=j;break}}}
    if(i>=0)hits.push([n-(fav.has(e.s.i)?.3:0)-(HD.timesOf(e.s.i).length?.3:0),e.s,lineOf(i)])}
  return{n:hits.length,songs:hits.sort((p,q)=>p[0]-q[0]).slice(0,most).map(([,s,l])=>({s,line:unstamped(window.LYRICS[s.i].split(/\r?\n/)[l]).trim()}))}};
