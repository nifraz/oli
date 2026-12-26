/* ---- Tamil script in English letters ---- as film lyrics are mostly written: a sound is hard at the start of a word or when doubled, and soft between vowels and after n or m */
const VOWELS={'அ':'a','ஆ':'aa','இ':'i','ஈ':'ee','உ':'u','ஊ':'oo','எ':'e','ஏ':'e','ஐ':'ai','ஒ':'o','ஓ':'o','ஔ':'au'},SIGNS={'ா':'aa','ி':'i','ீ':'ee','ு':'u','ூ':'oo','ெ':'e','ே':'ae','ை':'ai','ொ':'o','ோ':'o','ௌ':'au','்':''};
const PLAIN={'ங':'ng','ஞ':'gn','ண':'n','ந':'n','ம':'m','ய':'y','ர':'r','ல':'l','வ':'v','ழ':'zh','ள':'l','ன':'n','ஜ':'j','ஷ':'sh','ஸ':'s','ஹ':'h','ஶ':'sh','ஃப':'f','க்ஷ':'ksh'};
/* hard, soft, doubled. A last one that only leads over to the next word, as in பட்டுப் பூச்சி, is not written */
const STOPS={'க':['k','g','kk'],'ச':['s','s','ch'],'ட':['t','d','tt'],'த':['th','dh','th'],'ப':['p','b','pp'],'ற':['r','r','tr']},NASAL='ஙஞணநமன',TAMIL=/[\u0b80-\u0bff]/;
HD.latin=text=>text.normalize('NFC').replace(/[\u0b82-\u0bff]+/g,(w,at,all)=>{const over=/([கசதப])்$/.exec(w)?.[1];if(over&&w.length>2&&all.slice(at+w.length).trimStart()[0]===over)w=w.slice(0,-2);let out='';const u=[...w.matchAll(/(ஃப|க்ஷ|[க-ஹ])([\u0bbe-\u0bcd]?)|([அ-ஔ])|./g)];
  u.forEach(([all_,c,sign,vowel],i)=>{if(vowel)out+=VOWELS[vowel];if(!c){if(/[௦-௯]/.test(all_))out+=all_.charCodeAt()-0xbe6;return}const p=u[i-1],n=u[i+1]?.[1],dead=p?.[2]==='்'?p[1]:null,stop=STOPS[c];let x;
    if(!stop)x=c==='ங'&&n==='க'||c==='ஞ'&&n==='ச'?'n':PLAIN[c]??'';else if(sign==='்'&&n===c)x='';else if(dead===c)x=stop[2];else if(dead&&NASAL.includes(dead))x=c==='ச'?dead==='ஞ'?'j':'s':c==='ற'?'dr':stop[1];
    else if(!p||sign==='்')x=stop[0];else if(STOPS[dead])x=c==='ச'?'ch':stop[0];else x=stop[1];
    out+=x+(sign==='ே'&&i<u.length-1?'e':sign?SIGNS[sign]:'a')});return out});
/* names written in Tamil are found in English letters too */
const indexTamil=()=>{for(const a of every)for(const s of a.s){const t=[s.t,a.t,...s.a].filter(t=>TAMIL.test(t));if(t.length)s.x_+=index(t.map(HD.latin))}};
indexTamil();HD.onLibrary(indexTamil);
