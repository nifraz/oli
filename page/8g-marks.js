/* ---- bookmarks and notes ---- "marks" holds them for each song: [[second, text]], and the note about the whole song has null for the second */
const MARKED='With bookmarks or notes';let marks=HD.store.get('marks',{});
const inPlace=l=>[...l].sort((p,q)=>(p[0]??-1)-(q[0]??-1)),setMarks=(s,f)=>HD.store.change('marks',m=>{const o={...m},l=inPlace(f(o[s.i]||[]));if(l.length)o[s.i]=l;else delete o[s.i];return o},{});
const sameSpot=(p,q)=>p===q||p!==null&&q!==null&&Math.abs(p-q)<1;
HD.mark=(s,t,said='')=>setMarks(s,l=>l.some(e=>sameSpot(e[0],t))?l:[...l,[t,said]]);
const editMark=async(s,t)=>{const had=(marks[s.i]||[]).find(e=>e[0]===t),said=await HD.ask(t===null?'Note about '+s.t:'Note for '+fmt(Math.floor(t)),had?.[1]||'');if(said===null)return;const x=said.trim();setMarks(s,l=>{const rest=l.filter(e=>e[0]!==t);return t===null&&!x?rest:[...rest,[t,x]]})};
HD.markNow=()=>{if(!cur||cur.gone)return HD.say('Play a song first.');const s=cur,t=Math.round(A[live].currentTime*10)/10,near=(marks[s.i]||[]).find(e=>e[0]!==null&&sameSpot(e[0],t));HD.mark(s,t);HD.say((near?'There is a bookmark at ':'Bookmarked at ')+fmt(Math.floor(near?near[0]:t))+'.',()=>editMark(s,near?near[0]:t),near?.[1]?'Change its note':'Add a note')};
const goMark=(s,t)=>{if(s!==cur){HD.play(s.al.s,s.al.s.indexOf(s));load(pos,true,t)}else{A[live].currentTime=t;if(!sounding())HD.toggle()}};
/* small ticks over the progress bar */
const paintTicks=()=>{const box=$('ticks'),d=A[live].duration||cur?.d;box.replaceChildren();if(d&&drill?.b!=null&&drill.a!=null){const p=el('i',null,box,'dshade'+(drill.rep?'':' off_'));p.style.left=drill.a/d*100+'%';p.style.width=(drill.b-drill.a)/d*100+'%'}if(d)for(const[t,said]of cur&&marks[cur.i]||[])if(t!==null&&t<=d){const b=el('button',null,box);b.style.left=t/d*100+'%';b.tip=(fmt(Math.floor(t))+' '+said).trim();b.setAttribute('aria-label','Go to '+b.tip);b.tabIndex=-1;const s=cur;b.onclick=()=>goMark(s,t)}};
/* the part of Details */
const noteButton=(s,par)=>{if(!(marks[s.i]||[]).some(e=>e[0]===null))put(el('button',null,par,'ic note_'),'edit','Write a note about this song').onclick=()=>editMark(s,null)};
function markRows(s,par){const l=marks[s.i]||[];if(!l.length)return;const box=el('div',null,par,'mks');for(const e of l){const[t,said]=e,r=el('div',null,box,'mk');if(t!==null)el('button',fmt(Math.floor(t)),r,'nm go_').onclick=()=>goMark(s,t);el('span',said,r,'txt');put(el('button',null,r,'ic ed'),'edit',said?'Change this note':'Add a note').onclick=()=>editMark(s,t);
    put(el('button',null,r,'ic rm'),'x',t===null?'Remove this note':'Remove this bookmark').onclick=()=>{setMarks(s,l=>l.filter(x=>x[0]!==t));HD.say(t===null?'Removed the note.':'Removed the bookmark at '+fmt(Math.floor(t))+'.',()=>setMarks(s,l=>[...l.filter(x=>x[0]!==t),e]))}}}
watchers.push(k=>{if(k==='marks'){marks=HD.store.get('marks',{});paintTicks();HD.refresh('details','lists');if(HD.query.source.name===MARKED)reread(true)}});for(const k of['song','state'])HD.on(k,paintTicks);
