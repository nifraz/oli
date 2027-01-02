/* ---- what Oli does not suggest ---- a song, an album or a person that somebody does not want to be offered. It stays in the library, in searches and in playlists: only what Oli chooses by itself leaves it out.
   "mute" has {"i|song" or "al|folder" or "p|name": {t: what it is called, n: whose it is}}. The titles are there so that it can be named when it has left the library */
const MUTABLE=['c','a','l'],mutes=()=>HD.store.get('mute',{}),muteKey=(kind,id)=>kind+'|'+id;
/* all that is meant: a song with its other versions, an album with its other pressings, and a person by the name that was chosen for them */
const otherDiscs=al=>{const l=HD.pressingsOf(al);return l.length?l:[al]},sameSongs=s=>{const l=HD.versionsOf(s);return l.length?l:[s]},onePerson=k=>oneName.get(k)??k;
const mutedNow=()=>groupCache.mute??=(()=>{const o={i:new Set(),al:new Set(),p:new Set(),some:false};for(const key in mutes()){const n=key.indexOf('|'),kind=key.slice(0,n),id=key.slice(n+1);o.some=true;
    if(kind==='i'){const s=HD.byId.get(id);if(s)for(const x of sameSongs(s))o.i.add(x)}else if(kind==='al'){const al=albumAt(id);if(al)for(const x of otherDiscs(al))o.al.add(x)}else if(kind==='p')o.p.add(onePerson(id))}return o})();
/* may Oli suggest it? An album may be, while more than half of its songs may */
const welcome=s=>{const m=mutedNow();return!m.some||!(m.i.has(s)||m.al.has(s.al)||m.p.size&&MUTABLE.some(k=>keysOf(s,k).some(x=>m.p.has(x))))},welcomeAl=al=>{const m=mutedNow();return!m.some||!m.al.has(al)&&al.s.filter(welcome).length*2>al.s.length};
/* skips count for an album as the average of its songs */
const chanceOfAl=al=>al.s.reduce((n,s)=>n+chanceOf(s),0)/(al.s.length||1);
/* the same for all of them: add() gives what to remember, and gone(key) says which of the keys to forget */
const setMute=(what,on,add,gone)=>{const had=mutes();HD.store.change('mute',o=>{const x={...o};if(on)Object.assign(x,add());else for(const k in x)if(gone(k))delete x[k];return x},{});HD.say(on?'Oli does not suggest '+what+' any more.':'Oli may suggest '+what+' again.',()=>HD.store.change('mute',()=>had,{}))};
const muteSongs=(ss,on)=>{const ids=new Set(ss.flatMap(s=>sameSongs(s)).map(s=>muteKey('i',s.i)));setMute(what(ss),on,()=>Object.fromEntries(ss.map(s=>[muteKey('i',s.i),{t:s.t,n:s.al?.t||''}])),k=>ids.has(k))};
const muteAlbum=(al,on)=>{const keys=new Set(otherDiscs(al).map(a=>muteKey('al',a.p)));setMute(al.t,on,()=>({[muteKey('al',al.p)]:{t:al.t,n:list(al.by||[])}}),k=>keys.has(k))};
const mutePerson=(key,name,on)=>setMute(name,on,()=>({[muteKey('p',key)]:{t:name,n:''}}),k=>k.startsWith('p|')&&onePerson(k.slice(2))===onePerson(key));
HD.mute=(kind,id,on=true)=>{if(kind==='i')muteSongs([id].flat().map(i=>HD.byId.get(i)),on);else if(kind==='al')muteAlbum(albumAt(id),on);else mutePerson(id,nameOf('c',id)===id?nameOf('a',id):nameOf('c',id),on)};
const muteItem=(ss)=>{const off=ss.every(s=>mutedNow().i.has(s));return{t:off?'Suggest '+(ss.length>1?'them':'it')+' again':'Don’t suggest '+(ss.length>1?'these songs':'this song'),i:'mute',f:()=>muteSongs(ss,!off)}};
const muteNameItem=(k,key,name)=>{if(k==='al'){const al=albumAt(key);if(!al)return[];const off=mutedNow().al.has(al);return[{t:off?'Suggest this album again':'Don’t suggest this album',i:'mute',f:()=>muteAlbum(al,!off)}]}if(!MUTABLE.includes(k))return[];const off=mutedNow().p.has(key);return[{t:(off?'Suggest ':'Don’t suggest ')+name+(off?' again':''),i:'mute',f:()=>mutePerson(key,name,!off)}]};

/* ---- the list of it ---- in Settings > Library */
const MUTESHEET=$('muted');put(MUTESHEET.querySelector('.shut'),'x','Close (Escape)').onclick=()=>MUTESHEET.close();
const paintMuted=()=>{const all=mutes(),n=Object.keys(all).length;$('muteinfo').textContent=n?many(n,'thing')+' that you don’t want to be offered':'Nothing. The menus of songs, albums and names have “Don’t suggest…”';$('muteb').disabled=!n;if(!MUTESHEET.open)return;const box=MUTESHEET.querySelector('.page'),y=MUTESHEET.scrollTop;box.replaceChildren();
  el('p',n?'Oli leaves these out of Home, mixes, DJs, journeys and the endless queue. They are still in your library, in searches and in playlists.':'Nothing is left out now.',box,'m');
  for(const[kind,title]of[['p','People'],['al','Albums'],['i','Songs']]){const l=Object.entries(all).filter(([k])=>k.startsWith(kind+'|')).sort((p,q)=>compare(p[1].t,q[1].t));if(!l.length)continue;el('h3',title,box);
    for(const[k,v]of l){const r=el('div',null,box,'ln'),t=el('span',null,r);el('b',v.t,t);if(v.n)el('span',' · '+v.n,t,'m');const b=el('button','Suggest again',r,'btn');b.setAttribute('aria-label','Suggest again: '+v.t);b.onclick=()=>{const at=[...box.querySelectorAll('.btn')].indexOf(b);setMute(v.t,false,null,x=>x===k);const left=box.querySelectorAll('.btn');(left[Math.min(at,left.length-1)]||MUTESHEET.querySelector('.shut')).focus({preventScroll:true})}}}MUTESHEET.scrollTop=y};
HD.openMuted=()=>{for(const d of document.querySelectorAll('dialog[open]'))d.close();MUTESHEET.showModal();paintMuted()};$('muteb').onclick=HD.openMuted;paintMuted();
watchers.push(k=>{if(k!=='mute')return;delete groupCache.mute;delete groupCache.choice;HD.refresh('home');paintMuted()});
