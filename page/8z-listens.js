/* ---- ListenBrainz ---- off until somebody gives their token. Then each play that counts is sent there, and nothing else: the title, the singers, the album, the length and the time.
   The token stays in this browser. It is not in Export, and the server of Oli never gets it. Plays wait here while there is no connection */
const BRAINZ={at:'https://api.listenbrainz.org',most:1000,batch:50};HD.brainzSite=BRAINZ;let brainzBusy=false,brainzTimer=0;
HD.brainz=()=>{const b=HD.store.get('brainz',null);return b&&typeof b.token==='string'?b:null};
const listenOf=(s,at)=>{const who=s.a?.length?s.a:s.c;return!who?.length||!s.t?null:{listened_at:at,track_metadata:{artist_name:list(who),track_name:s.t,...s.al?.t?{release_name:s.al.t}:{},additional_info:{media_player:'Oli',submission_client:'Oli',submission_client_version:HD.version||'',...s.d?{duration_ms:Math.round(s.d*1000)}:{}}}}};
const askBrainz_=(path,token,body)=>fetch(BRAINZ.at+path,{method:body?'POST':'GET',headers:{Authorization:'Token '+token,...body?{'Content-Type':'application/json'}:{}},...body?{body:JSON.stringify(body)}:{},referrerPolicy:'no-referrer',credentials:'omit'});
const paintBrainz=()=>{const b=HD.brainz(),n=HD.store.get('brainzwait',[]).length;$('brainzinfo').textContent=b?(b.refused?'It does not take your token any more':'Your plays go to '+(b.user||'your account'))+(n?'. '+many(n,'play')+(n>1?' wait':' waits')+' here':''):'Off. With your token, the songs you play are kept in your account there';$('brainzb').textContent=b?b.refused?'Sign in again…':'Stop':'Turn on…'};
HD.sendListens=async()=>{const b=HD.brainz();if(!b||b.refused||brainzBusy)return;brainzBusy=true;clearTimeout(brainzTimer);
  try{for(;;){const some=HD.store.get('brainzwait',[]).slice(0,BRAINZ.batch);if(!some.length)break;const r=await askBrainz_('/1/submit-listens',b.token,{listen_type:some.length>1?'import':'single',payload:some});
      if(r.status===401){HD.store.put('brainz',{...b,refused:true});HD.notice('brainz','ListenBrainz does not take your token any more. Your plays wait here.',['Sign in again',()=>HD.askBrainz()],['Later']);break}
      if(!r.ok&&r.status!==400)throw Error('HTTP '+r.status);
      /* 400 says that something in them is wrong. The same would be said each time, so they go one by one and the bad one is left out */
      if(r.status===400&&some.length>1){for(const x of some){const one=await askBrainz_('/1/submit-listens',b.token,{listen_type:'single',payload:[x]});if(!one.ok&&one.status!==400)throw Error('HTTP '+one.status);dropListens([x])}continue}
      dropListens(some)}}
  catch(e){brainzTimer=setTimeout(HD.sendListens,300000)}finally{brainzBusy=false;paintBrainz()}};
const dropListens=gone=>{const k=x=>x.listened_at+x.track_metadata.track_name,out=new Set(gone.map(k));HD.store.change('brainzwait',l=>l.filter(x=>!out.has(k(x))),[])};
HD.on('played',s=>{if(!HD.brainz())return;const x=listenOf(s,Math.floor(startedAt/1000));if(!x)return;HD.store.change('brainzwait',l=>[...l,x].slice(-BRAINZ.most),[]);HD.sendListens()});
HD.askBrainz=async()=>{const had=HD.brainz();if(had&&!had.refused){const n=HD.store.get('brainzwait',[]).length;if(await dialog('Stop sending your plays to ListenBrainz?'+(n?' '+many(n,'play')+' that did not go yet will be forgotten.':'')+' What is there stays there.',null,['Stop'])!=='Stop')return;HD.store.put('brainz',null);HD.store.put('brainzwait',[]);paintBrainz();return HD.say('Your plays stay in Oli now.')}
  const token=(await HD.ask('Your user token of ListenBrainz. It is in the settings of your account at listenbrainz.org.'))?.trim();if(!token)return;
  try{const r=await askBrainz_('/1/validate-token',token),x=r.ok||r.status===401?await r.json():null;if(!x)throw Error('HTTP '+r.status);if(!x.valid)return HD.say('ListenBrainz does not know this token.');HD.store.put('brainz',{token,user:String(x.user_name||'')});HD.notice('brainz');paintBrainz();HD.say('Your plays go to '+(x.user_name||'ListenBrainz')+' from now on.');HD.sendListens()}
  catch(e){HD.say('ListenBrainz does not answer. Try it again later.')}};
$('brainzb').onclick=()=>HD.askBrainz();watchers.push(k=>{if(k==='brainz'||k==='brainzwait')paintBrainz()});addEventListener('online',()=>HD.sendListens());paintBrainz();HD.onLibrary(()=>{paintBrainz();setTimeout(HD.sendListens,5000)});
