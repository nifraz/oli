/* ---- a copy that makes itself ---- into a file you choose once. It is written a minute after a change. The browser may ask for its permission again after a restart, which happens at the first press of play */
const auto=HD.auto={handle:null,able:false,refused:false,odd:null,after:60000};let autoTimer,writing=false;
const sizeOf=d=>KEEP.reduce((n,k)=>['mood','tops','daily'].includes(k)?n:n+(Array.isArray(d?.[k])?d[k].length:Object.keys(d?.[k]||{}).length),0),ownSize=()=>sizeOf(Object.fromEntries(KEEP.map(k=>[k,HD.store.get(k,EMPTY[k])])));
const readCopy=async h=>{try{const d=JSON.parse(await(await h.getFile()).text());return d?.app==='hd-player'?d:null}catch(e){return null}};
/* a copy that holds much more than this browser is not written over: the browser may have been emptied, or be another one */
auto.write=async force=>{clearTimeout(autoTimer);autoTimer=null;if(!auto.handle||!auto.able||writing)return false;writing=true;try{const mine=ownSize();if(!force){const had=sizeOf(await readCopy(auto.handle));if(had>=20&&mine<had/2){auto.odd=had;return false}}
    const w=await auto.handle.createWritable();await w.write(JSON.stringify(HD.exportData()));await w.close();const now=Math.floor(Date.now()/1000);auto.odd=null;for(const[k,v]of[['copiedAt',now],['uncopied',null],['exportedAt',now],['changedAt',null]])HD.store.put(k,v);$('remind').hidden=true;return true}
  catch(e){if(/NotAllowed|Security/.test(e.name))auto.able=false;else auto.trouble=e.name==='NotFoundError'?'Its folder is not there now.':e.message;return false}finally{writing=false;paintCopy()}};
const copyLater=()=>{if(auto.handle&&auto.able&&!autoTimer)autoTimer=setTimeout(()=>auto.write(),auto.after)};
watchers.push(()=>{if(auto.handle&&!HD.store.get('uncopied'))HD.store.put('uncopied',true);copyLater()});
/* the look is in the copy too. It alone is no reason to ask for an export */
HD.lookChanged=()=>{if(!auto.handle)return;if(!HD.store.get('uncopied'))HD.store.put('uncopied',true);copyLater()};
/* each profile has a file of its own */
const copyAt=()=>'copy'+(PROFILE?'@'+PROFILE:''),useCopy=async h=>{auto.handle=h;auto.able=true;auto.refused=false;auto.trouble='';auto.odd=null;await handleStore(copyAt(),h).catch(()=>{})};
auto.ask=async()=>{try{auto.able=await auto.handle.requestPermission({mode:'readwrite'})==='granted'}catch(e){}auto.refused=!auto.able;if(auto.able&&HD.store.get('uncopied'))await auto.write();paintCopy();return auto.able};
/* along with the first press of play, once in a visit */
auto.wake=()=>{if(auto.handle&&!auto.able&&!auto.refused&&HD.store.get('uncopied')&&navigator.userActivation?.isActive)return auto.ask()};
const KIND=[{description:'Oli data',accept:{'application/json':['.json']}}];
auto.choose=async()=>{if(!window.showSaveFilePicker)return HD.say('This needs Chrome or Edge.');try{await useCopy(await showSaveFilePicker({id:'copy',suggestedName:'oli-data.json',types:KIND}));if(await auto.write(true))HD.say('From now on Oli keeps a copy in '+auto.handle.name+'.')}catch(e){if(e.name!=='AbortError')HD.say('The browser could not use that file. '+e.message)}paintCopy()};
/* brings back what is in a copy, and goes on with that file */
HD.bringBack=async()=>{if(!window.showOpenFilePicker)return $('file').click();let h;try{[h]=await showOpenFilePicker({id:'copy',types:KIND})}catch(e){if(e.name!=='AbortError')HD.say('The browser could not read that file. '+e.message);return}await auto.restore(h)};
auto.restore=async h=>{const d=await readCopy(h);if(!d)return HD.say('This is not a copy of Oli’s data, so nothing was changed.');const look=await HD.askLook(d);if(look===null)return;const before=HD.exportData(),fresh=!ownSize(),said=HD.importData(d,fresh?'replace':'merge',look);HD.say(said,said.startsWith('Imported')?()=>HD.importData(before,'replace'):null);if(!said.startsWith('Imported'))return;
  if(h.requestPermission)try{if(await h.requestPermission({mode:'readwrite'})==='granted'){await useCopy(h);await auto.write(true)}}catch(e){}paintCopy();HD.refresh('home')};
auto.stop=async()=>{auto.handle=null;auto.able=false;clearTimeout(autoTimer);autoTimer=null;await handleStore(copyAt(),null).catch(()=>{});paintCopy();HD.say('Oli no longer makes a copy by itself. The file stays.')};
HD.empty=()=>!ownSize();
function paintCopy(){const box=$('auto');box.replaceChildren();const say=t=>el('p',t,box),row=el('div',null,box,'row'),b=(t,f,go)=>{el('button',t,row,'btn'+(go?' go':'')).onclick=f},at=HD.store.get('copiedAt');
  if(!auto.handle){say('Off. Choose a file once, and Oli writes a copy there a minute after each change. Best on this computer and not on the music drive, so that one accident can’t take both.');b('Choose a file…',auto.choose);b('Bring back a copy…',HD.bringBack);return box.append(row)}
  const last=at?' Last written '+new Date(at*1000).toLocaleString('en-GB',{day:'numeric',month:'long',hour:'2-digit',minute:'2-digit'})+'.':'';
  if(auto.odd){say(auto.handle.name+' holds more than this browser does, so it was not written over.');b('Bring it back',()=>auto.restore(auto.handle),true);b('Write over it',()=>auto.write(true))}
  else if(!auto.able){say('Waiting: the browser wants to be asked again before Oli may write to '+auto.handle.name+'.'+last);b('Allow',auto.ask,true)}else{say('Into '+auto.handle.name+', a minute after each change.'+last+(auto.trouble?' It did not work the last time: '+auto.trouble:''));b('Copy now',()=>auto.write())}
  b('Another file…',auto.choose);b('Turn off',auto.stop);box.append(row)}
handleStore(copyAt()).then(async h=>{if(!h)return paintCopy();auto.handle=h;try{auto.able=await h.queryPermission({mode:'readwrite'})==='granted'}catch(e){}if(auto.able&&HD.store.get('uncopied'))copyLater();paintCopy()}).catch(()=>paintCopy());
