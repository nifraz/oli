/* ---- the closest songs ---- when the words as they were typed find little or nothing. First without the words that only say what is looked for, then with names that are spelled almost so, and last with the words that say most */
const FILLERS=new Set('song songs track tracks music musics movie movies film films album albums from by of the a an in with and hit hits sung singer singers composer composed composers best all play some me my padal padalgal paadal paadalgal pattu paattu'.split(' '));
/* sound of a word -> the songs that have it, once for a library */
const soundWords=()=>groupCache.soundWords??=(()=>{const m=new Map();for(const s of HD.songs)for(const k of new Set(alikeOf(s).split(' ')))if(k.length>2){const l=m.get(k);l?l.push(s):m.set(k,[s])}return m})();
/* whether a is b, or the beginning of b, but for one letter after the first that is wrong, missing or too much, or two in the wrong order */
const oneOff=(a,b)=>{let i=0;while(i<a.length&&a[i]===b[i])i++;if(!i)return false;if(i>=a.length-1)return true;const rest=a.slice(i+1);return b.startsWith(rest,i+1)||b.startsWith(a.slice(i),i+1)||b.startsWith(rest,i)||a[i]===b[i+1]&&a[i+1]===b[i]&&b.startsWith(a.slice(i+2),i+2)};
const hasWord=(s,w,k)=>wordsOf(s).includes(' '+w)||k.length>2&&alikeOf(s).includes(' '+k);
const quoted=ws=>'“'+ws.join(' ')+'”';
/* {said: why these, songs: a Set}, or null. "some": the words found songs as they are, so only the words without weight are left out */
HD.closest=(words,songs,some=false)=>{const pair=ws=>ws.map(w=>[w,soundOf(w)]),said=words.filter(w=>FILLERS.has(w)),real=words.filter(w=>!FILLERS.has(w));if(!real.some(w=>w.length>2))return null;const want=pair(real),all=l=>new Set(songs.filter(s=>l.every(([w,k])=>hasWord(s,w,k))));
  const without=said.length?'Without '+quoted(said):'';if(without){const found=all(want);if(found.size)return{said:without,songs:found}}if(some)return null;
  /* a short word has too many others beside it */
  const near=want.map(([w,k])=>{const l=new Set(songs.filter(s=>hasWord(s,w,k)));if(k.length>3)for(const[x,ss]of soundWords())if(Math.abs(x.length-k.length)<9&&oneOff(k,x))for(const s of ss)l.add(s);return l}),here=new Set(songs),both=[...near.reduce((p,q)=>p.size<q.size?p:q)].filter(s=>here.has(s)&&near.every(l=>l.has(s)));
  if(both.length)return{said:'Spelled almost like this',songs:new Set(both)};
  if(real.length<2)return null;const n=want.map(([w,k])=>songs.reduce((n,s)=>n+hasWord(s,w,k),0)),worth=n.map((n,i)=>n&&real[i].length>2?Math.log(songs.length/n)+.1:0);let most=0,sets=new Map();
  if(worth.some(x=>x))for(const s of songs){let sum=0,key='';want.forEach(([w,k],i)=>{if(worth[i]&&hasWord(s,w,k)){sum+=worth[i];key+=i+','}});if(!sum||sum<most-1e-9)continue;if(sum>most+1e-9){most=sum;sets=new Map()}(sets.get(key)||sets.set(key,new Set()).get(key)).add(s)}
  const best=[...sets][0];if(!best)return null;const kept=new Set(best[0].split(',').filter(Boolean).map(Number));return{said:'With '+quoted(real.filter((_,i)=>kept.has(i)))+', without '+quoted(real.filter((_,i)=>!kept.has(i))),songs:best[1]}};
