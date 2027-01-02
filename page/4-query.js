const inOrder=(p,q)=>(p.al.y||9999)-(q.al.y||9999)||compare(p.al.t,q.al.t)||p.al.s.indexOf(p)-q.al.s.indexOf(q);
const newest=(p,q)=>(q.m||0)-(p.m||0)||inOrder(p,q),played=()=>{const p=plays;return{p,list:HD.songs.filter(s=>p[s.i])}};
const SMART={'Favourites':()=>HD.songs.filter(s=>fav.has(s.i)).sort(inOrder),'Recently added':()=>[...HD.songs].sort(newest).slice(0,100),'Recently played':()=>{const{p,list}=played();return list.sort((a,b)=>p[b.i][1]-p[a.i][1]).slice(0,100)},
  'Most played':()=>{const{p,list}=played();return list.sort((a,b)=>p[b.i][0]-p[a.i][0]||p[b.i][1]-p[a.i][1]).slice(0,25)},'Never played':()=>HD.songs.filter(s=>!plays[s.i]).sort(inOrder),'Often skipped':()=>HD.songs.filter(s=>skips[s.i]>1).sort((p,q)=>skips[q.i]-skips[p.i]||inOrder(p,q)),'With bookmarks or notes':()=>HD.songs.filter(s=>marks[s.i]).sort(inOrder),'Downloaded':()=>HD.songs.filter(s=>HD.offline?.has(s.i)).sort(inOrder)};
/* ---- a check-up ---- what is missing in the tags, or there twice. Lists as well, that only the check-up opens */
const twice=()=>{const by=new Map();for(const s of HD.songs){const k=HD.fold(s.t)+'|'+s.a.map(HD.fold).sort().join();(by.get(k)||by.set(k,[]).get(k)).push(s)}const out=[];
  for(const l of by.values()){if(l.length<2)continue;l.sort((p,q)=>(p.d||0)-(q.d||0));let run=[l[0]];const end=()=>{if(run.length>1)out.push(...run)};for(const s of l.slice(1)){if(s.d&&Math.abs(s.d-run.at(-1).d)<=2)run.push(s);else{end();run=[s]}}end()}return out};
const CHECKS={'There twice':twice,'Sound cut off early':()=>cutShort(),'Without a cover':()=>HD.songs.filter(s=>!s.al.c&&!s.al.pic).sort(inOrder),'Without a year':()=>HD.songs.filter(s=>!s.al.y).sort(inOrder),'Without a composer':()=>HD.songs.filter(s=>!s.c?.length).sort(inOrder),
  'Without a singer':()=>HD.songs.filter(s=>!s.a?.length).sort(inOrder),'Without ReplayGain':()=>HD.songs.filter(s=>s.ra==null&&s.rt==null).sort(inOrder)};
const smartNames=()=>Object.keys(SMART).filter(n=>n!=='Downloaded'||!IS_FILE||HD.offline?.count()>0);
const SKIPPED='Often skipped';

/* ---- filters ---- of(song) gives the values of a song. Without "plain", spellings such as "S.P." and "S. P." count as one */
const dirs=a=>a.dirs_??=a.p?a.p.split('/').map((_,i,all)=>all.slice(0,i+1).join('/')):[''];
const byPath=(p,q)=>{const a=p.key.split('/'),b=q.key.split('/');for(let i=0;i<a.length&&i<b.length;i++){const d=compare(a[i],b[i])||(a[i]<b[i]?-1:a[i]>b[i]?1:0);if(d)return d}return a.length-b.length};
const quality=q=>q&&(q==='Mixed'?'Mixed formats':q.replace('-','-bit / ')+' kHz'),down=(p,q)=>compare(q.name,p.name);
const FILTERS=HD.FILTERS={c:{name:'Composer',of:s=>s.c},a:{name:'Singer',of:s=>s.a},l:{name:'Lyricist',of:s=>s.l},dir:{name:'Director',of:s=>s.film?.d||[]},act:{name:'Actor',of:s=>s.film?.k||[]},
  dec:{name:'Decade',plain:true,order:down,of:s=>s.al.y?[s.al.y.slice(0,3)+'0s']:[]},y:{name:'Year',plain:true,order:down,of:s=>s.al.y?[s.al.y]:[]},
  lang:{name:'Language',plain:true,of:s=>{const[top,next]=s.al.p.split('/');return[top==='Other'?next||top:top||TOP]}},g:{name:'Genre',of:s=>s.g},q:{name:'Quality',plain:true,of:s=>s.al.q?[quality(s.al.q)]:[]},lab:{name:'Label',of:s=>s.al.o?[s.al.o]:[]},
  mood:{name:'Calm or lively',plain:true,live:true,order:(p,q)=>[...MOODS,'Not measured'].indexOf(p.name)-[...MOODS,'Not measured'].indexOf(q.name),of:s=>[moodOf(s)]},rate:{name:'Rating',plain:true,order:(p,q)=>starsIn(q.name)-starsIn(p.name),live:true,of:s=>[rate[s.i]?'★'.repeat(rate[s.i]):'Not rated']},
  fav:{name:'Favourite',plain:true,live:true,alone:true,first:'Favourites',order:(p,q)=>(q.name==='Favourites')-(p.name==='Favourites'),of:s=>[fav.has(s.i)?'Favourites':'Not a favourite']},heard:{name:'Played',plain:true,live:true,alone:true,first:'Played',order:(p,q)=>(q.name==='Played')-(p.name==='Played'),of:s=>[plays[s.i]?'Played':'Never played']},folder:{name:'Folder',plain:true,order:byPath,label:k=>k.split('/').pop()||TOP,of:s=>dirs(s.al)},al:{name:'Album',plain:true,label:k=>albumAt(k)?.t||k,of:s=>[s.al.p]}};
const starsIn=n=>n[0]==='★'?n.length:0;
const known=k=>!!FILTERS[k]&&k!=='al'&&(hasFilms||k!=='dir'&&k!=='act')&&(k!=='mood'||Object.keys(moods).length>0); // directors and actors come with the film details
const albumAt=p=>(groupCache.at??=new Map(every.map(a=>[a.p,a]))).get(p);
const keysOf=(s,k)=>{if(!s.al)return[];const F=FILTERS[k];if(F.live)return F.of(s);return(s.k_??={})[k]??=F.plain?F.of(s):[...new Set(F.of(s).map(keyOf))]};
const nameOf=(k,key)=>groups(k).get(key)?.name??key,toKey=(k,name)=>FILTERS[k].plain?name:keyOf(name);

/* ---- columns ---- of(row) is what is shown, by(row) the number it sorts by. With "down", the first click puts the highest on top */
const list=x=>x.join(', '),day=t=>t?new Date(t*1000).toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric'}):'',fullDay=t=>t?new Date(t*1000).toLocaleDateString('en-GB',{day:'numeric',month:'long',year:'numeric'}):'',playsOf=s=>plays[s.i]||[0,0];
const COLUMNS=HD.COLUMNS={al:{name:'Album',of:r=>r.s.al?.t||''},t:{name:'Title',of:r=>r.s.t},a:{name:'Singers',of:r=>list(r.s.a)},c:{name:'Composer',of:r=>list(r.s.c||[])},l:{name:'Lyricist',of:r=>list(r.s.l||[])},dir:{name:'Director',of:r=>list(r.s.film?.d||[])},act:{name:'Cast',of:r=>list(r.s.film?.k||[])},
  y:{name:'Year',of:r=>r.s.al?.y||''},g:{name:'Genre',of:r=>list(r.s.g||[])},d:{name:'Time',right:true,of:r=>r.s.d?fmt(r.s.d):'',by:r=>r.s.d||0},q:{name:'Quality',of:r=>quality(r.s.al?.q)||''},lab:{name:'Label',of:r=>r.s.al?.o||''},
  r:{name:'Rating',down:true,live:true,of:r=>rate[r.s.i]||'',by:r=>rate[r.s.i]||0},h:{name:'Favourite',down:true,live:true,of:r=>fav.has(r.s.i)?'♥':'',by:r=>fav.has(r.s.i)?1:0},
  pl:{name:'Plays',right:true,down:true,live:true,of:r=>playsOf(r.s)[0]||'',by:r=>playsOf(r.s)[0]},last:{name:'Last played',down:true,live:true,of:r=>day(playsOf(r.s)[1]),by:r=>playsOf(r.s)[1]},ad:{name:'Added',down:true,of:r=>day(r.s.m),by:r=>r.s.m||0},
  n:{name:'Number',right:true,of:r=>HD.query.source.kind==='library'?(r.s.k?r.s.k+'.'+pad(r.s.n||0):r.s.n||''):r.n+1,by:r=>HD.query.source.kind==='library'?(r.s.k||1)*1000+(r.s.n||0):r.n+1},f:{name:'File name',of:r=>r.s.f||''},p:{name:'Folder',of:r=>r.s.al?.p||''}};

/* ---- the query ---- */
HD.query={source:{kind:'library'},words:'',pick:{},not:{},both:{},sort:null}; // pick and not: {filter: set of values} to keep or to leave out. both: {filter: true} where a song needs all that are picked, as for a duet
const MANY=['c','a','l','dir','act','g'],together=k=>!!HD.query.both[k]&&MANY.includes(k)&&chosen(k)?.size>1;
HD.setBoth=(k,on)=>{if(on)HD.query.both[k]=true;else delete HD.query.both[k];requery()};
const filtered=()=>Object.keys(HD.query.pick).length+Object.keys(HD.query.not).length;
let ownRows=null,near=null,orders={},seen=null,hits=0,found=0,aside=false;
/* call when songs, a list or a saved value has changed */
function forget(){ownRows=near=seen=null;orders={}}
/* a value that one column shows has changed. What is on screen keeps its order until the next click */
const spoil=k=>{delete orders[k+1];delete orders[k+-1]},reread=keep=>{const had=keep&&new Set(HD.selected().map(r=>r.s));forget();if(had){sel.clear();for(const r of rows())if(had.has(r.s))sel.add(r.n)}requery()};
const rows=()=>ownRows??=(()=>{const{kind,name}=HD.query.source;const ss=kind==='smart'?(SMART[name]||CHECKS[name])?.()||[]:kind==='rule'?ruleSongs(name):kind==='list'?(HD.store.get('lists',[]).find(l=>l.name===name)?.songs||[]).map(back):HD.songs;return ss.map((s,n)=>({s,n}))})();
/* the rows in one order. Rows with the same value stay in album order, and rows without a value come last, both ways */
function ordered(){const sort=HD.query.sort;if(!sort)return rows();const[k,dir]=sort;return orders[k+dir]??=(()=>{near??=[...rows()].sort((p,q)=>(p.s.r_??1e9)-(q.s.r_??1e9));const C=COLUMNS[k],v=near.map(C.by||C.of);let rank; // the plain sort first leaves far less for the slow one
  if(C.by)rank=v;else{const all=[...new Set(v)].filter(Boolean).sort().sort(compare),at=new Map(all.map((x,i)=>[x,i+1]));rank=v.map(x=>at.get(x)||0)}
  const last=Number.MAX_VALUE;const out=near.map((r,i)=>[rank[i]?rank[i]*dir:last,i,r]).sort((p,q)=>p[0]-q[0]||p[1]-q[1]).map(x=>x[2]);out.values=new Map(near.map((r,i)=>[r,v[i]]));return out})()}
const wordsOf=s=>s.x_??=index([s.t,...s.a]);
/* words written in Tamil find the names by their sound */
const wordsIn=t=>HD.fold(TAMIL.test(t)?HD.latin(t):t).split(' ').filter(Boolean);
/* marks the songs that match the words, or sound like them (far_). "rahman" must not bring up every Balasubrahmanyam, unless nothing else matches */
function search(){const text=understood().words,words=wordsIn(text);inLyrics=0;if(!words.length){found=0;sungToo=false;return}found=++hits;let any=false;
  const keys=words.map(soundOf);for(const{s}of rows())if(words.every(w=>wordsOf(s).includes(' '+w))||alike(words,keys,wordsOf(s),alikeOf(s))&&(s.far_=hits)){s.hit_=hits;any=true}
  if(!any)for(const{s}of rows())if(words.every(w=>wordsOf(s).includes(w))){s.hit_=hits;any=true}
  /* those that come closest, when nothing was found, or when a word such as "songs" may have left some out */
  closest_=null;if((!any||words.some(w=>FILLERS.has(w)))&&(closest_=HD.closest(words,rows().filter(r=>r.s.hit_!==hits&&r.s.al).map(r=>r.s),any)))for(const s of closest_.songs){s.hit_=s.near_=hits}
  if(aside)return;
  /* the lyrics come into the list when no name matches, when the words are in Tamil, as they are in the lyrics, or when the line at the end is clicked */
  const asked=sungToo||TAMIL.test(text);
  if(!longEnough(text)||!rows().some(r=>r.s.ly))return;if(!sungReady(text)){clearTimeout(sungSoon);if(!any||asked)sungSoon=setTimeout(()=>readSung(()=>found&&requery(),text),400);inLyrics=asked?-2:-1;return}
  const lines=sungLines(text);for(const{s}of rows()){if(s.hit_===hits)continue;const l=lines.get(sungKey(s));if(!l)continue;if(any&&!asked)inLyrics++;else{s.hit_=s.sung_=hits;s.line_=l}}}
/* inLyrics: how many more songs have the words in their lyrics, -1 while that isn't known, or -2 while the lyrics are being read */
let sungToo=false,sungSoon,inLyrics=0,closest_=null;const looksInLyrics=()=>!!found&&!sungReady(understood().words)&&longEnough(understood().words)&&rows().some(r=>r.s.ly);
/* miss_ says why a song isn't shown: "" it is, "*" for the words or several filters, or the one filter that leaves it out. One look at each song serves the list and every count */
function sift(){search();const picks=allPicks().map(([k,want])=>[k,want,together(k)&&[...want]]),nots=Object.entries(HD.query.not);for(const{s}of rows()){let miss=found&&s.hit_!==found?'*':'';if(!miss)for(const[k,want,all]of picks)if(all?!all.every(x=>keysOf(s,k).includes(x)):!keysOf(s,k).some(x=>want.has(x))){if(miss){miss='*';break}miss=k}if(miss!=='*')for(const[k,no]of nots)if(keysOf(s,k).some(x=>no.has(x))){if(miss&&miss!==k){miss='*';break}miss=k}s.miss_=miss}}
const passes=(s,skip)=>s.miss_===''||s.miss_===skip;
/* a picked value stays in its list, also when no song with it is left */
const withPicked=(k,all)=>{const here=new Set(all.map(o=>o.key)),out=[...chosen(k)||[]].filter(key=>!here.has(key)).map(key=>({key,name:nameOf(k,key),n:0})).concat(all);out.all=all.all;return out};
Object.defineProperty(HD,'view',{get:()=>seen??=(()=>{sift();const all=ordered(),l=apart(oneOfEach(all.filter(r=>r.s.miss_==='')));l.values=all.values;return l})()});
/* one line for all versions of a song, if that is chosen: the best that the list has. A playlist and the check-up keep all they have */
const versionRank=s=>(fav.has(s.i)?1e6:0)+(/instrumental|karaoke/i.test(s.t+s.al.p)?-1e7:0)+detail(s.al)*10+(/- UNK\b/.test(s.al.p)?0:5)+Math.min(4,(s.al.s.length||0)/10);
const oneOfEach=l=>{const{kind,name}=HD.query.source;if(!pane_.sone||kind==='list'||CHECKS[name])return l;const best=new Map();for(const r of l){const s=r.s;if(s.gone||!HD.versionsOf(s).length)continue;const k=versionKey(s),b=best.get(k);if(!b||versionRank(s)>versionRank(b.s))best.set(k,r)}return best.size?l.filter(r=>r.s.gone||!best.has(r.s.v_)||best.get(r.s.v_)===r):l};
/* songs that only sound like the words come after the others, and those with the words in their lyrics after these. "parts" says where they begin */
const apart=l=>{if(!found)return l;const far=l.filter(r=>r.s.far_===found),sung=l.filter(r=>r.s.sung_===found),close=l.filter(r=>r.s.near_===found);if(!far.length&&!sung.length&&!close.length)return l;const near=l.filter(r=>r.s.far_!==found&&r.s.sung_!==found&&r.s.near_!==found),all=[...near,...far,...sung,...close];all.parts=[];
  if(far.length)all.parts.push([near.length,near.length?'Sounds the same':TAMIL.test(HD.query.words)?'These names sound like it':'Nothing is spelled like this. These sound the same:']);if(sung.length)all.parts.push([near.length+far.length,'In the lyrics']);if(close.length)all.parts.push([all.length-close.length,(near.length||far.length||sung.length?'':'Nothing has all of these words. ')+closest_.said]);return all};
/* values of one filter, counted with the other filters applied. "all" is how many songs that is together */
HD.counts=k=>{HD.view;const m=new Map(),own=together(k)?null:k;/* with all of them together, the names beside them are those that are left */let all=0;for(const{s}of rows())if(passes(s,own)&&++all)for(const key of keysOf(s,k))m.set(key,(m.get(key)||0)+1);const g=groups(k),rank=key=>g.get(key)?.rank??1e9;
  const out=[...m].map(([key,n])=>({key,name:nameOf(k,key),n}));out.all=all;return out.sort(FILTERS[k].order?(p,q)=>rank(p.key)-rank(q.key):(p,q)=>q.n-p.n||rank(p.key)-rank(q.key))};
const requery=()=>{for(const k in HD.query.both)if(!(chosen(k)?.size>1))delete HD.query.both[k];seen=null;$('savesearch').hidden=HD.query.source.kind!=='library'||!HD.fold(HD.query.words)&&!filtered();HD.refresh('filter','songs','albums','lists');step()};
const typed=t=>{HD.query.words=t;if($('q').value!==t)$('q').value=t};
function setQuery(source,words,pick,not={},both={}){const same=HD.query.source.kind===source.kind&&HD.query.source.name===source.name;HD.query.source=source;HD.query.pick=pick;HD.query.not=not;HD.query.both=both;typed(words);if(!same||source.kind!=='library'){sel.clear();forget();HD.query.sort=source.kind==='library'?UI.sort:null}seen=null;need('songs');requery()}
HD.setSource=source=>setQuery(source,'',{});
HD.setWords=t=>{typed(t);seen=null;if(HD.fold(t)&&!HD.ui.shown('songs')&&!HD.ui.shown('albums'))need('songs');requery()};
/* picking what is picked already lets go of it. With "add", several values can be picked */
HD.setPick=(k,key,add)=>{absorb(k);const pick=HD.query.pick,now=pick[k];if(key==null){delete pick[k];delete HD.query.not[k]}else if(HD.query.not[k]?.has(key))return HD.leaveOut(k,key);else if(add&&now){now.has(key)?now.delete(key):now.add(key);if(!now.size)delete pick[k]}else if(now?.size===1&&now.has(key))delete pick[k];else pick[k]=new Set([key]);requery()};
/* everything but this one. The second time it is back */
HD.leaveOut=(k,key)=>{absorb(k);const{pick,not}=HD.query,s=not[k]??=new Set();if(s.has(key))s.delete(key);else{s.add(key);pick[k]?.delete(key);if(!pick[k]?.size)delete pick[k]}if(!s.size)delete not[k];need('songs');requery()};
HD.setOnly=(k,key)=>setQuery({kind:'library'},'',{[k]:new Set([key])});HD.only=(k,name)=>k==='al'&&guestAlbums.has(name)?HD.say('This album is not in your library.'):HD.setOnly(k,toKey(k,name));
/* in a playlist the third click brings its own order back */
HD.sortBy=k=>{const C=COLUMNS[k],q=HD.query,first=C.down?-1:1;if(q.sort?.[0]!==k)q.sort=[k,first];else if(q.source.kind!=='library'&&q.sort[1]!==first)q.sort=null;else q.sort=[k,-q.sort[1]];if(q.source.kind==='library'){UI.sort=q.sort;saveUI()}requery()};
/* saved searches keep the words and the filters. The present player reads the same list, so view and sort stay */
$('savesearch').onclick=async()=>{const{words,pick,not}=HD.query,q=words.trim(),plain=o=>Object.fromEntries(Object.entries(o).map(([k,x])=>[k,[...x]])),picked=plain(pick),left=plain(not),first=Object.keys(picked).map(k=>nameOf(k,picked[k][0]))[0],name=await askName('Save this search as',q||first||'All but '+Object.keys(left).map(k=>nameOf(k,left[k][0]))[0]);if(!name)return;
  HD.store.change('smart',ls=>[...ls,{name:free(name,[...ls,...Object.keys({...SMART,...CHECKS}).map(name=>({name}))]),view:'songs',sort:'0',q,...Object.keys(picked).length?{pick:picked}:{},...Object.keys(left).length?{not:left}:{},...Object.keys(HD.query.both).length?{both:Object.keys(HD.query.both)}:{}}],[]);HD.say('Saved in the Playlists panel.')};
const bothOf=l=>Object.fromEntries((Array.isArray(l)?l:[]).filter(k=>MANY.includes(k)).map(k=>[k,true]));
const sets=o=>Object.fromEntries(Object.entries(o||{}).filter(([k,x])=>FILTERS[k]&&x.length).map(([k,x])=>[k,new Set(x)]));
/* the songs of a saved search, while the list shows something else. There is one query for the page, which leaves marks on the songs: it stands in for a moment, without the lyrics, and the one that was there looks again when it is needed */
HD.searchSongs=l=>{const q=HD.query,was=[ownRows,near,orders,found,sungToo,inLyrics,closest_];aside=true;try{HD.query={source:{kind:'library'},words:l.q,pick:sets(l.pick),not:sets(l.not),both:bothOf(l.both),sort:['al',1]};ownRows=near=seen=null;orders={};sungToo=false;return HD.view.map(r=>r.s)}
  finally{HD.query=q;[ownRows,near,orders,found,sungToo,inLyrics,closest_]=was;seen=null;aside=false}};
HD.openSearch=l=>{setQuery({kind:'library'},l.q,sets(l.pick),sets(l.not),bothOf(l.both))};
watchers.push(k=>{const src=HD.query.source;if(k==='lists'&&src.kind==='list'||k==='rules'&&src.kind==='rule'){if(!HD.store.get(k,[]).some(l=>l.name===src.name)){sel.clear();HD.query.source={kind:'library'};HD.query.sort=UI.sort}reread()}else if(k==='lists'||k==='smart'||k==='rules')HD.refresh('lists')});
/* the songs keep up with the typing. The lists of the filters, the playlists and the way back wait until it rests */
let restSoon;$('q').oninput=()=>{const t=$('q').value;clearTimeout(restSoon);if(HD.fold(t)&&!HD.ui.shown('songs')&&!HD.ui.shown('albums')||!HD.fold(t))return HD.setWords(t);HD.query.words=t;seen=null;HD.refresh('songs','albums');step();restSoon=setTimeout(()=>{if(HD.query.words===t)requery()},180)};
