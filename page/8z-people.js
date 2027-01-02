/* ---- people at a shared server ---- serve.py --profiles gives each listener a profile (people.py). What they make is kept in this browser as ever, in a place of its own (PROFILE in 1-core.js),
   and goes from there to the server and to their other devices. So it works away from home too, and catches up later */
const baseNow=()=>HD.source.kind==='http'?HD.source.base||'':null,meHere=()=>{const b=baseNow();return b===null?null:whos()[b]||null};
const setWho=(base,w)=>HD.store.change('who',()=>{const all={...whos()};if(w)all[base]=w;else delete all[base];return all});
const deviceName=()=>{const u=navigator.userAgent,on=/iPad/.test(u)?'iPad':/iPhone/.test(u)?'iPhone':/Android/.test(u)?'Android':/Windows/.test(u)?'Windows':/Mac/.test(u)?'Mac':/CrOS/.test(u)?'ChromeOS':/Linux/.test(u)?'Linux':'';
  return(/Edg/.test(u)?'Edge':/Firefox/.test(u)?'Firefox':/Chrome|CriOS/.test(u)?'Chrome':/Safari/.test(u)?'Safari':'Browser')+(on?' on '+on:'')};
/* asks the server. An error has its status, and "wait" when one may only try again after so many seconds */
async function askServer(what,said={},key=meHere()?.key){const s=HD.source,r=await fetch(withToken((s.base||'')+'/api/people/'+what,s.token),{method:'POST',headers:{'Content-Type':'application/json',...fetchHeaders(s.token,key)},body:JSON.stringify(said)});
  let out={};try{out=await r.json()}catch(e){}if(!r.ok)throw Object.assign(Error(out.error||'HTTP '+r.status),{status:r.status,wait:out.wait||0});return out}

/* ---- keeping devices the same ---- What is saved is seen as records, kind and key: a heart, a rating, a playlist by its name, a play. "known" is what this device and the server agree on, and "when" has what was changed here since, with the time.
   The server takes changes only from a device that knows all the others. Else that one hears them first, puts both together (agree3), and comes again.
   Play counts are not sent as numbers, which two devices could not add up: the plays themselves are, and "base" holds those of which nobody knows when they were */
const sync=HD.sync={state:'off',after:3000,every:120000,rev:0,known:{},when:{},offset:0,running:null,again:false,timer:0,db:null,ready:false};
const same_=(a,b)=>a===b||typeof a==='object'&&typeof b==='object'&&JSON.stringify(a??null)===JSON.stringify(b??null);
const byName_=k=>({take:()=>new Map(HD.store.get(k,[]).map(({name,...r})=>[name,r])),put:m=>HD.store.change(k,()=>[...m].map(([name,r])=>({name,...r})))});
const byId_=k=>({take:()=>new Map(Object.entries(HD.store.get(k,{}))),put:m=>HD.store.change(k,()=>Object.fromEntries(m))});
const SYNCED={fav:{take:()=>new Map(HD.store.get('fav',[]).map(i=>[i,1])),put:m=>HD.store.change('fav',()=>[...m.keys()])},lists:{take:()=>new Map(HD.store.get('lists',[]).filter(l=>!l.shared).map(({name,...r})=>[name,r])),
    /* those that are shared come from elsewhere (8z-shared.js), and give way when one's own has their name */
    put:m=>HD.store.change('lists',old=>{const all=[...m].map(([name,r])=>({name,...r}));for(const l of old)if(l.shared)all.push({...l,name:free(l.name,all)});return all},[])},smart:byName_('smart'),rules:byName_('rules'),presets:byName_('presets'),phones:byName_('phones'),rate:byId_('rate'),timed:byId_('timed'),marks:byId_('marks'),skips:byId_('skips'),mood:byId_('mood'),names:byId_('names'),tops:byId_('tops'),drills:byId_('drills'),daily:byId_('daily'),tonic:byId_('tonic'),mute:byId_('mute'),
  log:{take:()=>new Map(HD.store.get('log',[]).map(e=>[e[0]+'|'+e[1],e[2]]))},
  base:{take:()=>{const n=logCount(HD.store.get('log',[])),all=HD.store.get('plays',{}),m=new Map();for(const i in all){const[k,at]=n.get(i)||[0,0],b=all[i][0]-k;if(b>0)m.set(i,[b,!at||all[i][1]>at+7200?all[i][1]:sync.known.base?.get(i)?.[1]??0])}return m}}};
/* the plays, from both. ids: the songs that something came for */
const putPlays=(log,base,ids)=>{const l=[...log].map(([k,s])=>{const n=k.indexOf('|');return[+k.slice(0,n),k.slice(n+1),s]}).sort((p,q)=>p[0]-q[0]),n=logCount(l);
  HD.store.change('log',old=>{const had=new Map(old.map(e=>[e[0]+'|'+e[1],e]));return l.map(e=>{const o=had.get(e[0]+'|'+e[1]);return o&&o[2]===e[2]?o:e})},[]);
  HD.store.change('plays',p=>{const o={...p};for(const i of ids){const[k,at]=n.get(i)||[0,0],b=base.get(i)||[0,0];if(k+b[0])o[i]=[k+b[0],Math.max(at,b[1],o[i]?.[1]||0)];else delete o[i]}return o},{})};
/* does one record look as it should? What does not is left out, or it could stop the page */
const right_=(k,key,v)=>{try{return v===null||(k==='log'?/^-?[\d.]+\|/.test(key)&&Number.isFinite(v):k==='base'?SHAPE.plays({[key]:v}):k==='fav'?v===1:['lists','smart','rules','presets','phones'].includes(k)?!!v&&typeof v==='object'&&SHAPE[k]([{...v,name:key}]):SHAPE[k]({[key]:v}))}catch(e){return false}};
/* what both changed since they last agreed on o. A list keeps what either has added, and loses what either took out. id tells its entries apart, and one that is there twice counts as two */
const both3=(o,a,b,id)=>{const ids=l=>{const n=new Map();return l.map(x=>{const k=id(x),c=(n.get(k)||0)+1;n.set(k,c);return k+'#'+c})},had=new Set(ids(o)),A=ids(a),B=ids(b),inA=new Set(A),inB=new Set(B);
  return[...a.filter((_,i)=>inB.has(A[i])||!had.has(A[i])),...b.filter((_,i)=>!inA.has(B[i])&&!had.has(B[i]))]};
const agree3=(k,o,mine,theirs,newer)=>k==='log'?mine===null||theirs===null?newer?mine:theirs:Math.max(mine,theirs):k==='base'?!mine?theirs:!theirs?mine:[Math.max(mine[0],theirs[0]),Math.max(mine[1],theirs[1])]:
  k==='lists'?!mine?theirs:!theirs?mine:{...theirs,songs:both3(o?.songs||[],mine.songs,theirs.songs,x=>x.id)}:k==='marks'?(l=>l.length?inPlace(l):null)(both3(o||[],mine||[],theirs||[],x=>x[0]+'|'+x[1])):newer?mine:theirs;

{const kinds=Object.keys(SYNCED),now=()=>Date.now()/1000+sync.offset;
  const open=()=>new Promise((done,no)=>{const q=indexedDB.open('olisync',1);q.onupgradeneeded=()=>{q.result.createObjectStore('known');q.result.createObjectStore('state')};q.onerror=()=>no(q.error);q.onsuccess=()=>{q.result.onversionchange=()=>q.result.close();done(q.result)}});
  const inDb=(mode,work)=>new Promise((done,no)=>{const t=sync.db.transaction(['known','state'],mode);let out;t.oncomplete=()=>done(out);t.onabort=t.onerror=()=>no(t.error);out=work(t.objectStore('known'),t.objectStore('state'))}),range=p=>IDBKeyRange.bound([p],[p,[]]);
  const paint=(state,why='')=>{if(sync.state===state&&sync.why===why)return;sync.state=state;sync.why=why;HD.paintWho?.()};
  /* what was changed here since. A thing that is gone counts only when it went while Oli was open (gone): one that is missing at the start was lost by the browser, and nobody meant that */
  const look_=(k,gone)=>{const cur=SYNCED[k].take(),known=sync.known[k],w=sync.when[k];
    for(const[key,v]of cur)if(!same_(v,known.get(key))){const old=w.get(key);if(!old||!same_(old[1],v))w.set(key,[now(),v])}else w.delete(key);
    for(const key of known.keys())if(!cur.has(key)&&!w.has(key)&&gone)w.set(key,[now(),null]);
    for(const key of w.keys())if(!cur.has(key)){if(!known.has(key))w.delete(key);else if(w.get(key)[1]!==null)w.set(key,[now(),null])}return cur};
  const saveWhen=()=>{if(sync.db)inDb('readwrite',(_,s)=>s.put(sync.when,[PROFILE,'when'])).catch(()=>{})};
  const touched=new Set();let soon=0;
  const lookNow=()=>{clearTimeout(soon);soon=0;if(!sync.ready||!touched.size)return;for(const k of touched)look_(k,true);touched.clear();saveWhen()};
  watchers.push(k=>{if(!PROFILE||!sync.ready)return;for(const x of k==='plays'||k==='log'?['log','base']:SYNCED[k]?[k]:[])touched.add(x);clearTimeout(soon);soon=setTimeout(()=>{lookNow();if(kinds.some(k=>sync.when[k].size))sync.soon()},200)});

  /* takes in what came. Gives what the server and this device now agree on */
  const take=changes=>{const of=new Map();for(const[k,key,v,at]of changes)if(SYNCED[k]&&right_(k,key,v)){if(!of.has(k))of.set(k,[]);of.get(k).push([key,v,at])}
    const put=[],plays_=of.has('log')||of.has('base'),cur={};for(const k of new Set([...of.keys(),...plays_?['log','base']:[]]))cur[k]=look_(k,true);const ids=new Set();
    for(const[k,l]of of){const m=cur[k],w=sync.when[k],known=sync.known[k];for(const[key,v,at]of l){const mine=m.get(key)??null,o=known.get(key)??null;let got=v;
        if(w.has(key)&&!same_(mine,v)){if(k==='lists'&&o===null&&mine&&v){/* two of one name that never were the same one: both stay */const other=free(key,[...m.keys(),...l.map(x=>x[0])].map(name=>({name})));m.set(other,mine);w.set(other,[now(),mine])}else got=agree3(k,o,mine,v,w.get(key)[0]>at)}
        if(got===null)m.delete(key);else m.set(key,got);if(v===null)known.delete(key);else known.set(key,v);if(same_(got,v))w.delete(key);else w.set(key,[w.get(key)?.[0]??now(),got]);
        put.push([k,key,v]);if(k==='base')ids.add(key);else if(k==='log')ids.add(key.slice(key.indexOf('|')+1))}}
    if(plays_)putPlays(cur.log,cur.base,ids);for(const k of of.keys())SYNCED[k].put?.(cur[k]);return put};
  /* on the disk only after what it speaks of: the other way round, a page that closes in between would take what is missing for something that was thrown away */
  const agreed=async put=>{const p=PROFILE;await logs.saved;if(p!==PROFILE)return;await inDb('readwrite',(o,s)=>{for(const[k,key,v]of put)if(v===null)o.delete([p,k,key]);else o.put(v,[p,k,key]);s.put(sync.rev,[p,'rev']);s.put(sync.when,[p,'when'])})};

  /* something else that is kept for this profile */
  sync.keep=(k,v)=>inDb('readwrite',(_,s)=>s.put(v,[PROFILE,k])).catch(()=>{});sync.kept=k=>inDb('readonly',(_,s)=>s.get([PROFILE,k])).then(q=>q.result);

  const load=async()=>{sync.db??=await open();const p=PROFILE;const[k,v,rev,when]=(await inDb('readonly',(o,s)=>[o.getAllKeys(range(p)),o.getAll(range(p)),s.get([p,'rev']),s.get([p,'when'])])).map(q=>q.result);if(p!==PROFILE)return;
    for(const x of kinds){sync.known[x]=new Map();sync.when[x]=when?.[x]instanceof Map?when[x]:new Map()}k.forEach((e,i)=>sync.known[e[1]]?.set(e[2],v[i]));sync.rev=rev||0;
    /* what is agreed on and yet not here, though nobody took it away, comes back */
    const lost=x=>[...sync.known[x]].filter(([key])=>!cur[x].has(key)&&!sync.when[x].has(key)),cur=Object.fromEntries(kinds.map(x=>[x,SYNCED[x].take()])),ids=new Set();
    for(const x of kinds){const l=lost(x);if(!l.length)continue;for(const[key,val]of l){cur[x].set(key,val);if(x==='base')ids.add(key);else if(x==='log')ids.add(key.slice(key.indexOf('|')+1))}SYNCED[x].put?.(cur[x])}if(ids.size)putPlays(cur.log,cur.base,ids);
    sync.ready=true;for(const x of kinds)look_(x,false);saveWhen()};

  /* a server from before 3.5 refuses all that comes when it does not know one kind of it. Those wait here until it is a newer one */
  const NEWER=['names','tops','drills','daily','tonic','mute'],goes=k=>HD.source.kinds?HD.source.kinds.includes(k):!NEWER.includes(k);
  const PARTS=2000,LONG=3e6;
  const once=async()=>{for(let n=0;n<200;n++){lookNow();const all=[];let long=0,more=false;for(const k of kinds.filter(goes))for(const[key,[at,v]]of sync.when[k]){if(key.length>400)continue;const size=typeof v==='object'?JSON.stringify(v).length:20;if(all.length&&(all.length>=PARTS||long+size>LONG)){more=true;break}long+=size;all.push([k,key,v,at])}
      const p=PROFILE,r=await askServer('sync',{since:sync.rev,changes:all});if(p!==PROFILE)return;if(Number.isFinite(r.now))sync.offset=r.now-Date.now()/1000;
      /* the server went back to an older copy of its data, so what this device has goes there once more */
      if(r.again){for(const k of kinds)sync.known[k].clear();sync.rev=0;await inDb('readwrite',(o,s)=>{o.delete(range(p));s.put(0,[p,'rev'])});for(const k of kinds)look_(k,false);continue}
      let put;if(r.done&&all.length){put=all.map(([k,key,v])=>[k,key,v]);for(const[k,key,v]of put){if(v===null)sync.known[k].delete(key);else sync.known[k].set(key,v);const w=sync.when[k].get(key);if(w&&same_(w[1],v))sync.when[k].delete(key)}}else put=take(r.changes);
      sync.rev=r.rev;await agreed(put);if(r.done&&!r.more&&!more)return}};
  /* now, or once more when it is at it already. Gives whether all is the same now */
  sync.now=()=>{if(!sync.ready||!PROFILE||baseNow()===null||whoAt({kind:'http',base:baseNow()})!==PROFILE)return Promise.resolve(false);clearTimeout(sync.timer);if(sync.running){sync.again=true;return sync.running}
    return sync.running=(async()=>{let ok=false;try{do{sync.again=false;await once();await sync.others()}while(sync.again);ok=true;sync.at=Date.now();paint('on')}
      catch(e){if(e.status===403){paint('out');signedOut()}else if(e.status===413||e.status===400)paint('full',e.message);else{paint('away');if(!e.status&&e.message!=='Failed to fetch'&&!/NetworkError|Load failed/.test(e.message))console.error('Oli could not put the devices together:',e)}}finally{sync.running=null}return ok})()};
  sync.soon=()=>{clearTimeout(sync.timer);sync.timer=setTimeout(sync.now,sync.after)};
  sync.start=()=>sync.begun=(async()=>{sync.ready=false;if(!PROFILE)return paint('off');await logs.ready;if(logs.plain)return paint('full','This browser has no database for it.');
    try{await load()}catch(e){return paint('full','This browser has no database for it.')}return sync.now()})();
  const back=()=>{if(sync.ready&&baseNow()!==null)sync.now()};document.addEventListener('visibilitychange',back);addEventListener('online',back);setInterval(()=>{if(!document.hidden)back()},sync.every)}

/* ---- who listens ---- */
const WHOSHEET=$('who'),whoPage=WHOSHEET.querySelector('.page'),whoTitle=$('whot');
const signedOut=()=>{const me=meHere();if(!me?.id)return;HD.notice('whoout','This device is signed out from the profile of '+me.name+'. What you change stays here.',['Sign in',()=>HD.openWho()],['Not now'])};
/* the first letter of a name in a circle, in a colour of its own */
const face=(name,par)=>{const e=el('span',[...name.trim()][0]?.toUpperCase()||'?',par,'face');let h=0;for(const c of name)h=(h*31+c.codePointAt())%360;e.style.setProperty('--fh_',h);e.setAttribute('aria-hidden','true');return e};
const whoSay=(par,t='',bad=true)=>{const e=par.querySelector('.whosay')||el('p','',par,'whosay m s');e.setAttribute('role','status');e.classList.toggle('bad_',bad&&!!t);e.textContent=t;return e};
const said_=e=>e.message==='Failed to fetch'||e.name==='TypeError'?'The server does not answer.':e.message+(e.wait?' ('+(e.wait>90?Math.ceil(e.wait/60)+' min':e.wait+' s')+').':/[.?!]$/.test(e.message)?'':'.');
/* a form that says what went wrong in its own place */
const whoForm=(par,go,f)=>{const form=el('form',null,par,'whoform');form.go=el('button',go,null,'btn go');form.onsubmit=async e=>{e.preventDefault();if(form.go.disabled)return;form.go.disabled=true;whoSay(form);try{await f()}catch(e){whoSay(form,said_(e));form.querySelector('input')?.select()}finally{form.go.disabled=false}};return form};
const field=(par,label,type='text',note='')=>{const l=el('label',null,par),i=el('input',null,(el('span',label,l),l));i.type=type;if(type==='password'){i.inputMode='numeric';i.maxLength=8;i.pattern='[0-9]{4,8}';i.autocomplete='off'}else{i.maxLength=40;i.autocomplete='off'}if(note)el('span',note,l,'m s');return i};
/* what this browser saved before there was a profile, if that has not gone along to one yet */
const ownHere=()=>{const p=PROFILE;if(p||HD.store.get('taken'))return 0;return ownSize()};
const ownWords=()=>{const n=HD.store.get('fav',[]).length,r=Object.keys(HD.store.get('rate',{})).length,l=HD.store.get('lists',[]).length,p=Object.values(HD.store.get('plays',{})).reduce((n,x)=>n+x[0],0);return list([n&&many(n,'favourite'),r&&many(r,'rating'),l&&many(l,'playlist'),p&&many(p,'play')].filter(Boolean))||'your data'};
/* goes on as this profile. The page opens anew, so that nothing of the one before is left on it */
const become=({key,me},take)=>{const base=baseNow();try{if(!take)sessionStorage.removeItem('oli:take');else sessionStorage.setItem('oli:take',me.id)}catch(e){}setWho(base,{id:me.id,name:me.name,key,owner:me.owner});HD.forgetFrame();location.reload()};
const justListen=()=>{const base=baseNow();HD.notice('whoout');if(PROFILE){setWho(base,{none:true});HD.forgetFrame();location.reload()}else{setWho(base,{...whos()[base],none:true});WHOSHEET.close();HD.paintWho()}};

HD.openWho=async()=>{const s=HD.source;if(baseNow()===null||!s.profiles)return;const me=meHere();whoTitle.textContent='Who is listening?';whoPage.replaceChildren();if(!WHOSHEET.open)WHOSHEET.showModal();
  let all;const wait=linesSoon(whoPage,'Asking the server…');try{const r=await fetch(withToken((s.base||'')+'/api/people',s.token),{headers:fetchHeaders(s.token)});if(!r.ok)throw Error('HTTP '+r.status);all=(await r.json()).people}catch(e){wait.remove();whoSay(whoPage,said_(e));return}
  wait.remove();const box=el('div',null,whoPage,'faces');
  for(const p of all){const b=el('button',null,box);face(p.name,b);el('span',p.name,b,'cut');if(p.pin)b.append(ic('lock'));b.setAttribute('aria-label',p.name+(p.pin?', with a PIN':''));if(p.id===PROFILE)b.setAttribute('aria-current','true');b.onclick=()=>p.id===PROFILE&&sync.state!=='out'?HD.whoIs():p.pin?enter(p):sign(p,'').catch(e=>whoSay(whoPage,said_(e)))}
  {const b=el('button',null,box,'new_'),f=el('span',null,b,'face');f.append(ic('plus'));el('span','New profile',b);b.onclick=()=>fresh()}
  el('p','A profile has your favourites, ratings, playlists and plays, on all your devices. Other listeners don’t see them.',whoPage,'m s');
  const foot=el('div',null,whoPage,'row foot'),just=el('button',PROFILE?'Go on without a profile':'Just listen',foot,'btn');just.onclick=justListen;just.tip='What you save stays in this browser';if(me?.id&&PROFILE)el('button','About '+me.name,foot,'btn').onclick=()=>HD.whoIs();(box.querySelector('[aria-current]')||box.firstChild).focus({preventScroll:true});
  const back=()=>{const b=el('button','Back',null,'btn');b.type='button';b.onclick=()=>HD.openWho();return b};
  /* what is in this browser can come along, once */
  const along=form=>{if(!ownHere())return()=>false;const l=el('label',null,form,'c'),i=el('input',null,l);i.type='checkbox';i.checked=true;const t=el('span','Take along what is in this browser',l);el('br',null,t);el('span',ownWords()+'. A copy stays here',t,'m s');return()=>i.checked};
  const sign=async(p,pin,take=false)=>{const got=await askServer('enter',{id:p.id,pin,device:deviceName()},'');become(got,take)};
  const enter=p=>{whoTitle.textContent=p.name;whoPage.replaceChildren();const form=whoForm(whoPage,'Go on',()=>sign(p,pin.value,take())),pin=field(form,'PIN','password'),take=along(form);form.append(el('div',null,null,'row foot'));form.lastChild.append(back(),form.go);if(p.pin)el('p','Forgotten? The owner of the server can take it away.',form,'m s');pin.required=true;pin.focus()};
  const fresh=()=>{whoTitle.textContent='New profile';whoPage.replaceChildren();const form=whoForm(whoPage,'Make it',async()=>become(await askServer('add',{name:name.value,pin:pin.value,device:deviceName()},''),take())),name=field(form,'Name'),pin=field(form,'PIN','password','4 to 8 digits. Without one, anyone here can open your profile'),take=along(form);form.append(el('div',null,null,'row foot'));form.lastChild.append(back(),form.go);name.required=true;name.focus()}};

/* the profile of this device: its name and PIN, its devices, and what the owner can do */
const ago=t=>{const n=Date.now()/1000-t;return n<5400?'now':n<86400?'today':n<172800?'yesterday':Math.floor(n/86400)+' days ago'};
HD.whoIs=async()=>{const me=meHere();if(!HD.source.profiles&&!me?.key)return;if(!me?.id)return HD.openWho();whoTitle.textContent=me.name;whoPage.replaceChildren();if(!WHOSHEET.open)WHOSHEET.showModal();const wait=linesSoon(whoPage,'Asking the server…');
  let r,all=[];try{r=await askServer('me');if(r.me?.owner)all=(await(await fetch(withToken((HD.source.base||'')+'/api/people',HD.source.token),{headers:fetchHeaders(HD.source.token)})).json()).people}catch(e){wait.remove();whoSay(whoPage,said_(e));const f=el('div',null,whoPage,'row foot');el('button','Choose a profile',f,'btn').onclick=()=>HD.openWho();return}
  wait.remove();if(r.me.name!==me.name||r.me.owner!==!!me.owner){setWho(baseNow(),{...me,name:r.me.name,owner:r.me.owner});HD.paintWho()}
  const form=whoForm(whoPage,'Save',async()=>{const said={};if(name.value.trim()!==r.me.name)said.name=name.value;if(none?.checked)said.pin='';else if(pin.value)said.pin=pin.value;if(!Object.keys(said).length)return whoSay(form,'Nothing was changed.',false);const x=await askServer('me',said);setWho(baseNow(),{...meHere(),name:x.me.name});HD.paintWho();await HD.whoIs();whoSay(whoPage.querySelector('form'),'Saved.',false)});
  const name=field(form,'Name'),pin=field(form,r.me.pin?'New PIN':'PIN','password',r.me.pin?'Empty: it stays as it is':'Without one, anyone here can open your profile');name.value=r.me.name;let none=null;if(r.me.pin&&!r.me.owner){const l=el('label',null,form,'c');none=el('input',null,l);none.type='checkbox';el('span','No PIN any more',l);none.onchange=()=>pin.disabled=none.checked}
  {const f=el('div',null,form,'row foot');el('button','Someone else',f,'btn').onclick=e=>{e.preventDefault();HD.openWho()};f.append(form.go)}
  el('h3','Devices',whoPage);const devices=el('ul',null,whoPage,'whos_');for(const d of r.devices){const li=el('li',null,devices),t=el('span',null,li);el('b',d.label||'A device',t);el('span',d.here?'This one':'Used '+ago(d.seen),t,'m s');el('button','Sign out',li,'btn').onclick=async()=>{try{if(d.here){await sync.now();await askServer('leave').catch(e=>{if(e.status!==403)throw e});setWho(baseNow(),{none:true});return location.reload()}await askServer('leave',{device:d.id});await HD.whoIs()}catch(e){whoSay(whoPage,said_(e))}}}
  el('button','What plays on my other devices…',el('div',null,whoPage,'row'),'btn').onclick=()=>HD.openRemote();HD.agentsPart(whoPage);
  if(r.me.owner){el('h3','Everyone here',whoPage);const l=el('ul',null,whoPage,'whos_');for(const p of all){const li=el('li',null,l),t=el('span',null,li);el('b',p.name,t);el('span',list([p.id===r.me.id&&'You',p.owner&&'Owner',p.pin?'With a PIN':'No PIN'].filter(Boolean)),t,'m s');if(p.id===r.me.id)continue;
      if(p.pin)el('button','Take the PIN away',li,'btn').onclick=async()=>{try{await askServer('unpin',{id:p.id});await HD.whoIs()}catch(e){whoSay(whoPage,said_(e))}};el('button','Remove…',li,'btn').onclick=()=>removeWho(p)}}
  else ownForm(whoPage,r.me.pin);
  const f=el('div',null,whoPage,'row foot');el('button','Remove my profile…',f,'btn').onclick=()=>removeWho({...r.me,mine:true})};
async function removeWho(p){const yes=await dialog((p.mine?'Remove your profile':'Remove the profile of '+p.name)+' from the server? Its favourites, ratings, playlists and plays go too.',null,['Remove']);if(!yes)return;
  try{await askServer('remove',{id:p.id});if(p.mine){setWho(baseNow(),{none:true});return location.reload()}await HD.whoIs();whoSay(whoPage,'Removed '+p.name+'.',false)}catch(e){whoSay(whoPage,said_(e))}}
/* the code from the terminal of the server */
const ownForm=(par,pin)=>{const d=el('details',null,par,'ownit');el('summary','Is this your server?',d);el('p',pin===false?'Give your profile a PIN first. Without one, anyone could choose it and be the owner.':'The terminal of the server shows a code when it starts. With it you can look for new songs'+(HD.source.profiles?', take away a forgotten PIN and remove profiles':'')+'.',d,'m s');if(pin===false)return d;
  const form=whoForm(d,'I am the owner',async()=>{await HD.ownServer(code.value);if(meHere()?.id)await HD.whoIs();else WHOSHEET.close();HD.say('You are an owner of this server now.')}),code=field(form,'Code');code.autocapitalize='characters';code.required=true;form.append(el('div',null,null,'row foot'));form.lastChild.append(form.go);return d};
HD.ownServer=async code=>{const me=meHere(),r=await askServer('own',{code,device:deviceName()});setWho(baseNow(),r.key?{...(me||{}),key:r.key,owner:true,...me?{}:{none:!HD.source.profiles}}:{...me,owner:true});HD.source.owner=true;HD.paintWho();await HD.hearOwner?.();return true};
/* asks for the code where something needs it */
HD.askOwner=()=>{whoTitle.textContent='Is this your server?';whoPage.replaceChildren();const me=meHere(),d=ownForm(whoPage,me?.id?HD.source.me?.pin:undefined);d.open=true;if(!WHOSHEET.open)WHOSHEET.showModal();d.querySelector('input')?.focus()};

/* who it is, in the top row and in Settings */
HD.paintWho=()=>{const s=HD.source,on=baseNow()!==null&&(s.profiles||!!PROFILE),me=on?meHere():null,b=$('whotop');b.hidden=!on;$('whoset').hidden=!on;if(!on)return;const name=me?.id?me.name:'';b.replaceChildren();if(name)face(name,b);else b.append(ic('person'));b.tip=name?name+' listens':'Who is listening?';b.setAttribute('aria-label',b.tip);
  const t={on:'The same on all your devices',away:'The server does not answer. What you change comes along later',out:'This device is signed out. What you change stays here',full:sync.why,off:''}[sync.state]||'';b.classList.toggle('dot',!!name&&(sync.state==='out'||sync.state==='full'));$('whoinfo').textContent=name?name+(t?'. '+t:''):'Nobody. What you save stays in this browser';$('whob').textContent=name?'Profile…':'Choose a profile…'};
$('whotop').onclick=()=>meHere()?.id?HD.whoIs():HD.openWho();$('whob').onclick=$('whotop').onclick;
/* after the library of a server is there */
HD.welcome=async()=>{HD.paintWho();const s=HD.source,me=meHere();if(baseNow()===null)return;HD.watchLibrary?.();
  if(!PROFILE){if(s.profiles&&!me?.none)HD.openWho();return sync.start()}
  if(s.me&&(s.me.name!==me.name||s.me.owner!==!!me.owner)){setWho(baseNow(),{...me,name:s.me.name,owner:s.me.owner});HD.paintWho()}
  await sync.start();
  /* what was in this browser comes along now that the profile is here. It goes in as an import does, which keeps both */
  let id='';try{id=sessionStorage.getItem('oli:take');sessionStorage.removeItem('oli:take')}catch(e){}if(id!==PROFILE||!sync.ready)return;
  const data=await ownData();if(!data)return;const said=HD.importData(data,'merge');if(!said.startsWith('Imported'))return HD.say(said);HD.store.put('taken',true);await sync.now();HD.say(said.replace('Imported','Took along'))};
/* what this browser saved outside of any profile, as an export */
async function ownData(){const get=k=>{try{return JSON.parse(localStorage.getItem('hdplayer:'+k))}catch(e){return null}},data={app:'hd-player',v:2,...Object.fromEntries(KEEP.map(k=>[k,get(k)??EMPTY[k]]))};data.log=await logs.of('');return data}

/* ---- new songs at the server ---- it may look for them by itself, or its owner asked it to. A page that is open hears of it, and the library changes only with a click: the list on the screen would jump */
{let last=0,timer=0;const EVERY=300000;
  const look=async()=>{const s=HD.source;if(s.kind!=='http'||!s.libraryId||document.hidden)return;last=Date.now();let m;try{m=await s.meta()}catch(e){return}
    if(s!==HD.source||!m.library||m.library===s.libraryId||$('newsongs'))return m;const n=(m.scan?.last?.songs||0)-HD.songs.length;HD.notice('newsongs',n>0?many(n,'new song')+' at the server.':'The library of the server has changed.',['Show',()=>location.reload()],['Later',()=>{s.libraryId=m.library}]);return m};
  /* soon: a search that was just started */
  HD.watchLibrary=soon=>{clearInterval(timer);timer=setInterval(look,EVERY);if(!soon)return;let left=60;const again=async()=>{const m=await look();if(--left&&(!m||m.scan?.running)&&!$('newsongs'))setTimeout(again,3000)};setTimeout(again,1500)};
  document.addEventListener('visibilitychange',()=>{if(!document.hidden&&Date.now()-last>EVERY/5)look()})}
/* the plays from before Oli, which only the owner gets */
HD.hearOwner=async()=>{const s=HD.source;try{const r=await fetch(withToken((s.base||'')+'/api/heard',s.token),{headers:fetchHeaders(s.token,keyAt(s.base))});if(!r.ok||s!==HD.source)return;window.INFO={...window.INFO,...await r.json()};HEARD=window.INFO.heard||{};known_=null;HD.refresh('stats','home')}catch(e){}};
