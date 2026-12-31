/* ---- words that sound the same ---- Tamil in English letters is spelled in many ways: "kaadhal" and "kadhal", "vaaranam" and "varanam". Two words with the same key sound the same */
const heardAs=new Map(),soundOf=w=>{let k=heardAs.get(w);if(k==null){k=!/^[a-z]+$/.test(w)?w:w.replace(/zh/g,'l').replace(/ksh|sh|ch/g,'s').replace(/t+h+|d+h+/g,'0').replace(/ph|f/g,'p').replace(/([bgkj])h/g,'$1').replace(/x/g,'ks').replace(/ck|[cqg]/g,'k').replace(/[jz]/g,'s').replace(/b/g,'p').replace(/d/g,'t').replace(/w/g,'v')
    .replace(/aiy/g,'ay').replace(/ee|ii/g,'i').replace(/oo/g,'u').replace(/ae/g,'e').replace(/ou/g,'o').replace(/y(?![aeiou])/g,'i').replace(/h/g,'').replace(/(.)\1+/g,'$1')||w;heardAs.set(w,k)}return k};
/* of folded text, with a space in front of every word */
const sounds=x=>{let o='';for(const w of x.split(' '))if(w)o+=' '+soundOf(w);return o};
/* short words would sound like too many others, so they have to be spelled right */
const alike=(want,keys,x,z)=>keys.every((k,i)=>k.length>2?z.includes(' '+k):x.includes(' '+want[i]));
const alikeOf=s=>s.z_??=sounds(wordsOf(s).replace(/ {2}\S+/g,''));

/* ---- versions of one song ---- the same title, without what is in brackets, on albums with the same name */
const bare=t=>sounds(HD.fold(t.replace(/[([].*?[)\]]/g,' ')))||sounds(HD.fold(t)),versionKey=s=>s.v_??=bare(s.t)+'|'+bare(s.al.t);
const versions=()=>groupCache.versions??=(()=>{const m=new Map();for(const s of HD.songs){const k=versionKey(s),l=m.get(k);l?l.push(s):m.set(k,[s])}for(const[k,l]of m)if(l.every(s=>s.al===l[0].al))m.delete(k);return m})();
HD.versionsOf=s=>s.al&&!s.gone&&versions().get(versionKey(s))||[];
/* where it is from, as far as the name of its folder tells */
const sourceOf=s=>{const p=s.al.p.split('/').at(-1)||TOP,x=(/\)\s*-\s*(.*)$/.exec(p)?.[1]||p).replace(/ - \d+-[\d.]+$/,'');return x.replace(/^UNK$/,'Source not known').replace(/^ACD\b/,'CD').replace(/^WEB\b/,'Download').replace(/^VINYL\b/,'Vinyl')};
/* in Details its quality has a column of its own */
const aboutVersion=(s,all,column)=>[sourceOf(s),column?'':quality(s.al.q),/instrumental|karaoke/i.test(s.t+s.al.p)?'instrumental':'',s.d&&s.d<.6*Math.max(...all.map(x=>x.d||0))?'short':''].filter(Boolean).join(' · ');
