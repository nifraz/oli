/* ---- favourites and play counts ---- */
let fav=new Set(HD.store.get('fav',[]));
HD.favourite=s=>{if(HD.store.change('fav',f=>f.includes(s.i)?f.filter(i=>i!==s.i):[...f,s.i],[]).includes(s.i))for(const b of document.querySelectorAll('.hrt'))if(b.song===s)pop(b.firstChild)};
const heart=(s,par)=>{const b=put(el('button',null,par,'ic hrt'),'heart','Favourite');b.song=s;b.setAttribute('aria-pressed',fav.has(s.i));b.onclick=()=>HD.favourite(s);return b};
watchers.push(k=>{if(k==='fav'){fav=new Set(HD.store.get('fav',[]));spoil('h');if(HD.query.source.name==='Favourites')reread(true);for(const b of document.querySelectorAll('.hrt'))if(b.song)b.setAttribute('aria-pressed',fav.has(b.song.i))}});
/* ---- ratings, 1 to 5 ---- */
let rate=HD.store.get('rate',{});
const setRates=want=>HD.store.change('rate',old=>{const r={...old};for(const[i,n]of want)n?r[i]=n:delete r[i];return r},{});
/* a change to many songs can be undone: one stray key is enough to make it */
HD.rate=(ss,n)=>{const had=ss.map(s=>[s.i,rate[s.i]]);setRates(ss.map(s=>[s.i,n]));if(ss.length>1)HD.say(n?'Rated '+many(ss.length,'song')+'.':'Took the rating off '+many(ss.length,'song')+'.',()=>setRates(had))};
HD.love=(ss,on)=>{const ids=ss.map(s=>s.i).filter(i=>fav.has(i)!==on),set=(ids,on)=>{const all=new Set(ids);HD.store.change('fav',f=>on?[...new Set([...f,...ids])]:f.filter(i=>!all.has(i)),[])};set(ids,on);
  if(ids.length>1)HD.say(on?'Added '+many(ids.length,'song')+' to favourites.':'Removed '+many(ids.length,'song')+' from favourites.',()=>set(ids,!on))};
/* clicking the star a song already has takes its rating away */
const stars=(s,par)=>{const e=el('span',null,par,'st');e.paint=()=>{const n=rate[s.i]||0;e.replaceChildren();for(let i=1;i<=5;i++){const b=el('button',i<=n?'★':'☆',e,i<=n?'y':'');b.tabIndex=-1;b.setAttribute('aria-label',i+(i>1?' stars':' star'));b.onclick=()=>{HD.rate([s],i===n?0:i);if(i!==n)[...e.children].slice(0,i).forEach((x,k)=>pop(x,k*35))}}};e.paint();return e};
watchers.push(k=>{if(k==='rate'){rate=HD.store.get('rate',{});spoil('r');delete groupCache.rate;if(uses('rate'))seen=null;HD.refresh('filter',...uses('rate')?['songs','albums']:[]);for(const e of document.querySelectorAll('.st'))e.paint?.()}});
/* ---- play counts: [times, last time] ---- */
let plays=HD.store.get('plays',{});
watchers.push(k=>{if(k==='plays'){plays=HD.store.get('plays',{});spoil('pl');spoil('last')}});
/* ---- skips ---- how often a song was left before it counted as played. Each play takes one back. They count only where Oli chooses: in mixes, for DJs and in shuffle */
let skips=HD.store.get('skips',{});const chanceOf=s=>1/(1+(skips[s.i]||0)),setSkips=(s,n)=>HD.store.change('skips',o=>{const x={...o},v=Math.max(0,n(x[s.i]||0));if(v)x[s.i]=v;else delete x[s.i];return x},{});
const passedOver=()=>{if(cur&&!cur.gone&&!counted&&!unheard&&heard>=2)setSkips(cur,n=>n+1)};HD.on('played',s=>skips[s.i]&&setSkips(s,n=>n-1));
watchers.push(k=>{if(k==='skips'){skips=HD.store.get('skips',{});if(HD.query.source.name===SKIPPED)reread(true)}});
/* ---- playlists: each song keeps its title, so it can still be named if it leaves the library ---- */
const free=(name,taken)=>{let n=name,k=2;while(taken.some(x=>x.name===n))n=name+' ('+k+++')';return n};
const keep=s=>({id:s.i,t:s.t,a:s.a}),editList=(name,fn)=>HD.store.change('lists',ls=>ls.map(l=>l.name===name?fn(l):l),[]);
const back=e=>HD.byId.get(e.id)||{i:e.id,t:e.t,a:e.a,gone:true};
HD.addToList=(name,ss)=>{const add=ss.map(keep);HD.store.change('lists',ls=>ls.some(l=>l.name===name)?ls.map(l=>l.name===name?{...l,songs:[...l.songs,...add]}:l):[...ls,{name,songs:add}],[])};
HD.moveInList=(name,from,to)=>editList(name,l=>{const songs=[...l.songs];songs.splice(to,0,...songs.splice(from,1));return{...l,songs}});
HD.removeFromList=(name,places)=>{const out=new Set(places);editList(name,l=>({...l,songs:l.songs.filter((_,i)=>!out.has(i))}))};
const newList=async ss=>{const typed=(await HD.ask('Name of the new playlist','New playlist'))?.trim();if(!typed)return;const name=free(typed,HD.store.get('lists',[]));HD.addToList(name,ss);HD.say('Made the playlist '+name+(ss.length?' with '+many(ss.length,'song'):'')+'.')};
/* a playlist goes to other people and programs, so the token of the server stays out of it */
const bareUrl=u=>{const x=new URL(u,location.href);x.searchParams.delete('token');return x.href};
HD.saveM3u8=name=>{HD.save(name.replace(/[\\/:*?"<>|]/g,'_')+'.m3u8',HD.m3u8(name));if(HD.source.kind==='http'&&HD.source.token)HD.say('This server asks for a token, and the file does not have it. Other players need it to play these songs.')};
/* the file lands in Downloads, so it needs full paths on file:// or relative/stream paths online */
HD.m3u8=name=>{const l=HD.store.get('lists',[]).find(l=>l.name===name),tidy=t=>t.replace(/\s+/g,' ');let out='#EXTM3U\n';
  if(IS_FILE){let base=decodeURIComponent(location.pathname).replace(/[^/]*$/,'');const win=/^\/[A-Za-z]:/.test(base)||location.host;if(win)base=location.host?'//'+location.host+base:base.slice(1);
    for(const s of l.songs.map(back))if(!s.gone){const path=base+within(s.al,s.f);out+='#EXTINF:'+(s.d||-1)+','+tidy((s.a.length?s.a.join(', ')+' - ':'')+s.t)+'\n'+(win?path.replaceAll('/','\\'):path)+'\n'}return out}
  for(const s of l.songs.map(back))if(!s.gone){const path=HD.source.kind==='http'?bareUrl(HD.source.rawUrl(within(s.al,s.f))):within(s.al,s.f);out+='#EXTINF:'+(s.d||-1)+','+tidy((s.a.length?s.a.join(', ')+' - ':'')+s.t)+'\n'+path+'\n'}return out};
HD.save=(name,text)=>{const a=el('a');a.href=URL.createObjectURL(new Blob([text],{type:'application/octet-stream'}));a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000)};

/* ---- export and import ---- */
const OLDVIEWS=['albums','songs','a','c','l','y','g','folders','lists','smart'],EMPTY={fav:[],plays:{},lists:[],smart:[],rate:{},rules:[],presets:[],phones:[],log:[],timed:{},marks:{},skips:{},mood:{},names:{},tops:{},drills:{},daily:{},tonic:{},mute:{}};
const text=x=>typeof x==='string',listOf=(x,ok)=>Array.isArray(x)&&x.every(ok),mapOf=(x,ok)=>!!x&&typeof x==='object'&&!Array.isArray(x)&&Object.values(x).every(ok),numbers=x=>listOf(x,Number.isFinite);
const SHAPE={fav:x=>listOf(x,text),plays:x=>mapOf(x,v=>numbers(v)&&v.length===2),lists:x=>listOf(x,l=>l&&text(l.name)&&listOf(l.songs,s=>s&&text(s.id)&&text(s.t)&&listOf(s.a,text))),
  smart:x=>listOf(x,l=>l&&text(l.name)&&OLDVIEWS.includes(l.view)&&text(l.sort)&&text(l.q)&&[l.pick,l.not].every(o=>o==null||mapOf(o,p=>listOf(p,text)))),rate:x=>mapOf(x,n=>[1,2,3,4,5].includes(n)),
  rules:x=>listOf(x,r=>r&&text(r.name)&&listOf(r.when,w=>w&&text(w.f)&&text(w.op))),presets:x=>listOf(x,p=>p&&text(p.name)&&levels(p.bands)),phones:x=>listOf(x,goodPhones),log:x=>listOf(x,e=>Array.isArray(e)&&e.length===3&&Number.isFinite(e[0])&&text(e[1])&&Number.isFinite(e[2])),timed:x=>mapOf(x,o=>o&&Number.isFinite(o.n)&&listOf(o.at,t=>t===null||Number.isFinite(t))),marks:x=>mapOf(x,l=>listOf(l,e=>Array.isArray(e)&&e.length===2&&(e[0]===null||Number.isFinite(e[0]))&&text(e[1]))),skips:x=>mapOf(x,n=>Number.isInteger(n)&&n>0),mood:x=>mapOf(x,v=>numbers(v)&&v.length===2),tops:x=>mapOf(x,Number.isFinite),drills:x=>mapOf(x,l=>listOf(l,p=>Array.isArray(p)&&p.length===4&&numbers([p[0],p[1],p[3]])&&p[0]>=0&&p[1]>p[0]&&text(p[2])&&p[3]>=50&&p[3]<=125)),daily:x=>mapOf(x,l=>listOf(l,p=>listOf(p,text)&&p.length===2)),tonic:x=>mapOf(x,n=>Number.isInteger(n)&&n>=0&&n<12),names:x=>mapOf(x,v=>v&&(v.no===1||text(v.to))),mute:x=>mapOf(x,v=>v&&text(v.t)),
  ui:x=>x==null||goodUI(x),eq:x=>x==null||typeof x==='object'&&numbers(x.bands)};
HD.exportData=()=>{flushUI();return{app:'hd-player',v:2,made:new Date().toISOString(),...Object.fromEntries(KEEP.map(k=>[k,HD.store.get(k,EMPTY[k])])),ui:HD.store.get(UIKEY,null),eq:HD.store.get('eq',null),look:lookOf(HD.store.get('settings',{}))}};
/* ---- the look in a copy ---- only what is known, and as it should be. Panels, the bar, the live view and the skin of one's own are read with care each time (paneRead and others), so of those only the kind counts here */
const among=(...all)=>v=>all.includes(v),LOOKRIGHT={simple:among(true,false),skinage:among(true,false),black:among(true,false),letterStrip:among(true,false),tinted:among(true,false),singpic:among(true,false),wavebar:among(true,false),skin:v=>Object.hasOwn(SKINS,v),skinletters:among('all','titles','none'),skinpattern:among('none','soft','strong'),acc:v=>v==='cover'||Number.isInteger(v)&&v>=0&&v<ACCENTS.length,hue:v=>v>=0&&v<360,theme:among('','light','dark'),light:among('off','soft','whole'),
  corner:v=>Object.hasOwn(CORNERS,v),contrast:among('normal','more'),row:v=>v>=22&&v<=46,fs:v=>v>=11&&v<=17,start:among('home','last'),visual:text,viz:text,stage:text,letters:among('own','latin','both'),keys:x=>mapOf(x,text),menuoff:x=>listOf(x,text),baroff:x=>listOf(x,text),looks:x=>listOf(x,isMap),mini:x=>numbers(x)&&x.length===2,waveh:Number.isFinite,skinown:isMap,panels:isMap,bar:isMap,live:isMap};
const goodLook=x=>!isMap(x)?{}:Object.fromEntries(Object.entries(lookOf(x)).filter(([k,v])=>LOOKRIGHT[k]?.(v)));
const setLook=(look,ui)=>{flushUI();HD.store.change('settings',s=>({...notLook(s),...goodLook(look)}),{});if(ui===null||goodUI(ui))HD.store.put(UIKEY,ui);HD.relook()};
/* a file may have a look too. Does one want it? Nobody is asked when it is the one that is here, or when nothing was chosen here yet */
const lookKey=(look,ui)=>JSON.stringify([Object.entries(look).sort((p,q)=>p[0]<q[0]?-1:1),goodUI(ui)?[ui.layouts,ui.cols,ui.tile]:null]);
HD.askLook=async data=>{if(data?.app!=='hd-player'||!isMap(data.look))return undefined;flushUI();const here=goodLook(HD.store.get('settings',{})),ui=HD.store.get(UIKEY,null);if(lookKey(here,ui)===lookKey(goodLook(data.look),data.ui))return false;
  if(!Object.keys(here).some(k=>k!=='start')&&(!goodUI(ui)||JSON.stringify(ui.layouts)===JSON.stringify(standard())))return true;const said=await dialog('This copy also has a look. Use it here?',null,['Use it','Keep mine']);return said&&said==='Use it'};
/* {song: [how often it is in a log, when it was there last]} */
const logCount=l=>{const n=new Map();for(const[t,i]of l){const x=n.get(i);if(x){x[0]++;if(t>x[1])x[1]=t}else n.set(i,[1,t])}return n};
/* the play counts of two that come together. A play that both know from their logs counts once and all others in the logs count, so 3 on the phone and 5 on the computer are 8. Of the plays without a note of when, which both may have, only the larger number counts */
const bothPlays=(p,log,q,log2)=>{const o={...p},a=logCount(log),b=logCount(log2),all=logCount(new Map([...log,...log2].map(e=>[e[0]+'|'+e[1],e])).values());
  for(const k of new Set([...Object.keys(q),...b.keys()])){const x=p[k]||[0,0],y=q[k]||[0,0];const z=all.get(k)||[0,0];o[k]=[Math.max(x[0]-(a.get(k)?.[0]||0),y[0]-(b.get(k)?.[0]||0),0)+z[0],Math.max(x[1],y[1],z[1])]}return o};
/* playlists that are shared are not only one's own, so an import does not replace them. One that is in the file too is not there twice */
const sharedStay=(had,file,add)=>{const here=had.filter(l=>l.shared),out=(add||[]).filter((_,i)=>!here.some(l=>l.shared.id===file?.[i]?.shared?.id));for(const l of here)out.push({...l,name:free(l.name,out)});return out};
/* "Replace" leaves alone what an older file does not know about */
/* look: true takes the look of the file with its layouts, and false leaves both alone. Without it, "Replace" takes them */
HD.importData=(data,mode,look=mode==='replace')=>{if(!data||data.app!=='hd-player')return'This is not a player export, so nothing was imported.';if(data.v>2)return'This file comes from a newer version of the player, so nothing was imported.';
  const d={};for(const k in SHAPE){d[k]=data[k]??EMPTY[k]??null;if(!SHAPE[k](d[k]))return'This file is damaged, so nothing was imported.'}
  d.lists=d.lists.map(l=>({name:l.name,songs:l.songs.map(s=>({id:s.id,t:s.t,a:s.a}))}));
  if(mode==='replace'){const old=['fav','plays','lists','smart'];for(const k of KEEP)if(old.includes(k)||k in data)HD.store.change(k,had=>k==='lists'?sharedStay(had||[],data.lists,d.lists):d[k]);if('eq'in data){HD.store.put('eq',d.eq);readEq()}if('ui'in data&&!isMap(data.look)){HD.store.put(UIKEY,d.ui);HD.ui.reload()}}
  else{const join=body=>(old,add)=>{const out=[...old],plain=n=>n.replace(/ \(\d+\)$/,'');for(const l of add)if(!out.some(o=>plain(o.name)===plain(l.name)&&body(o)===body(l)))out.push({...l,name:free(l.name,out)});return out},but=l=>{const{name,...rest}=l;return JSON.stringify(Object.entries(rest).sort())};
    HD.store.change('fav',f=>[...new Set([...f,...d.fav])],[]);HD.store.change('rate',r=>({...d.rate,...r}),{});HD.store.change('plays',p=>bothPlays(p,HD.store.get('log',[]),d.plays,d.log),{});
    HD.store.change('lists',ls=>join(l=>l.songs.map(s=>s.id).join())(ls,d.lists),[]);HD.store.change('smart',ls=>join(l=>JSON.stringify([l.view,l.sort,l.q,l.pick,l.not,l.both]))(ls,d.smart),[]);for(const k of['rules','presets','phones'])HD.store.change(k,ls=>join(but)(ls,d[k]),[]);for(const k of['timed','mood','names','tops','daily','tonic','mute'])HD.store.change(k,t=>({...d[k],...t}),{});HD.store.change('skips',o=>{const x={...o};for(const i in d.skips)x[i]=Math.max(x[i]||0,d.skips[i]);return x},{});HD.store.change('marks',m=>{const o={...m};for(const i in d.marks){const had=o[i]||[];o[i]=inPlace([...had,...d.marks[i].filter(e=>!had.some(x=>sameSpot(x[0],e[0])))])}return o},{});
    HD.store.change('drills',m=>{const o={...m};for(const i in d.drills){const had=o[i]||[];o[i]=[...had,...d.drills[i].filter(p=>!had.some(x=>x[0]===p[0]&&x[1]===p[1]))]}return o},{});
    HD.store.change('log',l=>[...new Map([...d.log,...l].map(e=>[e[0]+e[1],e])).values()].sort((p,q)=>p[0]-q[0]),[])}
  if(look&&isMap(data.look))setLook(data.look,'ui'in data?d.ui:undefined);
  const rated=Object.keys(d.rate).length;return'Imported '+many(d.fav.length,'favourite')+(rated?', '+many(rated,'rating'):'')+', '+many(d.lists.length,'playlist')+', '+many(d.smart.length,'saved search').replace(/searchs$/,'searches')+' and plays for '+many(Object.keys(d.plays).length,'song')+'.'};
HD.importFile=async file=>{if(/\.m3u8?$/i.test(file.name))return HD.importM3u8([file]);let data=null;try{data=JSON.parse(await file.text())}catch(e){}let mode='merge';if(data?.app==='hd-player'){mode=await dialog('Add to what you have here, or replace it?',null,['Add','Replace']);if(!mode)return}
  const look=await HD.askLook(data);if(look===null)return;const before=HD.exportData(),said=HD.importData(data,mode==='Replace'?'replace':'merge',look);HD.say(said,said.startsWith('Imported')?()=>HD.importData(before,'replace'):null)};
const pad=n=>String(n).padStart(2,'0'),exportNow=()=>{const d=new Date();HD.save('hd-player-'+d.getFullYear()+'-'+pad(d.getMonth()+1)+'-'+pad(d.getDate())+'.json',JSON.stringify(HD.exportData()));HD.store.put('exportedAt',Math.floor(Date.now()/1000));HD.store.put('changedAt',null);$('remind').hidden=true};
$('export').onclick=$('remindyes').onclick=exportNow;$('import').onclick=()=>$('file').click();$('file').onchange=()=>{const f=$('file').files[0];$('file').value='';if(f)HD.importFile(f)};
$('remindno').onclick=()=>{setSetting('snooze',Date.now()/1000);$('remind').hidden=true};
{const now=Date.now()/1000,month=30*86400,c=HD.store.get('changedAt'),x=HD.store.get('exportedAt');$('remind').hidden=!!PROFILE||!c||now-(x||c)<=month||now-setting('snooze',0)<7*86400}
