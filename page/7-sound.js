/* ---- sound tools ----
   A page opened from disk gets only silence when it processes a song from a link. A song read through a folder the user has
   given the page is fine, so the tools need that folder. The page only asks to read. The browser forgets the permission when
   it restarts, unless the user allows it on every visit, so it is asked for again at the first press of play. */
const snd=HD.sound={on:false,handle:null,context:null,input:null,pre:null,bands:[],analyser:null,master:null};
/* handles of files and folders the browser remembers. null takes one away */
const handleStore=(key,v)=>new Promise((done,no)=>{const q=indexedDB.open('hdplayer',1);q.onupgradeneeded=()=>q.result.createObjectStore('k');q.onerror=()=>no(q.error);
  q.onsuccess=()=>{let r;try{const o=q.result.transaction('k',v===undefined?'readonly':'readwrite').objectStore('k');r=v===undefined?o.get(key):v?o.put(v,key):o.delete(key)}catch(e){q.result.close();return no(e)}r.onsuccess=()=>{done(r.result);q.result.close()};r.onerror=()=>no(r.error)}}),folderStore=v=>handleStore('folder',v);
async function openSong(s,signal){if(s.file)return s.file;const b=kept.get(s.i);if(b)return b;if(HD.offline?.has(s.i)){const ob=await HD.offline.getBlob(s.i);if(ob)return ob}return HD.source.openBytes(s,signal)}
function initGraph(){if(snd.on)return true;const c=snd.context=new AudioContext({latencyHint:'playback'});snd.input=c.createGain();snd.tap=c.createAnalyser();snd.tap.fftSize=16384;snd.input.connect(snd.tap);snd.pre=c.createGain();snd.input.connect(snd.pre);snd.analyser=c.createAnalyser();snd.analyser.fftSize=8192;snd.analyser.smoothingTimeConstant=.5;snd.master=c.createGain();snd.master.gain.value=muted?0:hush*(volume_/100)**2;
  chain();snd.analyser.connect(snd.master).connect(c.destination);snd.on=true;rewire(element);tell('tools');return true}
snd.enableHttp=()=>initGraph();
snd.connect=async(h,quiet)=>{if(HD.source.hasPlayerDir)try{await h.getDirectoryHandle('_Player')}catch(e){if(!quiet)HD.say(/NotFound|TypeMismatch/.test(e.name)?'That is not the music folder. Choose the one that holds Player.html.':'The browser could not read that folder. '+e.message);return false}
  snd.handle=h;snd.saved=saveFolder(h).catch(()=>{});return initGraph()};
/* the browser can take its permission back while the page is open. Then the songs come from links again */
snd.off=()=>{if(!snd.on)return;const c=snd.context;snd.on=false;silentFrom=null;rewire(()=>new Audio());c.close();snd.context=null;tell('tools');HD.say('The browser no longer lets the page read your folder, so the sound tools are off until you press Play again.')};
const element=()=>{const a=new Audio();if(HD.source.usesCors)a.crossOrigin='anonymous';snd.context.createMediaElementSource(a).connect(snd.input);return a};
let refused=false,asking=false;
snd.wake=async()=>{if(snd.on||HD.source.supportsDirectAudio||!snd.handle||refused||asking||!navigator.userActivation?.isActive)return snd.on;asking=true;
  try{if(await snd.handle.requestPermission({mode:'read'})==='granted'){if(await snd.connect(snd.handle,true))return true;refused=true;HD.say('Playing without the sound tools, because the music folder is not where it was. Choose it again in Settings.');return false}refused=true;HD.say('Playing without the sound tools, because the browser may not read the folder.')}catch(e){refused=true}finally{asking=false}return false};
/* a button, where the user can also choose another folder */
snd.ask=async()=>{if(HD.source.supportsDirectAudio){snd.enableHttp();return true}
  try{if(snd.handle&&await snd.handle.requestPermission({mode:'read'})==='granted'&&await snd.connect(snd.handle,true))return true;
  if(!window.showDirectoryPicker){HD.say('The sound tools need Chrome or Edge.');return false}return await snd.connect(await showDirectoryPicker({id:'music',mode:'read'}))}
  catch(e){if(e.name!=='AbortError')HD.say('The browser could not read that folder. '+e.message);return false}};
addEventListener('dragover',e=>{if([...e.dataTransfer?.types||[]].includes('Files'))e.preventDefault()});
addEventListener('drop',async e=>{const is=[...e.dataTransfer?.items||[]].filter(i=>i.kind==='file');if(!is.length)return;e.preventDefault();
  /* all are asked for at once: after the first wait the browser has forgotten them */
  const all=await Promise.all(is.map(i=>{const f=i.getAsFile();return i.getAsFileSystemHandle?i.getAsFileSystemHandle().then(h=>h||f,()=>f):f})),h=all.find(h=>h?.kind==='directory');
  if(h){if((!LIB||HD.source.passing)&&!IS_FILE)openFolder(h);else snd.connect(h);return}
  HD.openFiles((await Promise.all(all.map(f=>f?.kind==='file'?f.getFile():f))).filter(Boolean)).catch(err=>HD.say('The browser could not read that file. '+err.message))});
const toolsButton=()=>{$('tools').textContent=snd.on?'On':'Turn on';$('tools').disabled=snd.on};HD.on('tools',toolsButton);$('tools').onclick=snd.ask;toolsButton();
if(IS_FILE)folderStore().then(async h=>{if(!h||snd.handle)return;snd.handle=h;if(await h.queryPermission({mode:'read'})==='granted')snd.connect(h)}).catch(()=>{});

/* ---- equaliser ---- song > pre > one filter for each band > spectrum > master. "pre" turns the sound down by as much as all filters boost together, so that it doesn't distort */
const LOUDEST=15,FREQUENCIES={10:[32,64,125,250,500,1000,2000,4000,8000,16000],15:[32,50,80,125,200,300,500,750,1200,1900,3000,4600,7000,11000,18000],18:[55,77,110,156,220,311,440,622,880,1200,1800,2500,3500,5000,7000,10000,14000,20000]};
/* the presets of Oli are those of github.com/xSwagboy69x/EQ-Presets, for 18 bands, in presets-pack.json. These few are more, for 10 bands, and your own file _Player/presets.json adds to them */
const PRESETS={'Bass boost':[6,5,4,2,.5,0,0,0,0,0],'Less bass':[-6,-5,-4,-2,-.5,0,0,0,0,0],'Treble boost':[0,0,0,0,0,.5,2,3.5,5,6],'Less treble':[0,0,0,0,0,-.5,-2,-3.5,-5,-6],'Voices':[-3,-2.5,-1,1,2.5,3.5,3,1.5,0,-1],'Bass and treble':[5,4,2,0,-1,-1,0,2,4,5],'Quiet listening':[7,5,2.5,.5,0,0,.5,1.5,3.5,5],'Small speakers':[-6,-2,3,3,1.5,0,0,1,2,2],'Warm':[2,2.5,2.5,2,1,0,-1,-2,-2.5,-3],'Clear':[-1,-1,-1.5,-2,-1,.5,2,3,2.5,2]};
/* ---- by the age of the recording ---- measured on 176 film songs, 22 of each decade. Old ones have little below 100 Hz and above 8 kHz, where there is only rumble and hiss to lift, and much around 2 to 4 kHz, which sounds sharp.
   So these even out what lies between, towards how songs sound since 2010, and leave the ends alone */
const AGES={old:['Fifties to seventies',[-4,0,4,3,2.5,-.5,-3.5,-2,0,-4]],e80:['Eighties',[0,3,2.5,2.5,2,0,-2,-3,.5,0]],n90:['Nineties',[1.5,3.5,1.5,2.5,1.5,-.5,-1.5,-3.5,-2.5,-1]]},AGENAMES=Object.values(AGES).map(x=>x[0]);
for(const[n,b]of Object.values(AGES))PRESETS[n]=b;
/* the year of the film where it is known for sure, since an album can be a later collection */
const yearMade=s=>+String(s?.sure&&s.film?.r||s?.al?.y||'').slice(0,4)||0,ageKey=s=>{const y=yearMade(s);return!y||y>=2000?null:y<1980?'old':y<1990?'e80':'n90'};
/* what counts for the song that plays, if that is turned on. Not on top of one of these presets */
const byAge=()=>setting('eqage',false)===true,ageNow=()=>byAge()&&cur&&!(AGENAMES.includes(eq.name)&&!eq.own)?AGES[ageKey(cur)]||null:null,ageBands=()=>ageNow()?.[1]||Array(10).fill(0);
/* for the tests */HD.eqAge=()=>[ageNow()?.[0]||null,ageBands()];HD.ageFilters=()=>snd.age||[];
HD.setAge=on=>{setSetting('eqage',on?true:undefined);if(on&&!eq.on)HD.setEq({on:true});if(snd.on)chain();HD.refresh('eq');tell('eq')};
HD.on('song',()=>{if(!byAge())return;if(snd.on)gains();HD.refresh('eq')});
let fetchedPack=null;
const packOf=()=>window.EQ_PRESETS||window.INFO?.eqPack||fetchedPack;
if(!IS_FILE&&!window.EQ_PRESETS)fetch('presets-pack.json').then(r=>r.ok?r.json():null).then(d=>{if(d?.presets){fetchedPack=d;HD.refresh('eq');tell('eq')}}).catch(()=>{});
const parseFeq=text=>{const vals=text.split(/\r?\n/).map(l=>l.trim()).filter(Boolean).map(Number);return vals.length===18&&vals.every(Number.isFinite)?limited(vals):null};
const resampleEq=(fromBands,toCount)=>{if(fromBands.every(v=>v===0))return Array(toCount).fill(0);const srcF=FREQUENCIES[fromBands.length],dstF=FREQUENCIES[toCount];
  return dstF.map(f=>{if(f<=srcF[0])return fromBands[0];if(f>=srcF.at(-1))return fromBands.at(-1);let i=0;while(srcF[i+1]<f)i++;const t=(Math.log2(f)-Math.log2(srcF[i]))/(Math.log2(srcF[i+1])-Math.log2(srcF[i]));return Math.round((fromBands[i]+(fromBands[i+1]-fromBands[i])*t)*10)/10})};
const levels=x=>Array.isArray(x)&&!!FREQUENCIES[x.length]&&x.every(Number.isFinite),limited=x=>x.map(v=>Math.max(-LOUDEST,Math.min(LOUDEST,v)));
/* ---- for headphones ---- filters of any frequency, gain and width, as AutoEq and Equalizer APO write them. They come before the bands, and any preset works on top of them */
const PEQ={PK:'Peak',LS:'Low shelf',HS:'High shelf'},PEQMOST=20,inRange_=(x,lo,hi)=>Number.isFinite(x)&&x>=lo&&x<=hi,goodFilter=f=>!!f&&Object.hasOwn(PEQ,f.k)&&inRange_(f.f,10,24000)&&inRange_(f.g,-30,30)&&inRange_(f.q,.1,30),goodPhones=p=>!!p&&typeof p.name==='string'&&Array.isArray(p.filters)&&p.filters.length<=PEQMOST&&p.filters.every(goodFilter);
function phonesOf(p){return goodPhones(p)?{on:!!p.on,name:p.name,filters:p.filters.map(({k,f,g,q})=>({k,f,g,q}))}:{on:false,name:'',filters:[]}}
/* the sums for one filter are those of the Audio EQ Cookbook. The filters that browsers have ignore the width of a shelf */
const peqSums=({k,f,g,q},rate)=>{const A=10**(g/40),w=2*Math.PI*f/rate,c=Math.cos(w),a=Math.sin(w)/2/q,r=2*Math.sqrt(A)*a,s=k==='LS'?1:-1;return k==='PK'?[[1+a*A,-2*c,1-a*A],[1+a/A,-2*c,1-a/A]]:
  [[A*(A+1-s*(A-1)*c+r),2*s*A*(A-1-s*(A+1)*c),A*(A+1-s*(A-1)*c-r)],[A+1+s*(A-1)*c+r,-2*s*(A-1+s*(A+1)*c),A+1+s*(A-1)*c-r]]};
const audibleOf=(filters,rate)=>filters.filter(f=>f.f<rate/2&&f.g);
const curveOf=(filters,rate)=>{const sums=audibleOf(filters,rate).map(f=>peqSums(f,rate));return hz=>{const w=2*Math.PI*hz/rate,c=Math.cos(w),s=Math.sin(w),c2=Math.cos(2*w),s2=Math.sin(2*w),power=([a,b,d])=>(a+b*c+d*c2)**2+(b*s+d*s2)**2;return sums.reduce((n,[b,a])=>n+10*Math.log10(power(b)/power(a)),0)}};
HD.peqAt=(filters,hz,rate=48000)=>curveOf(filters,rate)(hz);
const bandQ=n=>n===10?1.41:n===15?2.15:2.87,bandFilters=bands=>bands.map((g,i)=>({k:'PK',f:FREQUENCIES[bands.length][i],g,q:bandQ(bands.length)}));
/* how far to turn down, in dB. "down" is for when it is on: the top of the curve of all filters, since neighbours add up to more than the highest slider. "same" makes the sound without them as loud as with them. For that every octave counts the same, which is about how loud music is to the ear */
const eqRate=()=>snd.context?.sampleRate||48000,eqFilters=()=>audibleOf([...bandFilters(eq.bands),...bandFilters(ageBands()),...eq.phones.on?eq.phones.filters:[]],eqRate());
const eqDown=()=>{const rate=eqRate(),all=eqFilters();if(!all.length)return{down:0,same:0};
  const at=curveOf(all,rate),top=rate*.499;let down=0,sum=0,n=0;for(let i=0;i<=300;i++){const hz=10*(top/10)**(i/300),g=at(hz);down=Math.max(down,g);if(hz>=40&&hz<=16000){sum+=10**(g/10);n++}}for(const f of all)down=Math.max(down,at(f.f));return{down,same:down-10*Math.log10(sum/n)}};
/* "Filter 1: ON PK Fc 105 Hz Gain -3.2 dB Q 0.70". The line with Preamp is not needed: Oli works out itself how far to turn down */
HD.readPeq=text=>{const out=[];for(const l of text.split(/\r?\n/)){const m=/^\s*Filter\s*\d*\s*:\s*ON\s+(PK|PEQ|LSC?|HSC?|LSQ|HSQ)\b(.*)$/i.exec(l);if(!m)continue;const n=q=>{const x=new RegExp('\\b'+q+'\\s+(-?[\\d.]+)','i').exec(m[2]);return x?+x[1]:NaN},k=m[1].toUpperCase(),f={k:k[0]==='P'?'PK':k.slice(0,2),f:n('Fc'),g:n('Gain'),q:n('Q')};if(Number.isNaN(f.q)&&f.k!=='PK')f.q=.71;if(goodFilter(f))out.push(f)}return out.slice(0,PEQMOST)};
const savedEq=()=>(e=>levels(e?.bands)?oneSwitch({on:!!e.on,name:String(e.name||'Custom'),own:!!e.own,bands:limited(e.bands),phones:phonesOf(e.phones),v:2},e.v):{on:false,name:'Flat',own:false,bands:Array(18).fill(0),phones:phonesOf(e?.phones),v:2})(HD.store.get('eq'));
/* up to 3.3 the button at the top was only for the bands. Whoever had them off and the filters for headphones on goes on hearing just those. Bands without a name are kept as a preset */
const oneSwitch=(e,v)=>{if(v||e.on||!e.phones.on)return e;if(e.name==='Custom'&&e.bands.some(b=>b))HD.store.change('presets',ps=>[...ps,{name:free('Before the update',ps),bands:e.bands}],[]);e={...e,on:true,name:'Flat',own:false,bands:Array(e.bands.length).fill(0)};HD.store.put('eq',e);return e};
let eq=savedEq();function readEq(){eq=savedEq();if(snd.on)chain();HD.refresh('eq');tell('eq')}Object.defineProperty(HD,'eq',{get:()=>eq});
/* the bands of the preset that is chosen, as they were before any change. Flat has none: a change to it makes a curve of your own */
const allTheirs=()=>({...PRESETS,...packOf()?.presets,...window.INFO?.presets}),presetNow=()=>{const b=eq.own?HD.store.get('presets',[]).find(p=>p.name===eq.name)?.bands:eq.name==='Flat'?null:allTheirs()[eq.name];return levels(b)?limited(b):null},
  eqChanged=()=>{const b=presetNow();return!!b&&(b.length!==eq.bands.length||b.some((v,i)=>v!==eq.bands[i]))},eqName=()=>eq.name+(eqChanged()?', changed':'');
/* after it is turned off, the song stays as loud as it was. Or whatever is louder would seem to be better */
let matching=false;HD.on('song',()=>{if(!matching)return;matching=false;if(snd.on)gains();HD.refresh('eq')});
function gains(){const t=snd.context.currentTime;snd.bands.forEach((b,i)=>b.gain.setTargetAtTime(eq.on?eq.bands[i]:0,t,.03));{const age=ageBands();snd.age?.forEach((b,i)=>b.gain.setTargetAtTime(eq.on?age[i]:0,t,.03))}const{down,same}=eqDown();snd.pre.gain.setTargetAtTime(10**(-(eq.on?down:matching?same:0)/20),t,.03)}
function chain(){snd.pre.disconnect();for(const b of[...snd.phones||[],...snd.age||[],...snd.bands])b.disconnect();const rate=snd.context.sampleRate;snd.phones=eq.on&&eq.phones.on?audibleOf(eq.phones.filters,rate).map(f=>snd.context.createIIRFilter(...peqSums(f,rate))):[];const make=all=>FREQUENCIES[all.length].map((f,i)=>{const b=snd.context.createBiquadFilter();b.type='peaking';b.frequency.value=f;b.Q.value=bandQ(all.length);b.gain.value=eq.on?all[i]:0;return b});snd.bands=make(eq.bands);snd.age=byAge()?make(ageBands()):[];
  let last=snd.pre;for(const b of[...snd.phones,...snd.age,...snd.bands])last=last.connect(b);last.connect(snd.analyser);gains()}
HD.setEq=change=>{if(change.bands&&!levels(change.bands))return;const n=eq.bands.length,was=eq.on;eq={...eq,...change};if(eq.on)matching=false;else if(was&&snd.on)matching=true;eq.bands=limited(eq.bands);eq.phones=phonesOf(eq.phones);HD.store.put('eq',eq);if(snd.on)eq.bands.length===n&&!change.phones&&(eq.on===was||!eq.phones.on)?gains():chain();tell('eq')};

const HEADPHONES=/\b(kz|moondrop|sony|skullcandy|sennheiser|akg|audio-technica|beyerdynamic|bose|jbl|shure|hifiman|airpods|buds|iem|(head|ear)phones?)\b/i;
const toolsNote=body=>{const d=el('div',null,body,'none');d.append(ic('vol'));const p=el('p','',d),b=el('button','Turn on the sound tools',d,'btn go');b.onclick=snd.ask;
  d.update=()=>{p.textContent=HD.source.supportsDirectAudio?'Click below or press Play to turn on the equaliser, spectrum and meters.':'This needs access to your music folder. The page only reads it. After the browser restarts, it asks again the first time you press play.'};d.update();return d};
HD.on('tools',()=>{if(LIB&&!scan_&&!narrow.matches&&!tablet.matches&&[...drawn].some(k=>TOOLPANELS.includes(k)))layout(false)});
HD.panel('eq','Equaliser',(body,tools)=>{const note=toolsNote(body),on=el('button','',tools,'btn right'),box=el('div',null,body);box.id='eq';
  const row=el('div',null,box,'row'),pick=el('select',null,row);pick.setAttribute('aria-label','Preset');
  const keep=el('button','Save',row,'btn keep'),undo=el('button','Undo',row,'btn undo'),save=el('button','Save as…',row,'btn save'),feqIn=el('input',null,row),info=el('div','',box,'m s'),aged=el('label',null,box,'c aged_'),ageOn=el('input',null,aged),ageSaid=el('span','',aged),bands=el('div',null,box);bands.id='bands';const phones=phonesPart(box,()=>head(),()=>paint());
  ageOn.type='checkbox';ageOn.onchange=()=>HD.setAge(ageOn.checked);aged.hint='Brings back warmth and takes the sharpness off, as far as the recording needs it. It works together with any other preset';
  const paintAge=()=>{ageOn.checked=byAge();const y=yearMade(cur),a=ageNow();ageSaid.textContent='Even out old recordings by their year'+(!byAge()||!cur?'':a?'. This one: '+y+', “'+a[0]+'”':AGENAMES.includes(eq.name)&&!eq.own?'. Not while one of these presets is chosen':y?'. This one: '+y+', as it is':'. This one has no year')};
  feqIn.type='file';feqIn.accept='.feq,.json';feqIn.hidden=true;
  const own=()=>HD.store.get('presets',[]),edited=()=>presetNow()?{}:{name:'Custom',own:false};
  keep.hint='Keep the changes in this preset';undo.hint='Back to the preset as it was';
  pick.onchange=()=>{const v=pick.value,theirs=allTheirs();if(!v||v==='Custom')return;if(v==='Flat')HD.setEq({name:v,own:false,bands:Array(eq.bands.length).fill(0)});else if(v.startsWith('own:')){const p=own().find(p=>p.name===v.slice(4));HD.setEq({on:true,name:p.name,own:true,bands:p.bands})}else if(theirs[v])HD.setEq({on:true,name:v,own:false,bands:theirs[v]});paint()};
  const count_=n=>{if(n!==eq.bands.length){const flat=eq.bands.every(v=>v===0);HD.setEq({...flat?{name:'Flat',own:false}:edited(),bands:resampleEq(eq.bands,n)});paint()}};
  feqIn.onchange=async()=>{const f=feqIn.files[0];feqIn.value='';if(!f)return;const text=await f.text();
    let b=parseFeq(text),name=f.name.replace(/\.[^.]+$/,'');
    if(!b)try{const j=JSON.parse(text);if(levels(j))b=limited(j);else if(j&&typeof j==='object'){let added=0;for(const[k,v]of Object.entries(j))if(levels(v)){HD.store.change('presets',ps=>[...ps.filter(p=>p.name!==k),{name:k,bands:limited(v)}],[]);added++}if(added){HD.say('Imported '+many(added,'preset')+'.');return paint()}}}catch(e){}
    if(!b)return HD.say('Could not read equaliser preset from '+f.name+'.');
    HD.setEq({on:true,name,own:true,bands:b});HD.store.change('presets',ps=>[...ps.filter(p=>p.name!==name),{name,bands:b}],[]);HD.say('Imported '+name+' ('+b.length+' bands).');paint()};
  on.hint='Compare with and without';on.onclick=()=>{HD.setEq({on:!eq.on});paint()};
  undo.onclick=()=>{HD.setEq({bands:presetNow()});paint()};
  keep.onclick=()=>{const name=eq.name,old=presetNow(),write=bands=>HD.store.change('presets',ps=>ps.map(p=>p.name===name?{name,bands}:p),[]);write(eq.bands);HD.say('Saved '+name+'.',()=>write(old))};
  save.onclick=async()=>{const name=await askName('Name of this preset',eq.name==='Custom'||eq.name==='Flat'?'':eq.name);if(!name)return;HD.setEq({name,own:true});HD.store.change('presets',ps=>[...ps.filter(p=>p.name!==name),{name,bands:eq.bands}],[]);HD.say('Saved '+name+'.');paint()};
  const forget=()=>{const old=own(),name=eq.name;HD.setEq({name:'Custom',own:false});HD.store.change('presets',ps=>ps.filter(p=>p.name!==name),[]);HD.say('Deleted '+name+'.',()=>{HD.store.change('presets',ps=>[...ps,old.find(p=>p.name===name)],[]);paint()});paint()};
  /* the curve of all filters, behind the sliders and at their scale. Between two sliders are the frequencies between theirs */
  const SVG='http://www.w3.org/2000/svg',KNOB=14,picture=document.createElementNS(SVG,'svg'),[area,zero,line]=['area_','zero_','curve_'].map(c=>{const p=document.createElementNS(SVG,'path');p.setAttribute('class',c);picture.append(p);return p});picture.setAttribute('aria-hidden','true');
  const curve=()=>{const all=[...bands.querySelectorAll('input')],a=all[0],z=all.at(-1)?.parentNode;if(!a?.offsetHeight)return;const F=FREQUENCIES[all.length],o=bands.getBoundingClientRect(),left=o.left-bands.scrollLeft,X=all.map(i=>{const r=i.getBoundingClientRect();return r.left+r.width/2-left}),r=a.getBoundingClientRect(),high=r.height,wide=z.getBoundingClientRect().right-left,mid=r.top+high/2-o.top,one=(high-KNOB)/2/LOUDEST;
    const rate=eqRate(),at=curveOf(eqFilters(),rate),points=[];let i=0;for(let x=0;x<=wide;x+=2){while(i<F.length-2&&X[i+1]<x)i++;const hz=F[i]*(F[i+1]/F[i])**((x-X[i])/(X[i+1]-X[i])),dB=at(Math.min(hz,rate*.499));points.push(x.toFixed(1)+' '+(mid-one*Math.max(-LOUDEST,Math.min(LOUDEST,dB))).toFixed(2))}
    picture.style.width=wide+'px';picture.style.height=bands.clientHeight+'px';line.setAttribute('d','M'+points.join('L'));zero.setAttribute('d','M0 '+mid+'H'+wide);area.setAttribute('d','M0 '+mid+'L'+points.join('L')+'V'+mid+'Z')};
  new ResizeObserver(curve).observe(bands);
  const head=()=>{const{down,same}=eqDown();info.textContent=eq.on&&down>.05?'Turned down '+down.toFixed(1)+' dB, so the boost does not distort.'+(twiceOver()?' Your headphones are evened out twice, see below.':''):matching&&same>.05?'As loud as with it until the next song, so that you compare only the sound.':'\u00a0';curve()};
  /* a preset that was changed has a line of its own at the top of the list, so that choosing it again brings it back */
  const named=()=>{const changed=eqChanged(),id=(eq.own?'own:':'')+eq.name;pick.querySelector('.now_')?.remove();if(changed){const o=el('option',eqName(),null,'now_');o.value='';pick.prepend(o)}pick.value=changed?'':id;if(pick.selectedIndex<0)pick.value='Custom';undo.hidden=!changed;keep.hidden=!changed||!eq.own};
  const paint=()=>{note.update?.();note.hidden=snd.on;box.hidden=on.hidden=!snd.on;if(!snd.on)return;on.textContent=eq.on?'On':'Off';on.classList.toggle('go',eq.on);on.setAttribute('aria-pressed',eq.on);
    const pack=packOf(),packPresets=pack?.presets||{},packCats=pack?.categories||{};
    const theirs=allTheirs(),names=Object.keys(theirs),mine=names.filter(n=>HEADPHONES.test(n));
    const moreNames=[...new Set([...Object.keys(PRESETS),...Object.keys(window.INFO?.presets||{})])].filter(n=>!mine.includes(n)&&!AGENAMES.includes(n)&&(!packPresets[n]||window.INFO?.presets?.[n]));
    const packOnly=Object.keys(packPresets).filter(n=>!mine.includes(n)&&!moreNames.includes(n));
    const genres=packOnly.filter(n=>packCats[n]==='Genres'),tones=packOnly.filter(n=>packCats[n]!=='Genres');
    pick.replaceChildren();
    for(const[label,list]of[['',['Flat','Custom']],['Saved by you',own().map(p=>p.name)],['Your headphones',mine],['Age of the recording',[...AGENAMES]],['Genres',genres],['Tone & space',tones],['More',moreNames]]){if(!list.length)continue;const p=label?el('optgroup',null,pick):pick;if(label)p.label=label;for(const n of list.sort(label&&label!=='Age of the recording'?compare:()=>0))el('option',n,p).value=label==='Saved by you'?'own:'+n:n}
    named();paintAge();phones.paint();bands.replaceChildren(picture);bands.classList.toggle('off_',!eq.on);box.classList.toggle('off',!eq.on);
    FREQUENCIES[eq.bands.length].forEach((f,i)=>{const l=el('label',null,bands),v=el('span',eq.bands[i].toFixed(1),l,'num'),r=el('input',null,l);r.type='range';r.min=-LOUDEST;r.max=LOUDEST;r.step=.1;r.dataset.notch=.5;r.value=eq.bands[i];fill(r);r.hint='Double-click for 0';r.setAttribute('aria-label',f+' Hz');el('span',f>=1000?f/1000+'k':f,l,'m');
      r.oninput=()=>{fill(r);const x=+r.value;v.textContent=x.toFixed(1);HD.setEq({...edited(),bands:eq.bands.with(i,x)});named();head();phones.offer()};r.ondblclick=()=>{r.value=0;r.oninput()}});head()};
  const again=()=>{HD.refresh('eq');tell('eq')};watchers.push(k=>(k==='presets'||k==='phones')&&again());HD.onLibrary(again);
  return{paint,extras:()=>[{t:'Bands',i:'eq',sub:()=>[10,15,18].map(n=>({t:n+' bands',on:eq.bands.length===n,f:()=>count_(n)}))},{t:'Import a preset…',i:'folder',f:()=>feqIn.click()},...eq.own&&presetNow()?[{t:'Delete '+eq.name,i:'bin',f:forget}]:[],{t:'For headphones',i:'vol',sub:()=>phones.extras()}]}});
HD.on('tools',()=>HD.refresh('eq','spectrum'));

/* ---- spectrum ---- the live view, or bars or the waveform. It draws only while its panel is on screen and something plays */
const TURBO=()=>{const l=DSP.lut('Turbo');return Array.from({length:256},(_,i)=>'rgb('+l.slice(4*i,4*i+3)+')')};
HD.panel('spectrum','Spectrum',(body,tools)=>{const note=toolsNote(body),COLOURS=TURBO(),turbo=v=>COLOURS[Math.max(0,Math.min(255,Math.round(v*255)))];
  const kind=el('select',null,tools),hold=action(tools,'lv','hold','Hold: keep the average of now as a line, to compare with',()=>view.hold()),freeze=action(tools,'lv','freeze','Freeze: stop the picture. The music goes on',()=>view.freeze()),gear=action(tools,'lv','gear','Settings of the live view'),big=action(tools,'lv','full','Only the picture, full screen');
  const c=el('canvas',null,body),x=c.getContext('2d',{alpha:false,willReadFrequently:true});kind.setAttribute('aria-label','Display');for(const[k,n]of[['live','Live'],['whole','Whole song'],['bars','Bars'],['wave','Waveform'],['visuals','Visuals']])el('option',n,kind).value=k;
  gear.onclick=()=>liveSheet(gear);big.onclick=()=>HD.picture();view.marks=()=>{hold.setAttribute('aria-pressed',!!view.held);freeze.setAttribute('aria-pressed',view.frozen)};view.marks();view.build(body.parentNode,body,k=>{kind.value=k;run()});whole.build(body);HD.visuals.build(body,kind);
  const way=el('select',null,null,'way');kind.after(way);way.setAttribute('aria-label','View');for(const[k,n]of Object.entries(choices.view))el('option',n,way).value=k;way.onchange=()=>view.set({view:way.value});const marks=view.marks;view.marks=()=>{marks();way.value=view.look.view};view.marks();
  const kindOf=()=>{kind.value=setting('viz','live');if(!kind.value)kind.value='live'};kindOf();HD.on('look',()=>{const was=kind.value;kindOf();if(kind.value!==was){c.width=0;run()}});kind.onchange=()=>{setSetting('viz',kind.value);c.width=0;run()};let going=0,peaks=[],still=0;const D=new Float32Array(4096),T=new Float32Array(8192);
  const hz=t=>25*720**t,loud=(low,high)=>{const step=snd.context.sampleRate/8192,i=low/step,j=high/step;let m=-200;if(j-i<1.5){const k=Math.floor(i),t=i-k;m=D[k]*(1-t)+D[k+1]*t}else for(let k=Math.floor(i);k<j&&k<4096;k++)if(D[k]>m)m=D[k];return Math.max(0,Math.min(1,(m+92)/76))||0};
  const frame=()=>{going=0;if(!snd.on||kind.value==='live'||kind.value==='whole'||kind.value==='visuals'||!HD.ui.shown('spectrum')||!c.isConnected)return;still=sounding()?0:still+1;const r=devicePixelRatio,W=Math.round(c.clientWidth*r),H=Math.round(c.clientHeight*r);if(still<90)going=requestAnimationFrame(frame);if(!W||!H)return;
    const back=getComputedStyle(P.spectrum.root).backgroundColor,ground=getComputedStyle(document.body).backgroundColor;if(c.width!==W||c.height!==H){c.width=W;c.height=H;peaks=[]}
    snd.analyser.getFloatFrequencyData(D);for(const v of[ground,back]){x.fillStyle=v;x.fillRect(0,0,W,H)}
    if(kind.value==='wave'){snd.analyser.getFloatTimeDomainData(T);x.strokeStyle=turbo(.75);x.lineWidth=1.5*r;x.beginPath();for(let i=0;i<2048;i++)x.lineTo(i/2047*W,H/2-T[i]*H*.48);x.stroke();return}
    const n=Math.max(16,Math.floor(W/(9*r))),w=W/n,seg=4*r;for(let i=0;i<n;i++){const v=loud(hz(i/n),hz((i+1)/n)),q=peaks[i]=Math.max(v,(peaks[i]||0)-.006);for(let y=0;y<v*H;y+=seg){x.fillStyle=turbo(.14+y/H*.8);x.fillRect(i*w+r,H-y-seg+r,w-2*r,seg-r)}if(q>.01){x.fillStyle=turbo(.14+q*.8);x.fillRect(i*w+r,H-q*H,w-2*r,1.5*r)}}};
  const run=()=>{const on=snd.on,alive=on&&kind.value==='live',all=on&&kind.value==='whole',vis=on&&kind.value==='visuals',seen=HD.ui.shown('spectrum');note.hidden=on;kind.hidden=!on;c.hidden=!on||alive||all||vis;for(const b of tools.querySelectorAll('.lv'))b.hidden=!alive&&!(all&&(b===gear||b===big))&&!(vis&&b===big);way.hidden=!alive;view.show(alive&&seen);whole.see(all&&seen);HD.visuals.see(vis&&seen);still=0;if(!going&&on&&!alive&&!all&&!vis)going=requestAnimationFrame(frame)};
  HD.on('state',()=>{if(sounding())run()});HD.on('layout',run);return{paint:run}});
/* only the picture, on the whole screen */
HD.picture=()=>{const r=P.spectrum.root;if(document.fullscreenElement===r)return document.exitFullscreen();const go=()=>r.requestFullscreen().then(()=>view.wake()).catch(()=>HD.say('The browser did not allow full screen.'));if(!r||!HD.ui.shown('spectrum'))return HD.say('Open the Spectrum panel first.');go()};

/* ---- skipping silence ---- quieter than -60 dB counts as silence */
const QUIET=.001;let skip=setting('skip',true),silentFrom=null;
HD.setSkip=v=>{skip=v;$('skip').checked=v;setSetting('skip',v)};$('skip').checked=skip;$('skip').onchange=()=>HD.setSkip($('skip').checked);
/* how many seconds a song is silent at its start, up to 10. The first 3 MB are enough to tell. Over a network half a MB is tried first, since most songs begin at once */
snd.lead=async file=>{for(const PART of file instanceof HttpSliceReader?[5e5,3e6]:[3e6])try{const b=await new OfflineAudioContext(2,1,44100).decodeAudioData(await file.slice(0,PART).arrayBuffer()),n=Math.min(b.length,b.sampleRate*10);let first=n;
  for(let k=0;k<b.numberOfChannels;k++){const d=b.getChannelData(k);for(let i=0;i<first;i++)if(Math.abs(d[i])>QUIET){first=i;break}}if(first<n||PART===3e6)return first===b.length&&file.size<=PART?0:first/b.sampleRate}catch(e){}return 0};
/* the next song waits where its sound starts. A song that was clicked starts at once, and jumps ahead when this is known */
async function skipLead(a,file,mark){const mine=mark||a.blob,t=await snd.lead(file);if((mark?a.u:a.blob)!==mine||t<.3)return;a.from=t-.1;const go=()=>{if((mark?a.u:a.blob)===mine&&a.currentTime<a.from)a.currentTime=a.from};if(a.readyState)go();else a.addEventListener('loadedmetadata',go,{once:true})}
/* whether the end of the song that plays has been silent for 1.5 seconds. Measured before the equaliser, and without the levelling */
const heardNow=new Float32Array(16384);
function endIsSilent(a){const left=a.duration-a.currentTime;if(!snd.on||!skip||fadeFor||!want||!(left<15)||left<.3||repeat!=='one'&&follows()<0){silentFrom=null;return false}
  snd.tap.getFloatTimeDomainData(heardNow);let top=0;for(const v of heardNow)if(Math.abs(v)>top)top=Math.abs(v);if(top/Math.max(a.volume,.0001)>QUIET){silentFrom=null;return false}silentFrom??=a.currentTime;return a.currentTime-silentFrom>=1.2}
