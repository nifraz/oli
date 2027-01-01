/* ---- the objects of the other skins ---- each is 320 by 204, as the cassette is, so that one takes the place of another in the mini player. See THINGS in 8w-things.js.
   Bars and lamps are drawn once. A step only says how many of them are lit, and how high they are once the song is measured */
const thOf=o=>o?.s?Math.max(0,Math.min(1,o.p||0)):0,thWave=o=>o?.s?whole.of(o.s)?.wave||null:null,thBy=(s,f='a')=>s?list((s[f]?.length?s[f]:s.a)||[]):'',thTitle=s=>s?s.t||'':'Nothing is playing';
/* bars at x, on the line y, up to h high. up: they grow from their foot, or else both ways */
const thBars=(n,x,step,w,cls='th-bar')=>Array.from({length:n},(_,i)=>`<rect class="${cls}" x="${(x+i*step).toFixed(1)}" width="${w}" y="0" height="0"/>`).join('');
const thRaise=(box,o,y,h,up,least=2)=>{const all=box.querySelectorAll('.th-bar'),w=thWave(o),k=(o?.s?.i||'')+(w?'+':'-');if(!all.length)return;if(box.raised!==k||all[0].getAttribute('height')==='0'){box.raised=k;const v=loudAt(w);all.forEach((e,i)=>{const q=Math.max(least,v((i+.5)/all.length)*h);e.setAttribute('height',q.toFixed(1));e.setAttribute('y',(up?y-q:y-q/2).toFixed(1))})}};
/* the first of them are lit, as far as the song is */
const thLight=(box,q,part)=>{const all=box.querySelectorAll(q),n=Math.round(part*all.length);all.forEach((e,i)=>{if(e.classList.contains('lit')!==i<n)e.classList.toggle('lit',i<n)})};
const thOn=(box,o)=>box.classList.toggle('on',!!(o?.s&&o?.on));

/* the arm of the record: how far it is turned, so that the needle is on the first groove at 0 and on the last one at 1 */
const ARM={x:236,y:36,cx:104,cy:96,long:120,from:76,to:36},armAt=p=>{const{x,y,cx,cy,long,from,to}=ARM,d=Math.hypot(cx-x,cy-y),r=from+(to-from)*p;return(Math.atan2(cy-y,cx-x)-Math.acos((d*d+long*long-r*r)/(2*d*long)))*180/Math.PI};
/* lamps in three rows, the shortest at the top: [x, y] of each, in the order they are lit */
const LAMPS=[[7,84],[9,124],[11,168]].flatMap(([n,y])=>Array.from({length:n},(_,i)=>[160+(i-(n-1)/2)*27,y]));

/* the disc: its middle, how big it is, and where the first song begins */
const DISC={x:237,y:83,r:70,from:23};
Object.assign(THINGS,{
  radio:{name:'Radio',w:320,h:204,
    text:{one:[44,92,56,9,'th-dial'],two:[100,92,48,9,'th-dial'],three:[172,92,56,9,'th-dial'],four:[226,92,52,9,'th-dial'],t:[66,150,188,15,'th-gold th-mid th-title'],a:[66,171,188,10,'th-gold th-mid']},
    values:o=>({one:'Colombo',two:'Tiruchi',three:'Madras',four:'Madurai',t:thTitle(o?.s),a:thBy(o?.s)}),
    svg:(o,id)=>`<defs><linearGradient id="th-wood-${id}" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#8a5a35"/><stop offset=".5" stop-color="#6d4023"/><stop offset="1" stop-color="#4b2914"/></linearGradient>`+
      `<pattern id="th-cloth-${id}" width="5" height="5" patternUnits="userSpaceOnUse"><rect width="5" height="5" fill="#b99a63"/><path d="M0 0H5M0 0V5" stroke="#8a6d3d" stroke-width="1.3"/></pattern>`+
      `<radialGradient id="th-knob-${id}" cx=".38" cy=".32"><stop stop-color="#a87850"/><stop offset=".6" stop-color="#4a2a17"/><stop offset="1" stop-color="#24120a"/></radialGradient>`+
      `<radialGradient id="th-lit-${id}" cx=".5" cy=".4" r=".7"><stop stop-color="#5b3712"/><stop offset="1" stop-color="#2a1608"/></radialGradient></defs>`+
      `<rect x="1" y="1" width="318" height="202" rx="24" fill="url(#th-wood-${id})" stroke="#2c1609" stroke-width="2"/><rect x="7" y="7" width="306" height="190" rx="19" fill="none" stroke="#d9a35c" stroke-width="1.4"/>`+
      `<rect x="20" y="20" width="280" height="62" rx="11" fill="url(#th-cloth-${id})" stroke="#2c1609"/><rect x="20" y="88" width="280" height="54" rx="6" fill="url(#th-lit-${id})" stroke="#1a0c04"/>`+
      `<circle cx="160" cy="51" r="18" fill="#2c1609"/><circle cx="160" cy="51" r="15.5" fill="#0c3a1c"/><path class="th-eye" d="M160 51 L175.5 51 A15.5 15.5 0 1 1 160 35.5 Z" fill="#54e38a"/><circle cx="160" cy="51" r="5" fill="#0a1a10"/>`+
      `<g fill="#d9a35c">${thBars(66,29,4,1.5)}</g><rect class="th-needle" x="28" y="90" width="2.4" height="50" fill="#ff4a2e"/>`+
      [36,284].map(x=>`<circle cx="${x}" cy="168" r="17" fill="#1e0f07"/><circle cx="${x}" cy="168" r="15" fill="url(#th-knob-${id})" stroke="#d9a35c" stroke-width="1"/><path d="M${x} 157v7" stroke="#e9c58b" stroke-width="1.6"/>`).join(''),
    /* the green eye closes with the sound. Without a measured song it rests half open */
    step(box,o){const p=thOf(o),w=thWave(o),live=o?.s&&o?.on&&w?loudAt(w)(p):0,open=(o?.s&&o?.on?300-live*250:250)*Math.PI/180,at=a=>(160+15.5*Math.sin(a)).toFixed(1)+' '+(51-15.5*Math.cos(a)).toFixed(1),half=(2*Math.PI-open)/2;
      box.querySelector('.th-eye')?.setAttribute('d',`M160 51 L${at(Math.PI-half+Math.PI)} A15.5 15.5 0 ${2*half>Math.PI?1:0} 1 ${at(half)} Z`);thRaise(box,o,138,28,true,3);thLight(box,'.th-bar',p);const n=box.querySelector('.th-needle');if(n)n.style.transform='translateX('+(p*262).toFixed(1)+'px)';thOn(box,o)}},

  record:{name:'Record',w:320,h:204,
    text:{t:[202,109,110,15,'th-ink th-title th-two'],a:[202,152,110,10,'th-ink'],side:[202,165,110,9,'th-ink th-faint']},
    values(o){const s=o?.s||null;return{t:thTitle(s),a:thBy(s),side:s?.al?[s.al.t,HD.sides(s.al.s||[])?'Side '+tapeSide(s):''].filter(Boolean).join(', '):''}},
    svg:(o,id)=>{const{cx,cy,x,y,long}=ARM;let g='';for(let r=78;r>32;r-=2.3)g+=`<circle cx="${cx}" cy="${cy}" r="${r.toFixed(1)}" fill="none" stroke="#fff" stroke-opacity="${Math.round(r*7)%3?.07:.13}" stroke-width=".6"/>`;
      return `<defs><linearGradient id="th-plinth-${id}" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#8b5a37"/><stop offset="1" stop-color="#5a3219"/></linearGradient><radialGradient id="th-steel-${id}" cx=".35" cy=".3"><stop stop-color="#fdfdfd"/><stop offset=".5" stop-color="#aeb4b9"/><stop offset="1" stop-color="#6f767c"/></radialGradient></defs>`+
      `<rect x=".5" y=".5" width="319" height="203" rx="8" fill="#efe6d4" stroke="#0003"/><path d="M1 178H319V196Q319 203 312 203H8Q1 203 1 196Z" fill="url(#th-plinth-${id})"/>`+
      `<circle cx="${cx}" cy="${cy}" r="86" fill="#cfc6b4"/><circle cx="${cx}" cy="${cy}" r="82" fill="#17181b"/>${g}`+
      `<path d="M${cx} ${cy}L${cx+66} ${cy-49}A82 82 0 0 0 ${cx+40} ${cy-72}Z" fill="#fff" opacity=".13"/><path d="M${cx} ${cy}L${cx-66} ${cy+49}A82 82 0 0 0 ${cx-40} ${cy+72}Z" fill="#fff" opacity=".13"/>`+
      `<g class="th-disc" style="transform-origin:${cx}px ${cy}px"><path d="M${cx} ${cy-28}A28 28 0 0 0 ${cx} ${cy+28}Z" fill="#e2ab35"/><path d="M${cx} ${cy-28}A28 28 0 0 1 ${cx} ${cy+28}Z" fill="#c43323"/><g fill="#1a1a1a" opacity=".75"><rect x="${cx-20}" y="${cy-9}" width="3" height="18"/><rect x="${cx-14}" y="${cy-6}" width="2" height="12"/><rect x="${cx+14}" y="${cy-8}" width="2.4" height="16"/></g></g><circle cx="${cx}" cy="${cy}" r="3" fill="#f3efe4" stroke="#0006" stroke-width=".6"/>`+
      `<circle cx="${x}" cy="${y}" r="17" fill="url(#th-steel-${id})" stroke="#0004"/><g class="th-arm" style="transform-origin:${x}px ${y}px"><path d="M${x-14} ${y}H${x+long-22}L${x+long-4} ${y+5}" fill="none" stroke="#8b9298" stroke-width="4.4" stroke-linejoin="round" stroke-linecap="round"/><path d="M${x-14} ${y-1}H${x+long-22}" stroke="#fff9" stroke-width="1"/><rect x="${x+long-14}" y="${y-1}" width="20" height="9" rx="2" fill="#33383d" transform="rotate(14 ${x+long-4} ${y+4})"/><rect x="${x-22}" y="${y-5}" width="11" height="10" rx="2" fill="#6d747a"/></g><circle cx="${x}" cy="${y}" r="6.5" fill="#e6eaed" stroke="#0005"/>`},
    step(box,o){const e=box.querySelector('.th-arm');if(e)e.style.transform='rotate('+(o?.s?armAt(thOf(o)):armAt(0)-14).toFixed(2)+'deg)';thOn(box,o)}},

  /* a case beside an open player. The laser goes from the inside to the outside, as it does on a real disc */
  cd:{name:'Compact Disc',w:320,h:204,cover:[22,14,138,138],
    text:{t:[20,163,202,14,'th-white th-title'],a:[20,182,202,10,'th-white'],no:[236,167,64,8,'th-lcd th-mid'],y:[236,178,64,11,'th-lcd th-mid']},
    values(o){const s=o?.s||null,n=s?.al?.s?.indexOf(s)+1;return{t:thTitle(s),a:s?[thBy(s),s.al?.t].filter(Boolean).join(', '):'',no:n>0?'TRACK '+String(n).padStart(2,'0'):'NO DISC',y:(s?.al?.y||'').slice(0,4)||'- -'}},
    svg:(o,id)=>{const{x,y,r,from}=DISC,wedge=(a,b,c,k)=>{const at=q=>(x+r*Math.cos(q*Math.PI/180)).toFixed(1)+' '+(y+r*Math.sin(q*Math.PI/180)).toFixed(1);return`<path d="M${x} ${y}L${at(a)}A${r} ${r} 0 0 1 ${at(b)}Z" fill="${c}" opacity="${k}"/>`};let rays='';for(const turn of[-62,118])for(let i=0;i<9;i++)rays+=wedge(turn+i*7,turn+i*7+7.5,`hsl(${i*36} 90% 62%)`,(.5-Math.abs(i-4)*.07).toFixed(2));
      return `<defs><linearGradient id="th-deck-${id}" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#e6eaed"/><stop offset="1" stop-color="#aab3ba"/></linearGradient><radialGradient id="th-silver-${id}"><stop offset=".3" stop-color="#f3f6f8"/><stop offset=".75" stop-color="#c6ced5"/><stop offset="1" stop-color="#eef1f3"/></radialGradient></defs>`+
      `<rect x=".5" y=".5" width="319" height="203" rx="9" fill="url(#th-deck-${id})" stroke="#0005"/><circle cx="${x}" cy="${y}" r="${r+5}" fill="#8a949c"/><circle cx="${x}" cy="${y}" r="${r+3}" fill="#20252a"/>`+
      `<circle cx="${x}" cy="${y}" r="${r}" fill="url(#th-silver-${id})"/>${rays}<circle class="th-read" cx="${x}" cy="${y}" r="${from}" fill="none" stroke="#14294f" stroke-opacity=".3" stroke-width="0"/>`+
      [60,52,44,36].map(q=>`<circle cx="${x}" cy="${y}" r="${q}" fill="none" stroke="#fff" stroke-opacity=".35" stroke-width=".5"/>`).join('')+
      `<circle cx="${x}" cy="${y}" r="${from-2}" fill="#dfe5e9" stroke="#9aa4ac" stroke-width=".8"/><g class="th-disc" style="transform-origin:${x}px ${y}px">${Array.from({length:9},(_,i)=>`<rect x="${x-1}" y="${y-from+4.5}" width="2" height="${i%3?3:5}" fill="#6a757e" transform="rotate(${i*40} ${x} ${y})"/>`).join('')}</g><circle cx="${x}" cy="${y}" r="10" fill="#2a3036"/><circle cx="${x}" cy="${y}" r="6" fill="#c3cad0"/>`+
      `<g class="th-laser"><path d="M${x+from} ${y}h${r-from}" stroke="none"/><circle cx="${x+from}" cy="${y}" r="5.5" fill="#ff2a1a" opacity=".3"/><circle cx="${x+from}" cy="${y}" r="2.2" fill="#ff2a1a"/></g>`+
      `<rect x="9" y="8" width="157" height="150" rx="3" fill="#ffffff" fill-opacity=".55" stroke="#0006"/><rect x="9" y="8" width="11" height="150" rx="2" fill="#23282d"/>${Array.from({length:14},(_,i)=>`<path d="M11 ${18+i*10}h7" stroke="#555f68"/>`).join('')}<rect x="21" y="13" width="140" height="140" fill="#dfe4e8" stroke="#0004"/>`+
      `<rect x="8" y="161" width="304" height="36" rx="5" fill="#15191d" stroke="#0008"/><rect x="232" y="164" width="72" height="30" rx="3" fill="#0d2a22" stroke="#000"/>`},
    step(box,o){const p=thOf(o),{r,from}=DISC,e=box.querySelector('.th-laser'),q=box.querySelector('.th-read'),far=(r-from-2)*p;if(e)e.style.transform='translateX('+far.toFixed(1)+'px)';if(q){q.setAttribute('r',(from+far/2).toFixed(2));q.setAttribute('stroke-width',far.toFixed(2))}thOn(box,o)}},

  cinema:{name:'Cinema',w:320,h:204,cover:[42,34,236,94],
    text:{t:[58,132,204,14,'th-screen th-mid th-title']},values:o=>({t:thTitle(o?.s)}),
    svg:(o,id)=>{const folds=(x,n,w)=>Array.from({length:n},(_,i)=>`<rect x="${x+i*w}" y="0" width="${w}" height="152" fill="url(#th-fold-${id})"/>`).join(''),holes=y=>Array.from({length:24},(_,i)=>`<rect x="${4+i*13.2}" y="${y}" width="7" height="4.6" rx="1.2" fill="#f1ead8"/>`).join('');
      return `<defs><linearGradient id="th-fold-${id}"><stop stop-color="#5d0d1b"/><stop offset=".45" stop-color="#b3202f"/><stop offset="1" stop-color="#64101d"/></linearGradient></defs>`+
      `<rect width="320" height="204" rx="6" fill="#1c0a0e"/><rect x="38" y="30" width="244" height="102" fill="#0a0708"/>${folds(0,3,13)}${folds(281,3,13)}`+
      `<path d="M0 0H320V22${Array.from({length:8},(_,i)=>`q-20 ${i%2?14:18} -40 0`).join('')}Z" fill="#a51c2b" stroke="#5d0d1b"/><path d="M38 152Q160 140 282 152Z" fill="#3d1118"/>`+
      `<rect y="152" width="320" height="52" fill="#121012"/>${holes(155)}${holes(196)}`+
      Array.from({length:16},(_,i)=>`<g class="th-frame"><rect x="${3+i*19.7}" y="163" width="17.8" height="30" rx="1.5"/></g>`).join('')+`<g class="th-inner">${thBars(16,4.4,19.7,15)}</g>`},
    step(box,o){thRaise(box,o,191.5,25,true,4);thLight(box,'.th-frame',thOf(o));thLight(box,'.th-bar',thOf(o));thOn(box,o)}},

  lamps:{name:'Lamps',w:320,h:204,
    text:{t:[20,16,280,17,'th-warm th-mid th-title'],a:[20,38,280,11,'th-warm2 th-mid']},values:o=>({t:thTitle(o?.s),a:thBy(o?.s)}),
    svg:(o,id)=>`<defs><radialGradient id="th-glow-${id}"><stop stop-color="#ffb347" stop-opacity=".6"/><stop offset="1" stop-color="#ff8a1e" stop-opacity="0"/></radialGradient><linearGradient id="th-flame-${id}" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#ffe9a8"/><stop offset=".6" stop-color="#ffb02e"/><stop offset="1" stop-color="#f0661c"/></linearGradient><linearGradient id="th-night-${id}" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#0d0a1c"/><stop offset="1" stop-color="#22131f"/></linearGradient></defs>`+
      `<rect width="320" height="204" rx="8" fill="url(#th-night-${id})"/>`+LAMPS.map(([x,y],i)=>`<g class="th-lamp"><circle class="th-halo" cx="${x}" cy="${y-9}" r="20" fill="url(#th-glow-${id})"/><path class="th-flame" style="transform-origin:${x}px ${y}px;animation-delay:-${(i*.37%1.6).toFixed(2)}s" d="M${x} ${y-20}Q${x+6} ${y-8} ${x+3} ${y-2}Q${x} ${y+1} ${x-3} ${y-2}Q${x-6} ${y-8} ${x} ${y-20}Z" fill="url(#th-flame-${id})"/><path class="th-bowl" d="M${x-11} ${y}Q${x} ${y+4} ${x+11} ${y}Q${x+8} ${y+11} ${x} ${y+11}Q${x-8} ${y+11} ${x-11} ${y}Z"/></g>`).join(''),
    step(box,o){thLight(box,'.th-lamp',thOf(o));thOn(box,o)}},

  board:{name:'Signboard',w:320,h:204,
    text:{t:[26,80,268,34,'th-paint th-mid th-title th-two'],a:[30,130,260,13,'th-white th-mid']},values(o){const s=o?.s||null;return{t:thTitle(s),a:s?[s.al?.t,thBy(s,'c')].filter(Boolean).join(', '):''}},
    svg:(o,id)=>`<defs><radialGradient id="th-enamel-${id}" cx=".4" cy=".3" r=".9"><stop stop-color="#279b95"/><stop offset="1" stop-color="#157570"/></radialGradient><clipPath id="th-stroke-${id}"><rect class="th-paintin" x="0" y="150" width="320" height="40"/></clipPath></defs>`+
      `<rect width="320" height="204" rx="7" fill="#f3c62f"/><rect x="5" y="5" width="310" height="194" rx="3" fill="#0f5f5b"/><rect x="8" y="8" width="304" height="188" fill="url(#th-enamel-${id})"/><rect x="13" y="13" width="294" height="178" fill="none" stroke="#c62828" stroke-width="2.4"/>`+
      [[14,14],[306,14],[14,190],[306,190]].map(([x,y])=>`<circle cx="${x}" cy="${y}" r="2.6" fill="#e9e4d2" stroke="#0007" stroke-width=".7"/>`).join('')+
      `<path d="M30 170Q34 162 60 165T120 164T190 167T250 164T288 167Q293 171 287 176T230 177T160 175T90 178T36 176Q28 175 30 170Z" fill="#0c4d4a"/><g clip-path="url(#th-stroke-${id})"><path d="M30 170Q34 162 60 165T120 164T190 167T250 164T288 167Q293 171 287 176T230 177T160 175T90 178T36 176Q28 175 30 170Z" fill="#ffd23f"/><path d="M36 168Q100 166 170 169T282 168" fill="none" stroke="#fff4c2" stroke-width="1.4" opacity=".7"/></g>`,
    step(box,o){box.querySelector('.th-paintin')?.setAttribute('width',(28+thOf(o)*264).toFixed(1));thOn(box,o)}},

  leaf:{name:'Palm leaf',w:320,h:204,
    text:{t:[84,17,152,15,'th-etch th-mid th-title'],a:[84,67,152,11,'th-etch th-mid'],al:[84,115,152,11,'th-etch th-mid']},values(o){const s=o?.s||null;return{t:thTitle(s),a:thBy(s),al:s?.al?[s.al.t,(s.al.y||'').slice(0,4)].filter(Boolean).join(', '):''}},
    svg:(o,id)=>{const leaf=(y,i)=>`<path d="M10 ${y+4}Q160 ${y-3+i%2} 310 ${y+4}Q306 ${y+21} 310 ${y+38}Q160 ${y+43} 10 ${y+38}Q14 ${y+21} 10 ${y+4}Z" fill="url(#th-palm-${id})" stroke="#4a2f16" stroke-width="1"/>`+[10,17,25,32].map(d=>`<path d="M16 ${y+d}Q160 ${y+d-3} 304 ${y+d}" fill="none" stroke="#8a6532" stroke-width=".5" opacity=".5"/>`).join('');
      return `<defs><linearGradient id="th-palm-${id}" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#e3c98f"/><stop offset=".5" stop-color="#d9bb7b"/><stop offset="1" stop-color="#c7a45f"/></linearGradient></defs>`+
      `<rect width="320" height="204" rx="6" fill="#2c1a0f"/>`+[4,53,102,151].map(leaf).join('')+
      /* the thread is seen between the leaves and at the holes, and never over the words */
      [74,246].map(x=>`<path d="M${x} 0V8M${x} 41V57M${x} 90V106M${x} 139V155M${x} 189V204" stroke="#a5341d" stroke-width="2.6"/>`+[25,74,123].map(y=>`<circle cx="${x}" cy="${y}" r="3.6" fill="#3a2110"/><path d="M${x} ${y-3}V${y-17}M${x} ${y+3}V${y+17}" stroke="#a5341d" stroke-width="2.2"/>`).join('')).join('')+`<g>${thBars(58,24,4.7,1.5)}</g>`},
    step(box,o){thRaise(box,o,172,26,false,3);thLight(box,'.th-bar',thOf(o));thOn(box,o)}}});
