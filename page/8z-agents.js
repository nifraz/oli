/* ---- AI agents ---- programs such as Claude Code that find and play songs for a profile, over the address /mcp of the server (agents.py). Here they get a key, and one sees and says what they may do */
const MAYS={look:['Only look','Find songs, read lyrics, see what you play','May only look'],play:['Look and play','Also play songs on your devices','May look and play'],change:['Look, play and change','Also playlists, ratings and favourites','May look, play and change']};
const mayAgents=()=>!!HD.source?.agents&&!!PROFILE&&!!meHere()?.id;
/* on the page of the profile, under its devices */
HD.agentsPart=page=>{if(!HD.source.agents)return;const par=el('div',null,page,'agentpart_');el('h3','Agents',par);const ul=el('ul',null,par,'whos_ agents_'),say=whoSay(par),foot=el('div',null,par,'row');el('button','Connect an agent…',foot,'btn connect_').onclick=()=>HD.connectAgent();
  const paint=async()=>{let all;try{all=(await askServer('agents')).agents}catch(e){return whoSay(par,said_(e))}ul.replaceChildren();if(!all.length)el('li','An agent such as Claude Code can find and play your music when you ask it to. None is connected.',ul,'m s');
    for(const a of all){const li=el('li',null,ul),t=el('span',null,li),may=el('select',null,li);el('b',a.name,t);el('span','Used '+ago(a.seen),t,'m s');for(const[k,[,,said]]of Object.entries(MAYS))el('option',said,may).value=k;may.value=a.may;may.setAttribute('aria-label','What '+a.name+' may do');
      may.onchange=async()=>{try{await askServer('agent-allow',{id:a.id,may:may.value});a.may=may.value;whoSay(par,'Saved.',false)}catch(e){may.value=a.may;whoSay(par,said_(e))}};
      el('button','Remove',li,'btn').onclick=async()=>{if(!await dialog('Remove '+a.name+'? Its key does not work any more then.',null,['Remove']))return;try{await askServer('agent-remove',{id:a.id});await paint();whoSay(par,'Removed '+a.name+'.',false)}catch(e){whoSay(par,said_(e))}}}};
  return paint()};
HD.connectAgent=async()=>{if(!mayAgents())return HD.say('This needs a profile on a server of Oli.');whoTitle.textContent='Connect an agent';whoPage.replaceChildren();if(!WHOSHEET.open)WHOSHEET.showModal();
  const form=whoForm(whoPage,'Connect',async()=>{const r=await askServer('agent-add',{name:name.value,may:form.querySelector('[type=radio]:checked').value});showKey(r)}),name=field(form,'Name');form.classList.add('agent_');name.maxLength=60;name.required=true;name.placeholder='Claude Code';
  const box=el('fieldset',null,form);el('legend','It may',box);for(const[k,[t,note]]of Object.entries(MAYS)){const l=el('label',null,box,'c'),i=el('input',null,l),s=el('span',null,l);i.type='radio';i.name='may';i.value=k;i.checked=k==='look';el('b',t,s);el('span',note,s,'m s')}
  el('p','What it reads goes to the company that runs it: titles, lyrics, and what you listen to and when.',form,'m s');const open=el('p','Your profile has no PIN. Anyone on this network can open it and connect an agent.',form,'m s');open.hidden=true;askServer('me').then(r=>{open.hidden=!!r.me?.pin}).catch(()=>{});
  const foot=el('div',null,form,'row foot'),back=el('button','Back',foot,'btn');back.type='button';back.onclick=()=>HD.whoIs();foot.append(form.go);name.focus()};
/* the key is shown once, and leaves the page with it */
function showKey({key,agent}){const at=(HD.source.base||location.origin).replace(/\/+$/,'')+'/mcp';whoTitle.textContent=agent.name;whoPage.replaceChildren();
  const block=(label,text,note)=>{const d=el('div',null,whoPage,'key_'),top=el('div',null,d,'row');el('b',label,top);el('button','Copy',top,'btn').onclick=async()=>{await copy(text,'Copied.');$('dlg').querySelector('input').value=''};el('pre',text,d);if(note)el('p',note,d,'m s')};
  el('p','The key is shown only now. Whoever has it can do what this agent may. It travels over your network without encryption.',whoPage,'m s');block('Address',at);block('Key',key);
  block('For Claude Code, in a terminal','claude mcp add --transport http oli '+at+' --header "Authorization: Bearer '+key+'"','Claude Code keeps the key in its settings. With “headersHelper” it can read it from a keyring instead.');
  const done=el('button','Done',el('div',null,whoPage,'row foot'),'btn go done_');done.onclick=()=>HD.whoIs();done.focus({preventScroll:true})}
$('who').addEventListener('close',()=>{for(const e of document.querySelectorAll('#who .key_'))e.remove()});
