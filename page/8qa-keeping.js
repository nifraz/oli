/* ---- kept on this device ---- a playlist or an album whose download follows it: {kind, name, who, base, ids, skip}. ids: the songs it had last, skip: those that were removed by hand.
   A song is only deleted if Oli fetched it for one of these (auto), it left all of them, and the library still has it. So nothing goes because a drive, a profile or the playlists are missing.
   A web page can't do this while it is closed */
let keptTimer=0,keptWork=null,keptAgain=null,keptAt=0,keptLeft=false;const keptSeen=new WeakSet();
const canKeep=()=>offline.can()&&HD.source.kind==='http',keptHere=e=>canKeep()&&e.base===(HD.source.base||'')&&(e.kind==='al'||e.who===PROFILE);
/* the songs of one now, or null if there is no such playlist. Of a rule that picks a few in any order, those that are here already come first, or each time it would be others */
function keptSongs(e){if(e.kind==='al')return HD.albums.find(a=>a.p===e.name)?.s||null;if(e.kind==='smart')return SMART[e.name]?.()||null;
  if(e.kind==='rule'){const r=rules().find(r=>r.name===e.name);if(!r)return null;if(r.order!=='random'||!(+r.limit>0))return HD.rule(r);const all=HD.rule({...r,limit:0});return[...all.filter(s=>offline.has(s.i)),...all.filter(s=>!offline.has(s.i))].slice(0,+r.limit)}
  return HD.store.get('lists',[]).find(l=>l.name===e.name)?.songs.map(back)||null}
const keptIds=e=>{const skip=new Set(e.skip);return e.ids.filter(i=>!skip.has(i))},keptAs=o=>offline.kept.find(e=>e.kind===o.kind&&e.name===o.name&&keptHere(e));
/* a whole album in a menu is that album, and not only some songs */
const keepable=(ss,o)=>o?o.kind!=='search'&&!(o.kind==='smart'&&o.name==='Downloaded')?o:null:ss.length>1&&ss[0].al?.s.length===ss.length&&ss.every(s=>s.al===ss[0].al)?{kind:'al',name:ss[0].al.p}:null;
const keptTitle=e=>e.kind==='al'?albumAt(e.name)?.t||e.name.split('/').pop():e.name;

Object.assign(offline,{
  wait:10000,askFrom:2e8,mobile:()=>finger.matches,
  busy:()=>!!(keptTimer||keptWork||dlJob),
  async _saveKept(){await offDb('meta','readwrite',t=>t.objectStore('meta').put(this.kept,'kept')).catch(()=>{})},
  _show(){this.paint();HD.refresh('lists')},
  async keep(kind,name){if(!canKeep()||keptAs({kind,name}))return;await this.readyPromise;askToKeep();
    const e={kind,name,who:PROFILE,base:HD.source.base||'',ids:[],skip:[]};e.ids=(keptSongs(e)||[]).map(s=>s.i);keptSeen.add(e);this.kept.push(e);await this._saveKept();this._show();
    HD.say('“'+keptTitle(e)+'” is kept on this device now. What changes in it is updated while Oli is open.');return this.update(true)},
  async stopKeeping(e){const there=keptIds(e).filter(i=>offIndex.get(i)?.auto);let what='';if(there.length&&!(what=await dialog('Stop keeping “'+keptTitle(e)+'” on this device?',null,['Remove the songs','Leave the songs'])))return;
    this.kept=this.kept.filter(x=>x!==e);const needed=this._needed(),mine=there.filter(i=>!needed.has(i));
    if(what==='Remove the songs')await this._drop(mine);else{for(const i of mine)delete offIndex.get(i)?.auto;await this._saveIndex()}
    await this._saveKept();this._show()},
  _needed(){return new Set(this.kept.flatMap(keptIds))},
  /* soon, so that many changes are one update, and that a deleted playlist can still be brought back */
  soon(){clearTimeout(keptTimer);keptTimer=0;if(!this.kept.length)return;for(const e of this.kept)if(keptHere(e)&&keptSongs(e))keptSeen.add(e);keptTimer=setTimeout(()=>{keptTimer=0;this.update()},this.wait)},
  update(now=false){if(keptWork){keptAgain={now:now||!!keptAgain?.now};return keptWork}
    return keptWork=(async()=>{for(let go={now};go;go=keptAgain){keptAgain=null;if(!canKeep()||!this.kept.length)return;if(dlJob){this.soon();return}
      /* one tab at a time */
      await navigator.locks.request('oli:downloads',{ifAvailable:true},l=>l&&this._update(go.now))}})().catch(e=>console.warn(e)).finally(()=>{keptWork=null;keptAt=Date.now();this._show()})},
  async _update(now){await this.readyPromise;const want=new Map(),lists=HD.store.get('lists',[]);this.waits='';this.full=0;
    for(const e of this.kept.filter(keptHere)){let ss=keptSongs(e);
      /* a playlist with another name and the same songs is the same one */
      if(!ss&&e.kind==='list'&&e.ids.length){const l=lists.find(l=>!keptAs({kind:'list',name:l.name})&&same_(l.songs.map(x=>x.id),e.ids));if(l){e.name=l.name;ss=keptSongs(e)}}
      /* one that goes away while Oli is open was deleted. One that is missing from the start may have been lost by the browser */
      if(!ss){if(e.kind!=='al'&&keptSeen.has(e))this.kept=this.kept.filter(x=>x!==e);continue}
      keptSeen.add(e);e.ids=ss.map(s=>s.i);const skip=new Set(e.skip=e.skip.filter(i=>e.ids.includes(i)));for(const s of ss)if(!s.gone&&!skip.has(s.i)&&!offIndex.has(s.i))want.set(s.i,s)}
    await this._saveKept();
    const needed=this._needed(),old=[...offIndex].filter(([i,n])=>n.auto&&!needed.has(i)&&HD.byId.has(i)).map(x=>x[0]),out=old.filter(i=>i!==cur?.i);keptLeft=out.length<old.length;if(out.length)await this._drop(out);
    const todo=[...want.values()];let saved=0;
    if(todo.length){const c=navigator.connection,size=this._guess(todo);
      if(!now&&(c?.type==='cellular'||c?.saveData))this.waits='wifi';
      else if(!now&&!c?.type&&this.mobile()&&size>this.askFrom){this.waits='ask';if(!this.asked){this.asked=true;HD.notice('dlask',many(todo.length,'new song')+' for this device, about '+fmtBytes(size)+'.',['Not now'],['Download',()=>this.update(true)])}}
      else{HD.notice('dlask');const r=await this._fetch(todo,'new songs',true);saved=r.saved;if(r.full)this.full=todo.length-saved}}
    const did=[saved&&many(saved,'song')+' added',out.length&&(saved?out.length:many(out.length,'song'))+' removed'].filter(Boolean).join(', '),told=this.full&&!this.toldFull;if(this.full)this.toldFull=true;
    if(did||told)HD.say((did?'Updated on this device: '+did+'.':'')+(told?(did?' ':'')+'The room for downloads is full. '+many(this.full,'song')+' did not fit.':''))},
  /* about how much these songs will take */
  _guess(ss){const f=setting('offlineFmt','opus-160'),had=[...offIndex].filter(([i,n])=>n.fmt==='orig'&&HD.byId.get(i)?.d),rate=f!=='orig'?+f.split('-')[1]*125:had.length?sum_(had.map(x=>x[1].bytes))/sum_(had.map(x=>HD.byId.get(x[0]).d)):112500;return sum_(ss.map(s=>s.d||240))*rate},
  max:()=>{const g=+setting('offlineMax',5);return g>0?g*1024**3:1/0},
  items(ss,o){if(IS_FILE||!ss.length)return[];const k=keepable(ss,o),e=k&&keptAs(k);if(e)return[{t:'Stop keeping it on this device…',i:'download',f:()=>this.stopKeeping(e)}];
    const have=ss.filter(s=>this.has(s.i)),out=[];if(k&&canKeep())out.push({t:'Keep on this device',i:'download',f:()=>this.keep(k.kind,k.name)});
    if(this.can()&&have.length<ss.length)out.push({t:ss.length===1?'Download for offline':'Download '+many(ss.length-have.length,'song')+' for offline',i:'download',f:()=>this.download(ss)});
    if(have.length)out.push({t:have.length===1?'Remove offline download':'Remove '+many(have.length,'offline download'),i:'bin',f:()=>this.remove(have)});return out},
  paintKept(box){if(!this.kept.length)return;
    for(const e of this.kept){const r=el('div',null,box,'kept_'),d=el('div',null,r),ids=keptIds(e),here=keptHere(e);el('b',keptTitle(e),d,'cut');
      el('div',canKeep()&&!here?'For another profile or server':here&&!keptSongs(e)?(e.kind==='al'?'Not in the library now':'It is not among your playlists now'):count(ids.filter(i=>offIndex.has(i)).length)+' of '+many(ids.length,'song')+' on this device',d,'m s');el('button','Stop…',r,'btn').onclick=()=>this.stopKeeping(e)}
    if(this.waits)el('p',this.waits==='wifi'?'New songs wait for Wi-Fi.':'New songs wait for your word, because they are many.',box,'m s');
    if(this.full)el('p','The room for downloads is full: '+many(this.full,'song')+' did not fit.',box,'m s');
    const row=el('div',null,box,'row');if(canKeep())el('button','Update now',row,'btn').onclick=()=>this.update(true);
    const l=el('label','Use at most ',row),s=el('select',null,l);for(const g of[1,2,5,10,20,50,100,0])el('option',g?g+' GB':'as much as there is',s).value=g;s.value=setting('offlineMax',5);s.onchange=()=>{setSetting('offlineMax',+s.value);this.toldFull=false;this.soon()}}});
const sum_=l=>l.reduce((a,b)=>a+b,0);

HD.onLibrary(()=>offline.soon());offline.readyPromise.then(()=>offline.soon());
/* plays are left out: each song would change "Never played". They count when Oli opens or comes back */
watchers.push(k=>{if(['lists','rules','fav','rate'].includes(k))offline.soon()});HD.on('song',()=>{if(keptLeft)offline.soon()});
addEventListener('online',()=>offline.soon());document.addEventListener('visibilitychange',()=>{if(!document.hidden&&Date.now()-keptAt>3e5)offline.soon()});
