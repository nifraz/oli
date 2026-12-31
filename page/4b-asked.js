/* ---- words that are a filter ---- "80s", "unplayed", "5 stars" or "hindi" in the search box. The text stays as it was typed, and what it means is read from it each time, so saved searches and the way back keep it too */
const LANGUAGES=new Set('arabic assamese badaga bengali bhojpuri english french german gujarati hindi italian japanese kannada kashmiri konkani korean malayalam marathi nepali odia persian portuguese punjabi rajasthani russian sanskrit sinhala spanish tamil telugu tulu turkish urdu'.split(' '));
const MEANT=new Map([...['favourite','favourites','favorite','favorites'].map(t=>[t,['fav','Favourites']]),...['unplayed','never played','not played'].map(t=>[t,['heard','Never played']]),['played',['heard','Played']],['calm',['mood','Calm']],['lively',['mood','Lively']],['unrated',['rate','Not rated']],['not rated',['rate','Not rated']]]);
/* [filter, value] for one or two folded words, if the library has that decade or language, or the moods are measured. "20s" is this century, unless there are only songs of the last one */
const filterOf=t=>{const said=MEANT.get(t);if(said)return known(said[0])?said:null;let m;
  if(m=/^([1-5]) stars?$/.exec(t))return['rate','★'.repeat(m[1])];
  if(m=/^(19|20)?(\d)0 ?s$/.exec(t)){const key=(m[1]?[m[1]]:m[2]<3?['20','19']:['19','20']).map(c=>c+m[2]+'0s').find(k=>groups('dec').has(k));return key?['dec',key]:null}
  if(LANGUAGES.has(t))for(const key of groups('lang').keys())if(HD.fold(key)===t)return['lang',key];return null};
const fits=(s,picks)=>Object.entries(picks).every(([k,want])=>keysOf(s,k).some(x=>want.has(x)));
/* what a text asks for: "words" to look for, and "picks" as in the query. A word that also is in the name of a song, an album or a person is looked for, as long as that finds something. Then it is in "maybe" */
function askedIn(text,songs){const pieces=text.trim().split(/\s+/).filter(Boolean),said=[];
  for(let i=0;i<pieces.length;i++)for(const n of[2,1]){if(i+n>pieces.length)continue;const t=HD.fold(pieces.slice(i,i+n).join(' ')),x=filterOf(t);if(x){said.push({k:x[0],key:x[1],t,from:i,to:i+n});i+=n-1;break}}
  if(!said.length)return{words:text,picks:{},sure:said,maybe:said};
  const without=l=>pieces.filter((_,i)=>!l.some(x=>i>=x.from&&i<x.to)).join(' '),group=l=>{const o={};for(const x of l)(o[x.k]??=new Set()).add(x.key);return o};
  const all=songs(),named_=said.filter(x=>all.some(s=>(wordsOf(s)+' ').includes(' '+x.t+' ')));let sure=said;
  if(named_.length){const rest=said.filter(x=>!named_.includes(x)),want=wordsIn(without(rest)),picks=group(rest);if(all.some(s=>want.every(w=>wordsOf(s).includes(' '+w))&&fits(s,picks)))sure=rest}
  return{words:without(sure),picks:group(sure),sure,maybe:said.filter(x=>!sure.includes(x)),without}}
let asked_={};const understood=()=>{const text=HD.query.words,rs=rows();if(asked_.text!==text||asked_.rs!==rs||asked_.g!==groupCache)asked_={text,rs,g:groupCache,...askedIn(text,()=>rs.map(r=>r.s))};return asked_};
/* the values of one filter that are picked, by a click or by a word */
const chosen=k=>{const p=HD.query.pick[k],w=understood().picks[k];return p&&w?new Set([...p,...w]):p||w},uses=k=>!!(chosen(k)||HD.query.not[k]);
const allPicks=()=>[...new Set([...Object.keys(HD.query.pick),...Object.keys(understood().picks)])].map(k=>[k,chosen(k)]);
/* a click on a filter goes on from what was typed for it: those words become picks */
const absorb=k=>{const u=understood(),mine=u.sure.filter(x=>x.k===k);if(!mine.length)return;HD.query.pick[k]=new Set(chosen(k));typed(u.without(mine))};
const chipName=(k,key)=>(FILTERS[k].alone?'':FILTERS[k].name+': ')+nameOf(k,key);
function askedChips(par){const u=understood();for(const x of u.sure){const b=el('button',nameOf(x.k,x.key),par,'chip');b.append(ic('x'));b.hint='From the words you typed. A click takes it out';b.onclick=()=>HD.setWords(u.without([x]))}
  for(const x of u.maybe){const b=el('button',chipName(x.k,x.key),par,'chip maybe');b.prepend(ic('plus'));b.hint='Use this as a filter, and not as a word to look for';b.onclick=()=>{typed(u.without([x]));(HD.query.pick[x.k]??=new Set()).add(x.key);requery()}}}
/* a new favourite is there at once. What was just played stays in the list until the next click, as in the columns */
watchers.push(k=>{const f={fav:'fav',plays:'heard'}[k];if(!f)return;delete groupCache[f];if(k==='fav'&&uses(f)){seen=null;HD.refresh('songs','albums')}if(uses(f)||UI.facets.includes(f))HD.refresh('filter')});
