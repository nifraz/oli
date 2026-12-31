/* ---- who sings ---- many lyrics say above a verse whose it is: "Male:", "பெண்:", "Male & Chorus:". The voices are m, f, b for both, c for a chorus, and nothing where it isn't said */
const VOICES=new Map(Object.entries({m:'male males men ஆண் ஆண்கள்',f:'female females women பெண் பெண்கள்',b:'both இருவர் இருவரும்',c:'chorus chorous all group child children childrens குழு குழுவினர் ஆண்குழு பெண்குழு அனைவரும் குழந்தை குழந்தைகள்',
  '':'voice voices solo rap humming spoken dialogue ஹம்மிங் வசனம்'}).flatMap(([v,t])=>t.split(' ').map(w=>[w,v])));
/* the voice in a label, or null if it is something else, such as "Notes". With "&" a chorus only joins in, and without it, as in "Female Chorus", it is the chorus that sings */
const voiceIn=label=>{const all=label.normalize('NFC').toLowerCase().replace(/^[\s([{]+/,'').replace(/[([{][^)\]}]*[)\]}]?/g,' ').split(/[&+/,]|\band\b|\bwith\b|மற்றும்/).map(part=>{
    const vs=part.split(/[^\p{L}\p{M}]+/u).filter(Boolean).map(w=>VOICES.get(w)),has=v=>vs.includes(v);return!vs.length||has(undefined)?null:has('c')?'c':has('b')||has('m')&&has('f')?'b':has('m')?'m':has('f')?'f':''}),has=v=>all.includes(v);
  return has(null)?null:has('b')||has('m')&&has('f')?'b':has('m')?'m':has('f')?'f':has('c')?'c':''};
/* the voice of each line. A label holds until the next one or the end of its verse */
const voicesOf=HD.voices=lines=>{let now='',bare=false;return lines.map(t=>{if(!t.trim()){if(!bare)now='';return''}const m=/^([^:：]{1,60})[:：][\s)\]}]*(.*)$/.exec(t),v=m&&voiceIn(m[1]);if(v!=null){now=v;bare=!m[2]}else bare=false;return now})};

/* ---- one part of a duet ---- the lines of the other voice are dimmed, so that you sing your own. All others stay as they are */
const partChoice=el('select',null,sing.querySelector('.tools_'),'part_');partChoice.setAttribute('aria-label','Your part');for(const[v,t]of[['','Both parts'],['m','Male part'],['f','Female part']])el('option',t,partChoice).value=v;
function paintParts(lines){const vs=lines?voicesOf(lines.map(x=>x.t)):[],duet=vs.includes('m')&&vs.includes('f');if(duet)lines.forEach((x,i)=>vs[i]&&x.e?.classList.add('v-'+vs[i]));partChoice.hidden=!duet;const mine=partChoice.value=setting('part','')||'';for(const v of['m','f'])singWords.classList.toggle('sings-'+v,duet&&mine===v)}
partChoice.hidden=true;partChoice.onchange=()=>{setSetting('part',partChoice.value);for(const v of['m','f'])singWords.classList.toggle('sings-'+v,partChoice.value===v)};
