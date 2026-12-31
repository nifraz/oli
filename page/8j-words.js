/* ---- songs by the words that are sung ---- once in a visit, when a search needs it, the lyrics are read into an index: for each song the sound of all its words, and where each line begins */
let sungIndex=null,sungAsked=null;HD.onLibrary(()=>{sungIndex=null;sungAsked=null;sungLast=['',[]];sungFar.clear();sungAlone=false});
/* a server can look for the words itself (sung.py), and then the lyrics need not come here. Its answers: {words: [[song, number of the line, the line, 0 or 1]]} */
const sungFar=new Map();let sungAlone=false;const sungReady=text=>!!sungIndex||sungFar.has(soundsLike(text));
const askSung=(text,then)=>{const src=HD.source,k=soundsLike(text);src.sung(text).then(l=>{if(src!==HD.source)return;if(!Array.isArray(l))throw Error('no list');if(sungFar.size>30)sungFar.delete(sungFar.keys().next().value);sungFar.set(k,l);then()}).catch(()=>{if(src!==HD.source)return;sungAlone=true;readSung(then)})};
const unstamped=l=>STAMP.exec(l)?.[2]??l,soundsLike=t=>sounds(HD.fold(TAMIL.test(t)?HD.latin(t):t));
HD.soundsLike=soundsLike;
/* the same for a line, word by word. Most words come again and again, so each is worked out once. A stop at the end melts into the same one after it, as in HD.latin */
const lineSounds=(l,known_)=>{let o='';const ws=l.split(/[^\p{L}\p{M}\p{N}]+/u);for(let i=0;i<ws.length;i++){let w=ws[i];if(!w)continue;if(w.length>2&&w.endsWith('்')&&'கசதப'.includes(w.at(-2))&&ws[i+1]?.[0]===w.at(-2))w=w.slice(0,-2);let v=known_.get(w);if(v===undefined)known_.set(w,v=soundsLike(w));o+=v}return o};
function readSung(then,text){if(sungIndex||text&&sungReady(text))return then();if(text&&HD.source.sung&&!sungAlone&&!window.LYRICS)return askSung(text,then);if(sungAsked)return sungAsked.push(then);sungAsked=[then];withLyrics(async()=>{const out=[],had=new Set(),known_=new Map();let began=performance.now();
    for(const s of HD.songs){if(!s.ly)continue;const text=window.LYRICS[s.i],k=sungKey(s);if(!text||had.has(k))continue;had.add(k);let x='';const at=[];for(const l of text.split(/\r?\n/)){at.push(x.length);x+=lineSounds(unstamped(l),known_)}out.push({s,x,at});
      /* in small pieces, so that typing and the music go on */
      if(performance.now()-began>25){await new Promise(r=>setTimeout(r));began=performance.now()}}
    sungIndex=out;const all=sungAsked;sungAsked=null;for(const f of all)f()})}
/* the versions of a song share their lyrics */
const sungKey=s=>s.sk_??=versionKey(s)+(HD.versionsOf(s).length?'':s.i);
const longEnough=t=>soundsLike(t).length>4;
const sungLine=(s,l)=>sungSaid.get(s.i+'|'+l)??unstamped(window.LYRICS?.[s.i]?.split(/\r?\n/)[l]||'').trim(),sungSaid=new Map(); // the lines that came from the server
/* first the songs with these words one after the other, then those with all of them in lines beside each other. {n: how many songs, songs: [{s, line}]} */
let sungLast=['',[]];const sungHits=text=>{if(sungLast[0]===text)return sungLast[1];const want=soundsLike(text),ws=want.split(' ').filter(Boolean),rare=[...ws].sort((p,q)=>q.length-p.length)[0],hits=[];if(want.length<=4||!sungIndex&&!sungFar.has(want))return[];
  const liked_=(n,s)=>n-(fav.has(s.i)?.3:0)-(HD.timesOf(s.i).length?.3:0);if(!sungIndex){const had=new Map();if(sungSaid.size>2e4)sungSaid.clear();for(const[i,l,line,n]of sungFar.get(want)){const s=HD.byId.get(i);if(!s||s.al.under)continue;const k=sungKey(s),x=[liked_(n,s),s,l],o=had.get(k);sungSaid.set(i+'|'+l,line);if(!o||x[0]<o[0])had.set(k,x)}sungLast=[text,[...had.values()].sort((p,q)=>p[0]-q[0])];return sungLast[1]}
  for(const e of sungIndex){const{x,at}=e,lineOf=i=>{let a=0,b=at.length-1;while(a<b){const m=a+b+1>>1;if(at[m]<=i)a=m;else b=m-1}return a};let i=x.indexOf(want),n=0;if(i<0&&ws.length>1){n=1;for(let j=x.indexOf(' '+rare);j>=0;j=x.indexOf(' '+rare,j+1)){const l=lineOf(j),near=x.slice(at[l-1]??0,at[l+2]);if(ws.every(w=>near.includes(' '+w))){i=j;break}}}
    if(i>=0)hits.push([liked_(n,e.s),e.s,lineOf(i)])}
  sungLast=[text,hits.sort((p,q)=>p[0]-q[0])];return hits};
HD.sungIn=(text,most=5)=>{const hits=sungHits(text);return{n:hits.length,songs:hits.slice(0,most).map(([,s,l])=>({s,line:sungLine(s,l)}))}};
/* for the list of songs: {key of a song: [song, number of the line]} */
const sungLines=text=>new Map(sungHits(text).map(([,s,l])=>[sungKey(s),[s,l]]));
