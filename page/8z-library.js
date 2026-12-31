/* ---- playlists from .m3u8 files ---- other programs write the path as it is on their computer, so a song is found by the end of its path: the more folders fit, the better. Then by the title and the singers that the line above it names */
const pathKey=p=>HD.fold(p.normalize('NFC')).replace(/\s+/g,' ');
HD.readM3u8=text=>{const out=[];let name='',info=null;for(const raw of text.replace(/^\ufeff/,'').split(/\r\n|\r|\n/)){const l=raw.trim();if(!l)continue;
    if(l[0]==='#'){let m;if((m=/^#PLAYLIST:(.+)/i.exec(l)))name=m[1].trim();else if((m=/^#EXTINF:\s*(-?[\d.]+)[^,]*,(.*)/i.exec(l)))info={d:+m[1],text:m[2].trim()};continue}
    let path=l,id='';if(/^[a-z][a-z\d+.-]+:\/\//i.test(l)){try{const u=new URL(l);id=u.searchParams.get('id')||'';path=u.pathname}catch(e){path=l.replace(/[?#].*$/,'')}try{path=decodeURIComponent(path)}catch(e){}}
    out.push({path:path.replaceAll('\\','/').replace(/^\/stream\//,'/'),id,...info});info=null}return{name,songs:out}};
const m3uFinder=()=>{const files=new Map(),words=new Map(),put_=(m,k,s)=>{const l=m.get(k);l?l.push(s):m.set(k,[s])};
  for(const s of HD.songs){put_(files,pathKey(s.f.split('/').pop()),s);put_(words,HD.fold(s.t),s)}
  return e=>{if(e.id&&HD.byId.get(e.id))return HD.byId.get(e.id);const parts=e.path.split('/').filter(p=>p&&p!=='.').map(pathKey);let best=null,most=0,even=false;
    for(const s of files.get(parts.at(-1))||[]){const own=within(s.al,s.f).split('/').map(pathKey);let n=0;while(n<own.length&&n<parts.length&&own.at(-1-n)===parts.at(-1-n))n++;if(n>most){best=s;most=n;even=false}else if(n===most)even=true}
    const near=s=>!(e.d>0)||!s.d||Math.abs(s.d-e.d)<=3,said=e.text||'',cut=said.indexOf(' - '),by=cut>0?HD.fold(said.slice(0,cut)):'',title=HD.fold(cut>0?said.slice(cut+3):said);
    /* "01.flac" is in many albums, so a file name alone has to be the only one, or has to be as long as the list says */
    if(best&&(most>1&&!even||most===1&&!even&&near(best)))return best;
    const same=(words.get(title)||[]).filter(near),sung=same.filter(s=>by&&s.a.some(a=>by.includes(HD.fold(a))));return title?sung[0]||(!by&&same.length===1?same[0]:null)||(even&&near(best)&&HD.fold(best.t)===title?best:null):null}};
HD.importM3u8=async files=>{if(!HD.songs.length)return HD.say('Open your library first. The playlist needs its songs.');const find=m3uFinder(),made=[],lost=[];let found=0;
  for(const f of files){const buf=await f.arrayBuffer();let text;try{text=new TextDecoder('utf-8',{fatal:true}).decode(buf)}catch(e){text=new TextDecoder('windows-1252').decode(buf)}
    const l=HD.readM3u8(text),ss=[];for(const e of l.songs){const s=find(e);s?ss.push(s):lost.push(e.text||e.path.split('/').pop())}if(!ss.length)continue;found+=ss.length;
    const name=free(l.name||f.name.replace(/\.m3u8?$/i,'')||'Playlist',HD.store.get('lists',[]));HD.addToList(name,ss);made.push(name)}
  const missing=lost.length?' '+many(lost.length,'song')+(lost.length>1?' are':' is')+' not in your library: '+lost.slice(0,3).join(', ')+(lost.length>3?' and more.':'.'):'';
  if(!made.length)return HD.say(lost.length?'None of these songs is in your library.':'There are no songs in '+(files.length>1?'these files':'this file')+'.');
  HD.say('Made the playlist'+(made.length>1?'s ':' ')+list(made)+' with '+many(found,'song')+'.'+missing,()=>{const out=new Set(made);HD.store.change('lists',ls=>ls.filter(l=>!out.has(l.name)),[])})};

/* ---- the check-up ---- for whoever looks after the files. With profiles that is the owner of the server */
const CHECKSHEET=$('check'),mayCheck=()=>!!LIB&&(!HD.source.profiles||!!HD.source.owner);
const CHECKSAID={'There twice':'The same title, singers and length','Sound cut off early':'FLAC files with nothing above 17 kHz. Most were made from an MP3','Without a cover':'No picture in the folder of the album','Without a year':'They are missing under Decade and in On this day','Without a composer':'They are missing under Composer','Without a singer':'They are missing under Singer','Without ReplayGain':'They are levelled by measuring, when they play'};
HD.checkUp=()=>{if(!mayCheck())return;const box=CHECKSHEET.querySelector('.checks');box.replaceChildren();for(const[name,of]of Object.entries(CHECKS)){const ss=of(),n=ss.length,albums=new Set(ss.map(s=>s.al)).size,row=el('div',null,box,'ln'),t=el('span',null,row);el('b',name,t);el('br',null,t);el('span',n?CHECKSAID[name]:'None',t,'m s');
    if(name==='Sound cut off early'){const all=canMeasure(),had=all.filter(s=>s.i in soundEnds).length;if(had<all.length){t.lastChild.textContent=(n?CHECKSAID[name]+'. ':'')+(had?count(had)+' of '+many(all.length,'song')+' measured':'Not measured yet');const m=el('button',scanMood.on?'Stop':'Measure',row,'btn');m.setAttribute('aria-label',m.textContent+', sound cut off early');m.onclick=()=>{if(scanMood.on)scanMood.stop();else scanMood.start();setTimeout(HD.checkUp,300)};if(!n)continue;row.style.gridTemplateColumns='minmax(0,1fr) auto auto'}}
    if(!n){row.append(ic('check'));continue}const b=el('button',name==='Without a cover'||name==='Without a year'?many(albums,'album'):many(n,'song'),row,'btn');b.setAttribute('aria-label',b.textContent+', '+name.toLowerCase());b.onclick=()=>{CHECKSHEET.close();HD.setSource({kind:'smart',name});need('songs')}}
  {const n=HD.sameNames().length,had=Object.values(saidNames).filter(x=>x.to).length,row=el('div',null,box,'ln'),t=el('span',null,row);el('b','Names spelled in two ways',t);el('br',null,t);el('span',n||had?'They count as two people until you say that they are one'+(had?'. '+had+' joined by you':''):'None',t,'m s');if(!n&&!had)row.append(ic('check'));else{const b=el('button',n?many(n,'name'):'Look…',row,'btn');b.setAttribute('aria-label',b.textContent+', names spelled in two ways');b.onclick=()=>HD.openNames()}}
  for(const d of document.querySelectorAll('dialog[open]'))if(d!==CHECKSHEET)d.close();if(!CHECKSHEET.open)CHECKSHEET.showModal()};
$('checkx').onclick=()=>CHECKSHEET.close();$('checkb').onclick=()=>HD.checkUp();
$('checksave').onclick=()=>HD.save('oli-check-up.txt',Object.entries(CHECKS).map(([name,of])=>{const ss=of();return name+' ('+ss.length+')\n'+ss.map(s=>'  '+within(s.al,s.f)).join('\n')}).join('\n\n')+'\n');
HD.onLibrary(()=>{$('checkln').hidden=!mayCheck()});
