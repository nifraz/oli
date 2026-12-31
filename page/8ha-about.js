/* ---- a card about a person, a film or an album ---- when the pointer rests on its name, as in Wikipedia. The pointer can go into it, and a click on the name does what it always did.
   What is in the library is always there. The first words of the article and the picture come from Wikipedia, and only when that is turned on in Settings: it then sees which names were looked up */
const wikiOn=()=>setting('wiki')===true;
/* what an article has to say about somebody who does this. Many names are also those of gods, places and films */
const DOES={a:/\b(sing(er|ers|ing|s)|vocalist|playback)\b/i,c:/\b(compos(er|ed|es|ing)|music director|musician|songwriter)\b/i,l:/\b(lyric\w*|poet|songwriter)\b/i,dir:/\b(direct(or|ed|s|ing)|film-?maker)\b/i,act:/\b(act(or|ress|ed|ing|s)|comedian)\b/i},
  PERSON=/\b(singer|vocalist|musician|composer|music director|songwriter|lyricist|poet|writer|director|film-?maker|producer|actor|actress|comedian|artiste?|dancer|politician)\b/i,WORKS=/\b(film|album|song|soundtrack|series|band|name|list)( (by|directed|from) .*)?$/i,
  AS={a:['singer'],c:['composer','musician'],l:['lyricist','poet'],dir:['director','filmmaker'],act:['actor','actress']};
/* its own small store, so that a name is asked for once. What was not found is asked again after a month, and the rest after half a year */
const wikiStore=(mode,work)=>new Promise((done,no)=>{const q=indexedDB.open('oliwiki',1);q.onupgradeneeded=()=>q.result.createObjectStore('pages');q.onerror=()=>no(q.error);q.onsuccess=()=>{const db=q.result,t=db.transaction('pages',mode),r=work(t.objectStore('pages'));t.oncomplete=()=>{db.close();done(r.result)};t.onabort=t.onerror=()=>{db.close();no(t.error)}}});
const WIKI=HD.wiki={at:'https://en.wikipedia.org/api/rest_v1/page/summary/',pause:0,known:new Map(),clear(){this.known.clear();return wikiStore('readwrite',o=>o.clear()).catch(()=>{})}};
const askWiki=url=>fetch(url,{credentials:'omit',referrerPolicy:'no-referrer',signal:AbortSignal.timeout(8000)});
const wikiFace=async url=>{const r=await askWiki(url);if(!r.ok)throw Error('HTTP '+r.status);const b=await r.blob();return/^image\//.test(b.type)&&b.size<4e5?b:null};
/* the first of these titles whose article fits, or null. It throws when Wikipedia does not answer, so that this is not taken for "there is none" */
async function wikiFind(titles,fits,faces){for(const t of titles){const r=await askWiki(WIKI.at+encodeURIComponent(t.replaceAll(' ','_')));if(r.status===404)continue;if(!r.ok){if(r.status===429)WIKI.pause=Date.now()+6e5;throw Error('HTTP '+r.status)}const x=await r.json(),text=x.extract||'',about=x.description||text.split('. ')[0];
    if(x.type!=='standard'||!text||!fits(about,text))continue;const link=String(x.content_urls?.desktop?.page||''),page={title:String(x.title||t),about:x.description||'',text,link:link.startsWith('https://en.wikipedia.org/')?link:''};
    const pic=x.thumbnail?.source;if(faces&&/^https:\/\/[a-z]+\.wikimedia\.org\//.test(pic||''))page.face=wikiFace(pic);return page}return null}
function wikiPage(key,titles,fits,faces){if(!wikiOn())return Promise.resolve(null);let p=WIKI.known.get(key);if(p)return p;
  p=(async()=>{const old=await wikiStore('readonly',o=>o.get(key)).catch(()=>null);if(old&&Date.now()-old.at<(old.page?180:30)*864e5){if(old.page?.pic)old.page.face=Promise.resolve(old.page.pic);return old.page}if(Date.now()<WIKI.pause)throw Error('Later');const page=await wikiFind(titles,fits,faces);
  /* the words do not wait for the picture, which can be slow. It is kept with them, so that it is there without a connection. When it does not come, nothing is kept and it is asked again */
  (async()=>{const{face,...rest}=page||{};try{const pic=await face;if(wikiOn())await wikiStore('readwrite',o=>o.put({at:Date.now(),page:page&&{...rest,pic}},key)).catch(()=>{})}catch(e){WIKI.known.delete(key)}})();return page})();
  WIKI.known.set(key,p);p.catch(()=>WIKI.known.delete(key));return p}
const wikiPerson=who=>{const does=who.kinds.map(k=>DOES[k]);return wikiPage('p|'+who.key+'|'+who.main,[who.name,...AS[who.main].map(w=>who.name+' ('+w+')')],(about,text)=>PERSON.test(about)&&!WORKS.test(about)&&does.some(d=>d.test(about+' '+text)),true)};
/* a film has the cover of the album */
const wikiFilm=(t,y)=>y?wikiPage('f|'+HD.fold(t)+'|'+y,[t+' ('+y+' film)',t+' (film)',t],(about,text)=>/\bfilm\b/i.test(about+' '+text.slice(0,200))&&(about+' '+text.slice(0,200)).includes(y)):Promise.resolve(null);

let aboutBox=null,aboutFor=null,aboutOpen=0,aboutShut=0;
function aboutLeave(){clearTimeout(aboutOpen);clearTimeout(aboutShut);aboutFor=null;if(aboutBox){if(aboutBox.pic)URL.revokeObjectURL(aboutBox.pic);aboutBox.remove();aboutBox=null}}
/* {title, lines, pic, say: words of the article, own: lines about the library, does: [icon, label, what it does]} */
function aboutCard(b,o){const r=b.getClientRects()[0]||b.getBoundingClientRect(),H=innerHeight;if(aboutBox){const w=aboutFor;aboutLeave();aboutFor=w}tipLeave();cardLeave();
  /* it stays on the side of the name where there is more room, also when the article makes it higher */
  const above=H-r.bottom<360&&r.top>H-r.bottom,f=aboutBox=overIt('aboutcard',b);f.setAttribute('role','group');f.setAttribute('aria-label','About '+o.title);const place=()=>settle(f,r,above,r.left-12);
  const top=el('div',null,f,'top_'),head=el('div',null,top,'t');if(o.cover)top.prepend(HD.cover(o.cover,84));el('b',o.title,head);const said=el('div','',head,'m');said.textContent=o.about||'';const text=el('p',o.say||'',f,'extract_');text.hidden=!o.say;
  const own=el('div',null,f,'own_');for(const x of o.own)el('div',x,own);const row=el('div',null,f,'row');for(const[n,t,g]of o.does){const x=el('button',null,row,'btn');if(n)x.append(ic(n));x.append(t);x.onclick=()=>{aboutLeave();g()}}
  const from=(name,link)=>{const e=el('div','From ',f,'m s from_');if(link){const a=el('a',name,e);a.href=link;a.target='_blank';a.rel='noopener noreferrer'}else e.append(name);e.append(', CC BY-SA 4.0')};if(o.from)from(...o.from);
  const add=page=>{if(!page||aboutBox!==f)return;if(page.about&&!o.about)said.textContent=page.about;if(!o.say){text.textContent=page.text;text.hidden=false;from('Wikipedia',page.link)}/* its room is there from the start, so that nothing moves when it comes */
    if(page.face&&!o.cover){const g=el('div');g.className='face_';top.prepend(g);const none=()=>{g.remove();if(aboutBox===f)place()};page.face.then(b=>{if(!b)return none();if(aboutBox!==f)return;const m=el('img',null,g);m.alt='';m.onerror=none;m.src=f.pic=URL.createObjectURL(b)}).catch(none)}place()};
  /* offered until one has chosen */
  if(o.wiki&&setting('wiki')===undefined){const e=el('div','Photos and a few words from Wikipedia? It then sees the names you rest on.',f,'m s offer_'),yes=el('button','Turn on',e,'nm'),no=el('button','No thanks',e,'nm');yes.onclick=()=>{HD.setWiki(true);e.remove();o.wiki().then(add,()=>{});place()};no.onclick=()=>{HD.setWiki(false);e.remove();place()}}
  place();if(o.wiki&&wikiOn()&&!o.say)o.wiki().then(add,()=>{});return{f,add}}
const aboutPerson=(b,kind,name)=>{const key=toKey(kind,name),who=key==='chorus'?null:HD.person(key);if(!who)return;const{main,of,songs}=who,years=songs.map(yearOf).filter(Boolean),from=Math.min(...years),to=Math.max(...years),n=new Map();
  const[k,most]=PARTNERS[main][0];if(known(k))for(const s of songs)for(const x of keysOf(s,k))if(x!==key&&x!=='chorus')n.set(x,(n.get(x)||0)+1);const best=[...n].sort((p,q)=>q[1]-p[1]||compare(p[0],q[0]))[0],fresh=songs.filter(s=>!HD.timesOf(s.i).length&&!plays[s.i]).length;
  aboutCard(b,{title:who.name,wiki:()=>wikiPerson(who),own:[who.kinds.map(k=>ROLES[k]+' of '+many(of[k].length,'song')).join(', ').replace(/^./,c=>c.toUpperCase())+(years.length?', '+(to>from?from+' to '+to:from):''),[best?.[1]>1&&most+' '+nameOf(k,best[0]),!fresh?'':fresh===songs.length?'Never played':count(fresh)+' never played'].filter(Boolean).join(' · ')].filter(Boolean),
    does:[['play','Play',()=>{setMode('');HD.play(songs,0)}],['person','All about them',()=>HD.openPerson(key)]]})};
const aboutAlbum=(b,a)=>{const s=a.s.find(storyKey)||a.s[0];if(!s)return;const f=s.sure?s.film:null,y=(a.y||'').slice(0,4),k=storyKey(s),o={title:a.t,cover:a,about:[y,f?.d?.length?'directed by '+list(f.d):list(a.by||[])].filter(Boolean).join(' · '),own:[many(a.s.length,'song')+' · '+long(sum(a.s))+(quality(a.q)?' · '+quality(a.q):'')],does:[['play','Play',()=>{setMode('');HD.play(a.s,0)}]]};
  if(k)o.does.push(['','Story',()=>HD.openStory(s)]);else if(y&&!a.under)o.wiki=()=>wikiFilm(f?.t||a.t,y);const show=()=>aboutCard(b,o);show();
  /* the story is in the library already */
  if(k)withStories(()=>{const x=window.STORY?.[k],t=x?.[1].map(p=>p[2]).join('\n').split(/\n+/).find(p=>p.trim());if(!t||aboutFor!==b||!aboutBox)return;o.say=t;o.from=['Wikipedia','https://en.wikipedia.org/wiki/'+encodeURIComponent(x[0].replaceAll(' ','_'))];show()})};
const aboutShow=b=>{if(!b.isConnected||$('menu')||document.body.classList.contains('moving'))return;aboutFor=b;const{who,album}=b;if(who)aboutPerson(b,...who);else aboutAlbum(b,album)};
/* A line that is cut off is shown whole first, as everywhere */
const aboutWait=b=>{const cut=b.closest('.cut');return aboutBox?300:cut&&isCut(cut)?RESTS+250:480};
const aboutOver=t=>{if(aboutBox?.contains(t)){clearTimeout(aboutOpen);clearTimeout(aboutShut);return}const b=t.closest?.('.nm'),here=b&&(b.who||b.album)?b:null;
  if(here&&here===aboutFor){clearTimeout(aboutShut);if(aboutBox)clearTimeout(aboutOpen);return}
  clearTimeout(aboutOpen);clearTimeout(aboutShut);if(aboutBox)aboutShut=setTimeout(aboutLeave,here?1000:280);else aboutFor=null;if(here){if(!aboutBox)aboutFor=here;aboutOpen=setTimeout(aboutShow,aboutWait(here),here)}};
document.addEventListener('pointerover',e=>{if(e.pointerType!=='touch'&&!e.buttons)aboutOver(e.target)},{passive:true});
document.documentElement.addEventListener('pointerleave',()=>{clearTimeout(aboutOpen);if(aboutBox)aboutShut=setTimeout(aboutLeave,280)});
{let tabbed=-1e9;for(const t of['pointerdown','wheel','keydown'])addEventListener(t,e=>{if(t==='keydown'&&e.key==='Tab')tabbed=performance.now();if(!aboutBox?.contains(e.target))aboutLeave();else if(t==='keydown'&&e.key==='Escape'){e.stopPropagation();aboutLeave()}},{capture:true,passive:true});
document.addEventListener('focusin',e=>{const b=e.target;if(performance.now()-tabbed<300&&(b.who||b.album)&&b.matches('.nm:focus-visible')){aboutFor=b;aboutOpen=setTimeout(aboutShow,480,b)}})}
addEventListener('resize',aboutLeave);HD.onLibrary(aboutLeave);
/* turning it off also forgets what was looked up */
HD.setWiki=on=>{setSetting('wiki',!!on);if(!on)WIKI.clear();$('wiki').checked=wikiOn()};
$('wiki').checked=wikiOn();$('wiki').onchange=()=>HD.setWiki($('wiki').checked);watchers.push(k=>{if(k==='settings')$('wiki').checked=wikiOn()});
