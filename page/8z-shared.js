/* ---- playlists that more than one listener sees ---- a shared one is in "lists" like all others, with "shared": {id, by, mine, edit}. So whatever can be done with a playlist works with it, without the server too.
   What is done to it is seen afterwards (sharedNow) and goes to the server, which has the one that counts. It is not among the records of the profile (SYNCED.lists) */
const canShare=()=>!!PROFILE&&HD.source.kind==='http'&&!!HD.source.profiles&&sync.ready,sharedOf=l=>({name:l.name,songs:l.songs});
{/* what this device and the server last agreed on: {id: {rev, name, shown, songs, edit, mine, by}}. shown: its name here, which is another one when there was a playlist of that name */
  let known={},gone=new Set(),of='',loaded=null;
  const load=()=>of===PROFILE&&loaded?loaded:(of=PROFILE,gone=new Set(),known={},loaded=sync.kept('shared').then(k=>{known=k||{}})),save=()=>sync.keep('shared',known);
  /* a playlist that goes away while Oli is open was deleted. One that is missing at the start was lost by the browser */
  watchers.push(k=>{if(k!=='lists'||!PROFILE||of!==PROFILE)return;const here=new Set(HD.store.get('lists',[]).map(l=>l.shared?.id));let some=false;for(const id in known){if(here.has(id))gone.delete(id);else gone.add(id);some||=!here.has(id)}
    const changed=HD.store.get('lists',[]).some(l=>{const o=known[l.shared?.id];return o&&(l.name!==o.shown||!same_(l.songs,o.songs))});if(some||changed)sync.soon()});
  const put=f=>HD.store.change('lists',ls=>{const n=f(ls);return same_(n,ls)?ls:n},[]);
  /* writes the one of the server over the one here */
  const show=(id,o)=>put(ls=>{const at=ls.findIndex(l=>l.shared?.id===id),was=known[id],others=ls.filter((_,i)=>i!==at),name=at>=0&&was&&was.name===o.name?ls[at].name:free(o.name,others),l={name,songs:o.songs,shared:{id,by:o.by,mine:o.mine,edit:o.edit}};
    if(at>=0&&HD.query.source.kind==='list'&&HD.query.source.name===ls[at].name)HD.query.source.name=name;known[id]={rev:o.rev,name:o.name,shown:name,songs:o.songs,by:o.by,mine:o.mine,edit:o.edit};return at<0?[...ls,l]:ls.map((x,i)=>i===at?l:x)});
  const push=async id=>{for(let n=0;n<6;n++){const l=HD.store.get('lists',[]).find(l=>l.shared?.id===id),o=known[id];if(!l||!o)return;const renamed=l.name!==o.shown,moved=!same_(l.songs,o.songs);if(!renamed&&!moved)return;
      if(moved&&!o.edit){show(id,o);HD.say('Only '+o.by+' can change “'+o.shown+'”. “Keep a copy” in its menu makes one that is yours.');return}
      if(!moved&&!o.mine){o.shown=l.name;return}
      const r=await askServer('edit',{id,rev:o.rev,name:renamed?l.name:o.name,songs:l.songs});if(r.done){known[id]={...o,rev:r.rev,name:o.mine&&renamed?l.name:o.name,shown:l.name,songs:l.songs};continue}
      const s=r.list,now=HD.store.get('lists',[]).find(l=>l.shared?.id===id)||l,songs=both3(o.songs,now.songs,s.songs,x=>x.id),again=now.name;known[id]={...o,...s,shown:o.shown};put(ls=>ls.map(x=>x.shared?.id===id?{...x,name:again,songs}:x))}};
  sync.others=async()=>{const p=PROFILE;await load();if(p!==PROFILE)return;for(const id of gone){await askServer('unshare',{id});delete known[id];gone.delete(id)}
    for(const id of Object.keys(known))try{if(HD.store.get('lists',[]).some(l=>l.shared?.id===id))await push(id);else known[id].rev=0}catch(e){if(e.status!==404&&e.status!==403||e.status===403&&!/^Only/.test(e.message))throw e;known[id].rev=0}
    const r=await askServer('shared',{known:Object.fromEntries(Object.entries(known).map(([id,o])=>[id,o.rev]))});if(p!==PROFILE)return;const there=new Map(r.lists.map(l=>[l.id,l]));
    for(const[id,l]of there){const o=known[id];if(gone.has(id))continue;sync.seen??={};if(l.mine)sync.seen[id]={everyone:l.everyone,with:l.with,edit:l.all};if(l.songs)show(id,l);else if(o&&(o.edit!==l.edit||o.by!==l.by||o.name!==l.name))show(id,{...l,songs:o.songs})}
    /* one that is not shared with this profile any more goes. One that this device never had from the server, such as from an undo, is a playlist like any other */
    for(const id of Object.keys(known))if(!there.has(id)){const mine=known[id].mine;/* another device of this profile ended it, and may have sent its own already */const own=known[id],twin=mine&&HD.store.get('lists',[]).some(l=>!l.shared&&l.name===own.name&&same_(l.songs,own.songs));put(ls=>mine&&!twin?ls.map(l=>{if(l.shared?.id!==id)return l;const{shared,...rest}=l;return rest}):ls.filter(l=>l.shared?.id!==id));if(!mine)HD.say('“'+known[id].shown+'” is not shared with you any more.');delete known[id];gone.delete(id)}
    put(ls=>ls.map(l=>{if(!l.shared||there.has(l.shared.id))return l;const{shared,...rest}=l;return rest}));await save()};
  /* gives one's own playlist to the others: it becomes the shared one */
  HD.shareList=async(name,said)=>{await load();const l=HD.store.get('lists',[]).find(l=>l.name===name);if(!l)return;const id=l.shared?.id,r=await askServer('share',{...id?{id}:sharedOf(l),...said});
    if(!id){known[r.id]={rev:1,name,shown:name,songs:l.songs,by:meHere().name,mine:true,edit:true};put(ls=>ls.map(x=>x.name===name?{...x,shared:{id:r.id,by:meHere().name,mine:true,edit:true}}:x));await save()}await sync.now()};
  /* the others lose it, and here it goes on as one's own */
  HD.unshareList=async name=>{const id=HD.store.get('lists',[]).find(l=>l.name===name)?.shared?.id;if(!id)return;await askServer('unshare',{id});delete known[id];put(ls=>ls.map(l=>{if(l.shared?.id!==id)return l;const{shared,...rest}=l;return rest}));await save();await sync.now()}}

/* who sees it, and whether they may change it */
HD.openShare=async name=>{const l=HD.store.get('lists',[]).find(l=>l.name===name);if(!l)return;whoTitle.textContent=l.shared?'Sharing “'+name+'”':'Share “'+name+'”';whoPage.replaceChildren();if(!WHOSHEET.open)WHOSHEET.showModal();const wait=linesSoon(whoPage,'Asking the server…');
  let all;try{await sync.now();const r=await fetch(withToken((HD.source.base||'')+'/api/people',HD.source.token),{headers:fetchHeaders(HD.source.token)});if(!r.ok)throw Error('HTTP '+r.status);all=(await r.json()).people.filter(p=>p.id!==PROFILE)}catch(e){wait.remove();whoSay(whoPage,said_(e));return}
  wait.remove();const was=sync.seen?.[l.shared?.id]||{everyone:true,with:[],edit:false};
  const form=whoForm(whoPage,l.shared?'Save':'Share',async()=>{const everyone=radios[0].checked,chosen=[...boxes].filter(([,i])=>i.checked).map(([id])=>id);if(!everyone&&!chosen.length)throw Error('Choose who sees it');await HD.shareList(name,{everyone,with:everyone?[]:chosen,edit:may.checked});WHOSHEET.close();HD.say(everyone?'Everyone here sees “'+name+'” now.':'“'+name+'” is shared with '+list(all.filter(p=>chosen.includes(p.id)).map(p=>p.name))+'.')});
  const tick=(type,text,on,par=form)=>{const e=el('label',null,par,'c'),i=el('input',null,e);i.type=type;i.checked=on;if(type==='radio')i.name='shares';el('span',text,e);return i};
  const radios=[tick('radio','Everyone who has a profile here, also later',was.everyone),tick('radio','Only these',!was.everyone)],some=el('div',null,form,'some_'),boxes=new Map(all.map(p=>[p.id,tick('checkbox',p.name,was.with.includes(p.id),some)]));if(!all.length)el('p','Nobody else has a profile yet.',some,'m s');
  for(const[,i]of boxes)i.onchange=()=>{if(i.checked)radios[1].checked=true};const may=tick('checkbox','They may change it',was.edit),f=el('div',null,form,'row foot');
  if(l.shared){const b=el('button','Stop sharing',f,'btn');b.type='button';b.onclick=async()=>{try{await HD.unshareList(name);WHOSHEET.close();HD.say('Only you see “'+name+'” now.')}catch(e){whoSay(form,said_(e))}}}f.append(form.go);radios[was.everyone?0:1].focus()};
/* for the menu of a playlist */
const shareItems=name=>{const l=HD.store.get('lists',[]).find(l=>l.name===name),s=l?.shared;return[...canShare()&&(!s||s.mine)?[{t:s?'Sharing…':'Share…',f:()=>HD.openShare(name)}]:[],...s&&!s.mine?[{t:'Keep a copy',f:()=>{const to=free(name,HD.store.get('lists',[]));HD.store.change('lists',ls=>[...ls,{name:to,songs:[...l.songs]}],[]);HD.say('Made the playlist '+to+'.')}}]:[]]};
