/* ---- the object a skin is ---- THINGS[shape] = {name, w, h, svg(o, id), text: {k: [x, y, width, size, cls]}, values(o), step(box, o), cover: [x, y, width, height]} in units of the drawing.
   The SVG holds shapes only; titles and names are laid over it as text elements with class "cut" and cqw sizes. Gradient and clip IDs begin with "th-". */
let thingId=0;
const tapeStyle=year=>{const y=parseInt(year,10)||0;
  if(y&&y<=1969)return{st:['#6b4a2b','#a8793f','#dcc08a'],shell:'#cfc4ac',win:'#cfc4ac'};
  if(y>=1970&&y<=1979)return{st:['#8a3b12','#d9772b','#edbd3e'],shell:'#d8d2c2',win:'#d8d2c2'};
  if(y>=1980&&y<=1989)return{st:['#0f4c5c','#2c8c8c','#d8c9a0'],shell:'#d8d2c2',win:'#d8d2c2'};
  if(y>=1990&&y<=1999)return{st:['#3b2a7a','#c2378f','#f0a93a'],shell:'',win:'#2a2d34'};
  if(y>=2010)return{st:['#1c1f24','#6b737c','#c9d0d6'],shell:'',win:'#2a2d34'};
  return{st:['#931c12','#d9772b','#edbd3e'],shell:'',win:'#2a2d34'}};
const tapeSide=s=>{const all=s?.al?.s,sp=all?HD.sides(all):0;return sp&&all.indexOf(s)>=sp?'B':'A'};
const thRings=(cx,cy,r,id)=>{let s='';for(let q=r;q>r*.4;q-=1.6)s+=`<circle cx="${cx}" cy="${cy}" r="${q.toFixed(1)}" fill="none" stroke="#fff" stroke-opacity="${(.03+.05*(Math.floor(q*7)%3)).toFixed(2)}" stroke-width=".7"/>`;
  return `<circle cx="${cx}" cy="${cy}" r="${r}" fill="url(#th-tape-${id})"/>${s}<circle cx="${cx}" cy="${cy}" r="${r}" fill="url(#th-sheen-${id})"/>`};
const thHub=(cx,cy,r,cls)=>{let t='';for(let i=0;i<6;i++)t+=`<rect x="${(cx-r*.11).toFixed(1)}" y="${(cy-r*.78).toFixed(1)}" width="${(r*.22).toFixed(1)}" height="${(r*.32).toFixed(1)}" fill="#f4f1e8" transform="rotate(${i*60} ${cx} ${cy})"/>`;
  return `<circle cx="${cx}" cy="${cy}" r="${r}" fill="#f4f1e8" stroke="#0004"/><g class="th-hub ${cls}" style="transform-origin:${cx}px ${cy}px"><circle cx="${cx}" cy="${cy}" r="${(r*.74).toFixed(1)}" fill="#15161a"/>${t}<rect x="${(cx-r*.95).toFixed(1)}" y="${(cy-r*.06).toFixed(1)}" width="${(r*.16).toFixed(1)}" height="${(r*.12).toFixed(1)}" fill="#0005"/></g><circle cx="${cx}" cy="${cy}" r="${(r*.24).toFixed(1)}" fill="#7d8288"/>`};
const thScrew=(x,y,id,r=3.4,a=30)=>`<circle cx="${x}" cy="${y}" r="${r}" fill="url(#th-screw-${id})" stroke="#0008" stroke-width=".6"/><g transform="rotate(${a} ${x} ${y})" stroke="#0009" stroke-width="${(r*.32).toFixed(2)}"><path d="M${(x-r*.62).toFixed(1)} ${y}h${(r*1.24).toFixed(1)}M${x} ${(y-r*.62).toFixed(1)}v${(r*1.24).toFixed(1)}"/></g>`;

const THINGS={
  cassette:{name:'Cassette',w:320,h:204,
    text:{side:[28,27,22,13,'th-side'],t:[64,20,224,15,'th-hand th-title'],a:[64,43,224,11,'th-hand th-sub'],y:[245,62,48,9.5,'th-yr']},
    values(o){const s=o?.s||null,by=s?list(s.c?.length?s.c:s.a):'';return{side:tapeSide(s),t:s?s.t||'':'Nothing is playing',a:s?[s.al?.t,by].filter(Boolean).join(' · '):'',y:(s?.al?.y||'').slice(0,4)}},
    svg(o,id){const y=(o?.s?.al?.y||'').slice(0,4),{st,shell,win}=tapeStyle(y),fill=shell||`url(#th-shell-${id})`;
      return `<defs><radialGradient id="th-tape-${id}"><stop offset=".3" stop-color="#3b2418"/><stop offset="1" stop-color="#6e4530"/></radialGradient>`+
        `<linearGradient id="th-sheen-${id}" x1="0" y1="0" x2="1" y2="1"><stop offset=".2" stop-color="#fff" stop-opacity="0"/><stop offset=".42" stop-color="#fff" stop-opacity=".26"/><stop offset=".55" stop-color="#fff" stop-opacity="0"/><stop offset=".8" stop-color="#fff" stop-opacity=".12"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>`+
        `<radialGradient id="th-screw-${id}" cx=".35" cy=".3"><stop stop-color="#e9ecee"/><stop offset="1" stop-color="#6d747a"/></radialGradient>`+
        `<linearGradient id="th-shell-${id}" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#41454e"/><stop offset=".06" stop-color="#2d3038"/><stop offset="1" stop-color="#202228"/></linearGradient>`+
        `<clipPath id="th-clip-${id}"><rect x="118" y="81" width="84" height="40" rx="4"/></clipPath></defs>`+
        `<rect x=".5" y=".5" width="319" height="203" rx="10" fill="${fill}" stroke="#000a"/><path d="M8 1.5h304" stroke="#fff5"/>`+
        `<path d="M20 16H300V132Q300 138 294 138H26Q20 138 20 132Z" fill="#fbf7ea"/>`+
        `<g stroke="#a9bfdc"><path d="M60 40H290M60 60H290"/></g>`+
        st.map((c,i)=>`<rect x="20" y="${78+i*13}" width="280" height="13" fill="${c}"/>`).join('')+
        `<circle cx="39" cy="38" r="11" fill="${st[0]}"/>`+
        `<rect x="66" y="76" width="188" height="50" rx="25" fill="${win}"/><rect x="118" y="81" width="84" height="40" rx="4" fill="#0f1013"/>`+
        `<g clip-path="url(#th-clip-${id})"><g class="th-pack-l" style="transform-origin:96px 101px">${thRings(96,101,54,id)}</g><g class="th-pack-r" style="transform-origin:224px 101px">${thRings(224,101,54,id)}</g></g>`+
        `<path d="M118 81h50l-26 40h-24z" fill="#fff" opacity=".12"/>${thHub(96,101,17,'th-hub-l')}${thHub(224,101,17,'th-hub-r')}`+
        `<path d="M58 203L68 160Q69 156 74 156H246Q251 156 252 160L262 203" fill="#0003" stroke="#0007"/>`+
        `<circle cx="98" cy="186" r="7" fill="#0c0d10"/><circle cx="222" cy="186" r="7" fill="#0c0d10"/><rect x="124" y="181" width="8" height="8" fill="#0c0d10"/><rect x="188" y="181" width="8" height="8" fill="#0c0d10"/>`+
        thScrew(11,11,id)+thScrew(309,11,id,3.4,65)+thScrew(11,193,id,3.4,10)+thScrew(309,193,id,3.4,50)+thScrew(160,170,id,3.4,20)},
    step(box,o){const p=o?.s?Math.max(0,Math.min(1,o.p||0)):0,sl=wound(1-p),sr=wound(p);
      const pl=box.querySelector('.th-pack-l'),pr=box.querySelector('.th-pack-r');
      if(pl)pl.style.transform='scale('+sl.toFixed(4)+')';if(pr)pr.style.transform='scale('+sr.toFixed(4)+')';
      box.classList.toggle('on',!!(o?.s&&o?.on));
      box.querySelectorAll('.th-hub').forEach((e,i)=>{const a=e.getAnimations?.()[0],rate=wound(.5)/(i?sr:sl);if(a&&!(Math.abs(a.told-rate)<.02)){a.told=rate;a.updatePlaybackRate(rate)}})}}};

HD.thing=(par,shape)=>{const T=THINGS[shape];if(!T)return null;const doc=par.ownerDocument,id=++thingId,box=doc.createElement('div');
  box.className='th th-'+shape;box.dataset.thing=shape;box.style.setProperty('--th-w',T.w);box.style.setProperty('--th-h',T.h);box.style.aspectRatio=T.w+'/'+T.h;
  const svg=doc.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('viewBox','0 0 '+T.w+' '+T.h);svg.setAttribute('aria-hidden','true');box.append(svg);
  const texts={};for(const[k,[x,y,w,sz,cls]]of Object.entries(T.text)){const e=doc.createElement('span');e.className='th-txt cut'+(cls?' '+cls:'');e.dataset.k=k;
    e.style.cssText=`left:${(x/T.w*100).toFixed(3)}%;top:${(y/T.h*100).toFixed(3)}%;width:${(w/T.w*100).toFixed(3)}%;font-size:${(sz/T.w*100).toFixed(3)}cqw`;box.append(e);texts[k]=e}
  /* a cover on a wide screen stands whole in the middle, with its colours blurred at the sides */
  let screen=null;if(T.cover){const[x,y,w,h]=T.cover;screen=el('div',null,box,'th-film');screen.style.cssText=`left:${x/T.w*100}%;top:${y/T.h*100}%;width:${w/T.w*100}%;height:${h/T.h*100}%`;box.insertBefore(screen,svg.nextSibling)}
  const show=al=>{screen.replaceChildren();if(!al)return;for(const c of['th-blur','th-whole']){const d=HD.cover(al,0,el('div',null,screen,c));if(c==='th-whole'&&al.v&&al.c&&!al.noCover){const g=el('img',null,d);g.alt='';g.decoding='async';g.onerror=()=>g.remove();setCoverImg(g,al,()=>g.remove())}}};
  par.append(box);let lastKey='';
  /* a title in two lines gets smaller letters rather than a broken word, and a little smaller ones if that shows all of it. A word that is still too long is broken after all */
  const fit=(k,t)=>{const e=texts[k];if(e.textContent===t)return;e.textContent=t;if(!e.classList.contains('th-two')||!e.clientWidth)return;const full=T.text[k][3]/T.w*100;e.style.overflowWrap='normal';const size=q=>{e.style.fontSize=(full*q).toFixed(3)+'cqw';return e.scrollWidth<=e.clientWidth+1&&(q<.65||e.scrollHeight<e.clientHeight*1.25)};let q=1;while(q>.5&&!size(q))q*=.92;if(q<=.5)size(.75);e.style.overflowWrap=''};
  const draw=o=>{const s=o?.s||null,key=[s?.i||'',s?.al?.y||'',tapeSide(s)].join('|');if(key!==lastKey||!svg.childNodes.length){lastKey=key;svg.innerHTML=T.svg(o,id);if(screen)show(s?.al)}
    const vals=T.values(o);for(const k in texts)fit(k,vals[k]??'');T.step(box,o)};
  const step=o=>T.step(box,o);
  return{box,draw,step}};
HD.thing.of=shape=>THINGS[shape]||null;HD.thing.shapes=()=>Object.keys(THINGS);
