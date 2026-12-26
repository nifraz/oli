/* ---- skins ---- colours, shapes and a way to draw the progress. A skin never moves a panel or a button. Colours are [light, dark]; without some, it is Oli's own look from the style sheet.
   The names of the parts are those of the variables in the style sheet. tk is how strong the pattern is in light and in dark, and low how light another accent may be in light, where the ground is not so bright. look() in 9-start.js puts a skin on the page */
const OLIFONT='"Segoe UI","Nirmala UI",system-ui,"Noto Sans","Noto Sans Tamil",sans-serif',font_=f=>({ff:f+',"Nirmala UI","Noto Sans Tamil",sans-serif',fh:f+',"Nirmala UI","Noto Sans Tamil",sans-serif'});
const SKINS={
 oli:{t:'Oli',d:'The look Oli starts with. It takes its colour from the cover.',cover:true,prog:'wave',s:{}},
 glass:{t:'Glass',d:'The cover fills the page, behind panels of frosted glass.',cover:true,prog:'wave',
  c:{bg:['#dfe3e8','#0b0e12'],pane:['#ffffff','#10151a'],hi:['#e6ebef','#2a323a'],fg:['#141c23','#f1f5f7'],mu:['#3f4c56','#bcc7cf'],ln:['#b4bfc8','#46525c'],acc:['#0a6170','#56c4d2'],on:['#fff','#0a1318']},s:{rad:14,gap:10,edge:'1px solid light-dark(#ffffffb0,#ffffff1f)',shade:'inset 0 1px light-dark(#fffc,#ffffff24),0 10px 30px #0003'}},
 radio:{t:'Radio',d:'A wooden set with a lit dial. The needle moves along it, and the marks are longer where the song is louder.',prog:'dial',low:.36,tk:[.225,.75],
  c:{bg:['#cdb48c','#3a2114'],pane:['#fbf3df','#1f130c'],hi:['#f0e2c2','#38241a'],fg:['#38200f','#f7e3bd'],mu:['#6e5136','#c9a67c'],ln:['#d9c39b','#513726'],acc:['#872014','#ffb347'],on:['#fff8ea','#2a1608'],topfg:['#2f1a0b','#f9e7c6'],topmu:['#4b3119','#dcbf98']},s:{rad:10,gap:8,edge:'1px solid light-dark(#a98a58,#6d4c33)',shade:'inset 0 2px 10px light-dark(#5a3a1a33,#000a),0 1px 0 light-dark(#fff9,#ffffff1a)',...font_('Candara,"Ubuntu","Noto Sans"'),hs:'1.12em',pbg:'radial-gradient(circle at 35% 28%,light-dark(#7a4a2a,#8a5a38),light-dark(#3a2010,#2a160b) 70%)',pfg:'light-dark(#fff1d2,#ffd18a)',pedge:'2px solid light-dark(#c79a4e,#b98a45)'}},
 cassette:{t:'Cassette',d:'Moulded plastic, ruled paper, names written with a pen, album cases, Side A and Side B, deck keys, a real tape window and a cassette mini player.',prog:'tape',low:.36,tk:[1,1],
  c:{bg:['#b9c1c6','#1d1f24'],pane:['#fcfaf3','#2b2e36'],hi:['#ece9dc','#3a3e49'],fg:['#1d2a52','#f1ecdd'],mu:['#525e80','#b3b4b5'],ln:['#c6cedb','#454a57'],acc:['#931c12','#ffa45c'],on:['#fff','#231405'],topfg:['#161c2c','#f1ecdd'],topmu:['#38415a','#b9babb']},s:{rad:5,gap:7,shade:'0 1px 3px #0005',fn:'"Segoe Print","Ink Free","Comic Neue","Nirmala UI","Noto Sans Tamil",cursive',prad:'5px',tw:700,ts:'1.3em'}},
 kolam:{t:'Kolam',d:'White lines around dots on a red earth floor. The line is drawn as the song goes on, with bigger loops where it is louder.',prog:'kolam',tk:[.32,.2],
  c:{bg:['#f1e6d8','#4b1a11'],pane:['#fffbf4','#33100a'],hi:['#f6e6d6','#54231a'],fg:['#3b1710','#fff3e6'],mu:['#7a4a3a','#dbb0a0'],ln:['#e4cbb6','#6b3427'],acc:['#9c2c17','#ffd36b'],on:['#fff7ee','#34130b'],pat:['#c98a6e','#fff4e8'],one:['#a5341d','#fff4e8'],two:['#ffffff','#8f2c1a']},s:{rad:3,gap:8,...font_('"Trebuchet MS","Liberation Sans","Noto Sans"')}},
 book:{t:'Song book',d:'One ink on coloured paper, like the printed song books of old films. Covers are without colour until you point at them.',prog:'book',tk:[.8,.8],
  c:{bg:['#eebfb8','#0f231c'],pane:['#f8d9d3','#163026'],hi:['#f1c6bf','#24463a'],fg:['#12382c','#f6d3cd'],mu:['#33503f','#c0aba2'],ln:['#8c8f7f','#5d7568'],acc:['#0c4a37','#ffb9ae'],on:['#fbe6e2','#10271f'],bad:['#8a170c','#ff9a8c']},s:{rad:0,gap:10,edge:'1px solid var(--ln)',ff:'Georgia,"Liberation Serif","Noto Serif","Nirmala UI","Noto Sans Tamil",serif',fh:'Georgia,"Liberation Serif","Noto Serif","Nirmala UI","Noto Sans Tamil",serif',hw:700,hs:'1.12em'}},
 silk:{t:'Silk',d:'A silk sari with a gold border of temple points. The points in the player bar are the sound of the song.',prog:'silk',tk:[.45,.28],
  c:{bg:['#e6d9bd','#0b1346'],pane:['#fdf8ec','#131d5c'],hi:['#f3e8cd','#222e76'],fg:['#1a2362','#f8efdb'],mu:['#565a86','#b9bbdc'],ln:['#dccba2','#35429a'],acc:['#8a1650','#f2c75c'],on:['#fff6e6','#101a5c'],zari:['#b88a2c','#d9ab44'],pat:['#b88a2c','#d9ab44'],topmu:['#4a4d74','#b9bbdc']},s:{rad:2,gap:9,ff:'Constantia,"Liberation Serif","Noto Serif","Nirmala UI","Noto Sans Tamil",serif',fh:'"Palatino Linotype",Constantia,"URW Bookman","Liberation Serif","Noto Serif","Nirmala UI","Noto Sans Tamil",serif',hw:700,hs:'1.12em'}},
 amp:{t:'Amplifier',d:'Brushed metal and small lamps: green, then amber, and red where the song is loudest.',prog:'led',tk:[.8,.8],
  c:{bg:['#c3c7c9','#17191b'],pane:['#eff1f1','#212427'],hi:['#dde1e2','#32373b'],fg:['#15181a','#eef1f2'],mu:['#4a5256','#a9b1b6'],ln:['#b4babd','#3f464b'],acc:['#0a4f77','#8fd4ff'],on:['#fff','#0a1a24'],topmu:['#3b4245','#a9b1b6']},s:{rad:4,gap:6,edge:'1px solid light-dark(#9da4a7,#3a4045)',shade:'inset 0 1px light-dark(#fff,#ffffff1f),0 1px 2px light-dark(#0005,#000)',...font_('Bahnschrift,"Liberation Sans Narrow","Nimbus Sans Narrow"'),prad:'6px',pbg:'linear-gradient(light-dark(#fdfdfd,#454b50),light-dark(#c4c9cb,#1f2326))',pfg:'var(--acc)',pedge:'1px solid light-dark(#8b9296,#565e64)'}},
 text:{t:'Text',d:'Letters of one width and thin lines, with the colour of the cover. The titles of the panels sit in their frames.',cover:true,prog:'blocks',
  c:{bg:['#f7f7f4','#141414'],pane:['#f7f7f4','#141414'],hi:['#e7e7e1','#2a2a29'],fg:['#1c1c1a','#e9e9e4'],mu:['#5b5b56','#a3a39c'],ln:['#a9a9a1','#4c4c48'],acc:['#0a6170','#56c4d2'],on:['#fff','#141414']},s:{rad:0,gap:8,ff:'"Cascadia Mono",Consolas,"Ubuntu Mono","Liberation Mono","DejaVu Sans Mono","Nirmala UI","Noto Sans Tamil",monospace',fh:'"Cascadia Mono",Consolas,"Ubuntu Mono","Liberation Mono","DejaVu Sans Mono","Nirmala UI","Noto Sans Tamil",monospace',prad:'0'}},
 nine:{t:'Nineties',d:'Raised grey buttons, blue title bars and a green display, like the desktop players of 1998.',prog:'lcd',low:.34,
  c:{bg:['#c3c3c3','#343947'],pane:['#c3c3c3','#343947'],well:['#ffffff','#181b23'],hi:['#dfe3ee','#2b3140'],fg:['#0a0a0a','#e4e7ee'],mu:['#353535','#bcc3d1'],ln:['#8a8a8a','#596177'],acc:['#0a246a','#6ee79a'],on:['#fff','#08160d'],bad:['#851409','#ffa195'],head:['#fff','#fff'],headmu:['#e4e9f7','#cdd6ea'],head1:['#0a246a','#1c2f63'],head2:['#3563a8','#40567f']},s:{rad:0,gap:4,...font_('Tahoma,"Microsoft Sans Serif","DejaVu Sans","Liberation Sans"'),hw:700,prad:'0',pbg:'var(--bg)',pfg:'var(--fg)'}},
 own:{t:'Your own',d:'Mix it from parts of the others. You choose the colour, and Oli how light or dark it is, so that the text can be read.',prog:'wave',s:{}}};
const PROGRESSES={wave:'Waveform',dial:'Dial',tape:'Tape',kolam:'Kolam',book:'Printed',silk:'Temple points',led:'Lamps',blocks:'Blocks',lcd:'Display'};
const skinNow=()=>{const k=setting('skin');return Object.hasOwn(SKINS,k)?k:'oli'};

/* your own: [the first, and what is right] */
const OWNFIRST={hue:285,deep:45,acc:75,base:'oli',letters:'silk',prog:'kolam'},within_=hi=>n=>Number.isInteger(n)&&n>=0&&n<=hi,mixable=k=>k!=='own'&&Object.hasOwn(SKINS,k);
const OWNRIGHT={hue:within_(359),deep:within_(80),acc:within_(359),base:mixable,letters:mixable,prog:k=>Object.hasOwn(PROGRESSES,k)};
const skinOwn=()=>{const had=setting('skinown'),o={...OWNFIRST};if(had&&typeof had==='object')for(const k in o)if(OWNRIGHT[k](had[k]))o[k]=had[k];return o};
/* how light each part is stays the same for every hue, so all of it can be read */
const ownColours=o=>{const c=o.deep/1000,at=(l,k,h=o.hue)=>'oklch('+l+' '+k.toFixed(3)+' '+h+')',a=o.acc;return{bg:[at(.9,c*.7),at(.17,c)],pane:[at(.98,c*.2),at(.225,c)],hi:[at(.94,c*.5),at(.3,c)],fg:[at(.24,.03),at(.95,.012)],mu:[at(.45,.03),at(.77,.03)],ln:[at(.85,c*.6),at(.38,c)],acc:[at(.42,.1,a),at(.83,.11,a)],on:['#fff',at(.2,.03,a)],pat:[at(.6,.08,a),at(.83,.11,a)],zari:[at(.62,.1,a),at(.76,.11,a)]}};
const skinShape=(k=skinNow())=>k==='own'?skinOwn().base:k,skinProg=(k=skinNow())=>k==='own'?skinOwn().prog:SKINS[k].prog;
/* the colour of the skin is the one of the cover */
const byCover=k=>!!SKINS[k].cover;

/* puts a skin on an element: the page, or a small picture of the skin. acc is the accent to use in place of its own */
const both=x=>'light-dark('+x[0]+','+x[1]+')',WORN=['bg','pane','hi','fg','mu','ln','on','bad','well','zari','pat','one','two','head','headmu','head1','head2','topfg','topmu','rad','gap','edge','shade','prad','pbg','pfg','pedge','ff','fh','fn','hs','hw','ts','tw','pk','wf'];
let ruler;const wider=f=>{if(f===OLIFONT)return 1;const x=ruler??=document.createElement('canvas').getContext('2d'),wide=f=>{x.font='13px '+f;return x.measureText('FLAC · 24-bit / 176.4 kHz').width};return Math.max(1,wide(f)/wide(OLIFONT))};
function wear(e,k,{acc,pattern='strong',letters='all',more=false}={}){
  const o=skinOwn(),mine=k==='own',c=mine?ownColours(o):SKINS[k].c||{},form=SKINS[mine?o.base:k],f=SKINS[mine?o.letters:k].s,v={},r=e.style;for(const n in c)v[n]=both(c[n]);if(acc)v.acc=acc;
  if(more){v.fg=v.topfg=both(['#000','#fff']);v.mu=v.topmu=both(['#1c1c1c','#ececec']);v.bad=both(['#6e0c03','#ffcfc7']);v.ln='color-mix(in srgb,var(--fg) 45%,var(--pane))';if(v.head)v.headmu=v.head;v.acc='color-mix(in oklab,'+(v.acc||both(['#0a6170','#56c4d2']))+' 78%,light-dark(#000,#fff))'}
  for(const n of['rad','gap','edge','shade','prad','pbg','pfg','pedge'])if(form.s[n]!=null)v[n]=n==='rad'||n==='gap'?form.s[n]+'px':form.s[n];
  if(letters==='all'&&f.ff)v.ff=f.ff;if(letters!=='none')for(const n of['fh','fn','hs','hw','ts','tw'])if(f[n]!=null)v[n]=f[n];
  const deep=(form.tk||[0,0])[isDark()?1:0];v.pk=more||pattern==='none'?0:pattern==='soft'?deep*.62:Math.min(1,deep*1.7);if(v.ff)v.wf=wider(v.ff).toFixed(3);
  for(const n of WORN)if(n in v)r.setProperty('--'+n,v[n]);else r.removeProperty('--'+n);if(v.acc)r.setProperty('--acc',v.acc);e.dataset.shape=skinShape(k);e.dataset.prog=skinProg(k)}

/* ---- the progress in the way of the skin ---- each gets the canvas, its width and height, the part that is played, the colours, how loud it is at a place from 0 to 1, and the song */
const DRAW={
  dial(g,w,h,p,c,v,s){const small=h<30,b=h-(small?3:8);g.fillStyle=c.mu;g.fillRect(4,b,w-8,1);for(let x=6,i=0;x<w-4;x+=5,i++){const y=3+v(x/w)*(b-(small?4:20));g.fillStyle=x/w<=p?c.acc:c.rest;g.fillRect(x,b-y,i%5?1:2,y)}
    if(!small&&s.d){g.fillStyle=c.mu;g.font='600 10.5px Candara,"Ubuntu","Noto Sans",sans-serif';g.textAlign='center';const step=[1,2,5,10,20,60].find(m=>m*60/s.d*w>=26)||60;for(let m=step;m*60/s.d*w<w-8;m+=step)g.fillText(m,m*60/s.d*w,12)}g.fillStyle=c.dark?'#ff4a2e':'#c01818';g.fillRect(p*w-1,2,2.5,h-4)},
  /* the hubs lie over it as elements of their own, so that turning them draws nothing. They turn clockwise and the tape runs over their top, so both go the way of the song:
     off the left reel where it touches it, over two guides, and onto the right one */
  tape(g,w,h,p,c,v,s,low){const small=h<30,{R,at,mid,room}=reelOf(h,low),top=small?2:h*.1,guide=room-3,touch=r=>{const x=guide-at,y=top-mid,turn=Math.atan2(y,x)-Math.acos(Math.min(1,r/Math.hypot(x,y)));return[at+r*Math.cos(turn),mid+r*Math.sin(turn)]},l=wound(1-p)*R,r=wound(p)*R,[lx,ly]=touch(l),[rx,ry]=touch(r);
    for(const[x,q]of[[at,l],[w-at,r]]){if(small){g.fillStyle='#8a5a40';g.beginPath();g.arc(x,mid,q,0,7);g.fill();continue}
      g.save();g.beginPath();g.arc(x,mid,q,0,7);g.clip();const rad=g.createRadialGradient(x,mid,q*.3,x,mid,q);rad.addColorStop(0,'#3b2418');rad.addColorStop(1,'#6e4530');g.fillStyle=rad;g.fillRect(x-q,mid-q,2*q,2*q);
      g.lineWidth=.7;for(let u=q-.8;u>q*.4;u-=1.6){g.strokeStyle='rgba(255,255,255,'+(.03+.05*(Math.floor(u*7)%3))+')';g.beginPath();g.arc(x,mid,u,0,7);g.stroke()}
      const sh=g.createLinearGradient(x-q,mid-q,x+q,mid+q);sh.addColorStop(.2,'rgba(255,255,255,0)');sh.addColorStop(.42,'rgba(255,255,255,.26)');sh.addColorStop(.55,'rgba(255,255,255,0)');sh.addColorStop(.8,'rgba(255,255,255,.12)');sh.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=sh;g.fillRect(x-q,mid-q,2*q,2*q);g.restore()}
    g.strokeStyle=small?'#a9744f':'#7a4e37';g.lineWidth=small?1:2;g.lineJoin='round';g.beginPath();g.moveTo(lx,ly);g.lineTo(guide,top);g.lineTo(w-guide,top);g.lineTo(w-rx,ry);g.stroke();
    if(!small)for(const x of[guide,w-guide]){g.fillStyle='#e9e6dc';g.strokeStyle='rgba(0,0,0,.55)';g.lineWidth=1;g.beginPath();g.arc(x,top+1.8,2.8,0,7);g.fill();g.stroke()}
    const from=room,long=w-2*from;for(let x=0;x<long;x+=3){const q=x/long,y=Math.max(2,v(q)*h*(small?.72:.56));g.fillStyle=q<=p?c.acc:c.rest;g.fillRect(from+x,small?(h-y)/2-1:h*.44-y/2,2,y)}
    if(!small&&long>20){const sy=Math.round(h*.74);g.fillStyle='#a9adb4';for(let i=0;i<=20;i++)g.fillRect(Math.round(from+2+i*(long-5)/20),sy,1,i%5?4:7);
      const scY=Math.min(h-5,sy+7);for(const[sx,a]of[[from+6,.5],[w-from-6,1.2]]){const sr=2.4,sg=g.createRadialGradient(sx-sr*.3,scY-sr*.3,0,sx,scY,sr);sg.addColorStop(0,'#e9ecee');sg.addColorStop(1,'#6d747a');g.fillStyle=sg;g.strokeStyle='rgba(0,0,0,.5)';g.lineWidth=.6;g.beginPath();g.arc(sx,scY,sr,0,7);g.fill();g.stroke();
        g.strokeStyle='rgba(0,0,0,.55)';g.lineWidth=.8;const dx=Math.cos(a)*sr*.6,dy=Math.sin(a)*sr*.6;g.beginPath();g.moveTo(sx-dx,scY-dy);g.lineTo(sx+dx,scY+dy);g.moveTo(sx+dy,scY-dx);g.lineTo(sx-dy,scY+dx);g.stroke()}
      const gl=g.createLinearGradient(0,0,w*.45,h);gl.addColorStop(0,'rgba(255,255,255,.18)');gl.addColorStop(.35,'rgba(255,255,255,.04)');gl.addColorStop(.36,'rgba(255,255,255,0)');g.fillStyle=gl;g.beginPath();g.moveTo(0,0);g.lineTo(w*.45,0);g.lineTo(w*.34,h);g.lineTo(0,h);g.closePath();g.fill()}},
  kolam(g,w,h,p,c,v){const small=h<30,D=small?7:15,n=Math.floor(w/D),m=h/2;g.lineCap='round';for(let k=0;k<n;k++){const x=(k+.5)*D;g.fillStyle=x/w<=p?c.acc:c.mu;g.beginPath();g.arc(x,m,small?.9:1.7,0,7);g.fill()}
    const tall=Array.from({length:n+2},(_,j)=>v(Math.min(1,(j+.5)/n))),at=x=>{const k=Math.max(0,x/D-.5),i=Math.floor(k),f=k-i;return Math.max(h*.13,(tall[i]*(1-f)+(tall[i+1]??0)*f)*h*.46)};
    for(const[from,to,ink,wide]of[[p*w,n*D,c.rest,1.1],[0,Math.min(p*w,n*D),c.fg,small?1.2:2.1]])for(const d of[1,-1]){g.strokeStyle=ink;g.lineWidth=wide;g.beginPath();for(let x=from;x<=to;x+=1.2){const y=m+d*Math.sin(x/D*Math.PI)*at(x);x===from?g.moveTo(x,y):g.lineTo(x,y)}g.stroke()}},
  book(g,w,h,p,c,v){const small=h<30,b=h-(small?3:7);g.fillStyle=c.fg;g.fillRect(0,b+1,w,1.6);if(!small)g.fillRect(0,b+5,w,.8);for(let x=1;x<w;x+=3.5){const y=2+v(x/w)*(b-4),on=x/w<=p;g.fillStyle=on?c.fg:c.rest;g.fillRect(x,b-y,on?2:1,y)}g.fillStyle=c.fg;g.beginPath();g.moveTo(p*w,b+1);g.lineTo(p*w-5,h);g.lineTo(p*w+5,h);g.fill()},
  silk(g,w,h,p,c,v){const small=h<30,D=small?5:10,b=h-(small?3:6);for(let x=0;x<w-D/2;x+=D){const y=4+v((x+D/2)/w)*(b-6);g.beginPath();g.moveTo(x+.5,b);g.lineTo(x+D/2,b-y);g.lineTo(x+D-.5,b);g.closePath();g.fillStyle=(x+D/2)/w<=p?c.acc:c.rest;g.fill()}g.fillStyle=c.zari;g.fillRect(0,b+1,w,small?1:2);if(!small)g.fillRect(0,b+4,w,1)},
  led(g,w,h,p,c,v){const small=h<30,D=small?4:7,q=small?3:5,n=Math.floor((h-6)/q);for(let x=5;x<w-6;x+=D){const l=Math.max(1,Math.round(v(x/w)*n)),on=x/w<=p;for(let i=0;i<n;i++){g.fillStyle=i>=l?'#fff':i/n>.82?'#ff5a45':i/n>.6?'#ffc247':'#4fe08a';g.globalAlpha=i>=l?.05:on?1:.3;g.fillRect(x,h-4-(i+1)*q+1,D-2,q-1.5)}}g.globalAlpha=1;g.fillStyle='#fff';g.fillRect(p*w-1,2,2,h-4)},
  blocks(g,w,h,p,c,v){const D=h<30?5:8;for(let x=0;x<w-1;x+=D){const y=Math.max(1,Math.ceil(v(x/w)*8))/8*(h-4);g.fillStyle=x/w<=p?c.acc:c.rest;g.fillRect(x,h-y,D-1,y)}},
  lcd(g,w,h,p,c,v){const q=h<30?3:4;for(let x=2;x<w-2;x+=q){const l=Math.max(1,Math.round(v(x/w)*(h-6)/q));g.fillStyle=x/w<=p?'#46e07c':'#1f6b40';for(let i=0;i<l;i++)g.fillRect(x,h-3-(i+1)*q,q-1,q-1)}g.fillStyle='#eafff1';g.fillRect(p*w-2,1,4,h-2)},
  wave(g,w,h,p,c,v){for(let x=0;x<w;x+=3){const y=Math.max(2,v(x/w)*h*.94);g.fillStyle=x/w<=p?c.acc:c.rest;g.fillRect(x,(h-y)/2,2,y)}}};
/* the colours come from the box, whose style names one for each: a canvas does not know the variables */
const inksOf=(box,win=window)=>{const s=win.getComputedStyle(box);return{acc:s.color,rest:s.borderTopColor,mu:s.outlineColor,fg:s.caretColor,zari:s.columnRuleColor,dark:isDark()}};
const penOn=(c,w,h,r)=>{const W=Math.round(w*r),H=Math.round(h*r);if(c.width!==W||c.height!==H){c.width=W;c.height=H}const g=c.getContext('2d');g.setTransform(r,0,0,r,0,0);g.clearRect(0,0,w,h);g.globalAlpha=1;return g};
/* how loud a song is at a place. Before it is measured, and without the sound tools, it is even */
const loudAt=w=>{if(!w)return()=>.3;const n=w.length/2;let top=1;for(let i=1;i<w.length;i+=2)if(w[i]>top)top=w[i];return q=>{const k=Math.min(n-1,Math.floor(q*n));let s=0;for(let i=Math.max(0,k-1);i<=Math.min(n-1,k+1);i++)s=Math.max(s,w[2*i+1]);return s/top}};
/* the reels of the tape: how big a full one is, where its middle is, and how much room it takes at each side. With the times below them (low) they sit higher, and a long time has room too */
const timeHigh=()=>Math.round(setting('fs',13)*1.2);
const reelOf=(h,low)=>{if(low){const R=Math.min(h*.34,(h*.9-timeHigh()-2)/2),room=Math.round(Math.max(2*R+12,4*setting('fs',13)));return{R,at:room/2,mid:h*.1+R,room}}const R=h<30?h/2-2:h*.34;return{R,at:5+R,mid:h/2,room:Math.round(2*R+12)}};
/* the times of the song are in the window of the tape, each under its reel, and the window has their room. A low window keeps them beside it.
   This changes how wide the line is, so it comes before anything is measured or drawn */
const timesIn=()=>!!(cur&&waveKind()&&!barAt.thin&&skinProg()==='tape')&&reelOf(barAt.wave,true).R>=15;
function placeTimes(){const in_=timesIn(),e=$('pos');e.classList.toggle('intape',in_);if(in_){e.style.setProperty('--col',reelOf(barAt.wave,true).room+'px');e.style.setProperty('--timeh',timeHigh()+'px')}}
/* how far from the middle the tape reaches on a reel that holds this part of it. There is as much of it on both together at any time, so what counts is the area */
const wound=part=>Math.sqrt(.25+.75*Math.max(0,Math.min(1,part)));
/* the fuller a reel is, the slower it turns, since the tape goes by as fast as ever. After a jump both turn fast for a moment, the way the tape goes (wind) */
function turnReels(box){const fast=(box.windTo||0)*9,p=box.tape?.p??0;[...box.querySelectorAll('.reel')].forEach((e,i)=>{const n=e.getAnimations?.()[0],rate=fast||wound(.5)/wound(i?p:1-p);if(!n)return;
    /* backwards it would stop at its beginning, so it is put a thousand turns ahead, which looks the same */
    if(rate<0&&n.currentTime<3e5)n.currentTime+=2.8e6;/* what it was told last, since playbackRate stays as it was until the browser gets to it */
    if(!(Math.abs(n.told-rate)<.02)){n.told=rate;n.updatePlaybackRate(rate)}})}
function runTape(box,p){if(!cur){box.tape={s:null,p:0,at:performance.now()};box.windTo=0;box.classList.remove('wind');clearTimeout(box.windEnd);return turnReels(box)}
  const had=box.tape,at=performance.now(),d=cur.d||0;box.tape={s:cur,p,at};
  if(had?.s===cur){const by=(p-had.p)*d,far=Math.min(2,d/4),went=sounding()?(at-had.at)/1000:0;if(by<-far||by-went>far){box.windTo=Math.sign(by);box.classList.add('wind');clearTimeout(box.windEnd);box.windEnd=setTimeout(()=>{box.windTo=0;box.classList.remove('wind');turnReels(box)},400)}}
  turnReels(box)}
HD.drawLine=()=>paintWave();
/* the same work as waveInto in 7e-song.js does for the waveform */
function skinInto(c,box,x_,again){const win=box.ownerDocument.defaultView,r=win.devicePixelRatio,w=box.clientWidth,h=box.clientHeight,kind=skinProg(),s=cur||null,p=s?x_:0,wave=s?whole.of(s)?.wave:null,low=box.id==='line'&&timesIn();if(!w||!h)return true;
  if(kind==='tape'){if(!box.querySelector('.reel'))for(const side of['left','right'])el('i',null,box,'reel '+side);const{R,at,mid,room}=reelOf(h,low);for(const[k,v]of[['in',room],['reel',at],['mid',mid],['hub',Math.round(R*.84)]])box.style.setProperty('--'+k,v+'px');runTape(box,p)}else box.style.removeProperty('--in');
  const ink=inksOf(box,win),key=[s?s.i:'none',w,h,r,Math.round(p*w*r),...Object.values(ink),kind,!!wave,low&&timeHigh()].join();if(!again&&key===c.key)return true;c.key=key;DRAW[kind](penOn(c,w,h,r),w,h,p,ink,loudAt(wave),s||{},low);return true}

/* ---- in the settings ---- the pictures are the skins themselves, made small */
const SAMPLE=Array.from({length:400},(_,i)=>i%2?Math.round(255*Math.min(1,(.35+.6*Math.abs(Math.sin(i/47)))*(.7+.3*Math.abs(Math.sin(i*1.7))))):255);
const skinCards=$('skins'),skinPics=[];let picsFor='';
for(const k in SKINS){const b=el('button',null,skinCards),p=el('span',null,b,'sk');b.dataset.k=k;if(k==='oli')p.classList.add('asoli');el('span',null,p,'tex');const lines=(box,all)=>{for(const[y,w]of all)el('s',null,box).style.cssText='top:'+y+'px;width:'+w+'%'};
  lines(el('span',null,p,'p1'),[[8,70],[16,50],[24,62]]);const q=el('span',null,p,'p2');el('span','Songs',q,'h');lines(q,[[20,72],[27,55]]);el('span',null,p,'d');const box=el('span',null,p,'w');skinPics.push([k,p,box,el('canvas',null,box)]);el('b',SKINS[k].t,b);b.onclick=()=>HD.skin(k)}
/* only drawn when they can be seen */
const paintPics=()=>{if(!skinCards.offsetWidth)return;const key=[isDark(),JSON.stringify(skinOwn()),devicePixelRatio,skinCards.offsetWidth].join();if(key===picsFor)return;picsFor=key;const loud_=loudAt(SAMPLE);for(const[k,p,box,c]of skinPics){wear(p,k);const w=box.clientWidth,h=box.clientHeight;if(w&&h)DRAW[skinProg(k)==='tape'?'wave':skinProg(k)](penOn(c,w,h,devicePixelRatio),w,h,.45,inksOf(box),loud_,{})}};
HD.skin=k=>{if(!Object.hasOwn(SKINS,k))return;setSetting('skin',k==='oli'?undefined:k);look()};
/* what was set by hand and now covers what the skin has */
const SKINSET=['acc','corner','skinpattern','skinletters'],setByHand=()=>SKINSET.some(k=>setting(k)!=null&&!(k==='acc'&&setting(k)===0));
$('skinback').onclick=()=>{const had=setting('acc'),old=Object.fromEntries(SKINSET.map(k=>[k,setting(k)])),put_=o=>{HD.store.change('settings',s=>({...s,...o}),{});look()};put_(Object.fromEntries(SKINSET.map(k=>[k,undefined])));HD.say('Colour, corners, letters and pattern are the skin’s own again.',()=>put_(old))};
const ownParts=[];{const box=$('skinown'),set=(k,v)=>{setSetting('skinown',{...skinOwn(),[k]:v});look()},line=name=>{const l=el('label',null,box,'ln');el('span',name,l);return l};
  for(const[k,name,hi,c]of[['hue','Page',359,'hues'],['deep','How strong',80,''],['acc','Accent',359,'hues']]){const r=el('input',null,line(name),c);r.type='range';r.max=hi;r.id='own_'+k;r.oninput=()=>set(k,+r.value);ownParts.push(o=>{r.value=o[k];fill(r)})}
  const kinds=Object.keys(SKINS).filter(mixable).map(k=>[k,SKINS[k].t]);for(const[k,name,all]of[['base','Shapes of',kinds],['letters','Letters of',kinds],['prog','Progress',Object.entries(PROGRESSES)]]){const s=el('select',null,line(name));s.id='own_'+k;for(const[v,t]of all)s.add(new Option(t,v));s.onchange=()=>set(k,s.value);ownParts.push(o=>s.value=o[k])}
  const row=el('div',null,box,'row');el('button','Copy as text',row,'btn').onclick=()=>copy(ownText(),'Copied. Paste it into Oli on another computer.');el('button','Paste…',row,'btn').onclick=async()=>{const t=await HD.ask('Paste the text of a skin');if(t==null)return;const o=ownFrom(t);if(!o)return HD.say('This is not the text of a skin.');const had=skinOwn();setSetting('skinown',o);look();HD.say('This is your own skin now.',()=>{setSetting('skinown',had);look()})}}
/* one short line, such as: oli-skin 285 45 75 oli silk kolam */
const ownText=()=>'oli-skin '+Object.values(skinOwn()).join(' '),ownFrom=t=>{const x=t.trim().split(/\s+/);if(x.shift()!=='oli-skin'||x.length!==6)return null;const o={};for(const[i,k]of Object.keys(OWNFIRST).entries()){const v=i<3?+x[i]:x[i];if(!x[i]||!OWNRIGHT[k](v))return null;o[k]=v}return o};
function paintSkins(){const k=skinNow(),oli=k==='oli';for(const b of skinCards.children)b.setAttribute('aria-pressed',b.dataset.k===k);$('skinis').textContent=SKINS[k].d;$('skinown').hidden=k!=='own';if(k==='own')for(const f of ownParts)f(skinOwn());
  $('black').parentNode.hidden=$('lights').parentNode.hidden=!oli;$('skinback').hidden=!setByHand();$('letters_').parentNode.hidden=oli;$('patterns').parentNode.hidden=!SKINS[skinShape()].tk;$('corners').firstChild.hidden=oli;$('accents').lastChild.hidden=byCover(k);paintPics()}
