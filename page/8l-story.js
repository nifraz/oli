/* ---- the story of an album ---- the text of its article, as saved in the catalogue. The file is loaded when the first one is opened */
let storyAsked=null;HD.onLibrary(()=>{delete window.STORY;storyAsked=null});
const withStories=then=>{if(window.STORY)return then();if(storyAsked)return storyAsked.push(then);storyAsked=[then];
  HD.source.loadStory().then(d=>{window.STORY=d||{};const all=storyAsked||[];storyAsked=null;for(const f of all)f();if(!Object.keys(window.STORY).length)delete window.STORY},()=>{const all=storyAsked||[];storyAsked=null;for(const f of all)f()})};
const storyKey=s=>s?.film?.w?filmOf[s.i][0]:null;
HD.openStory=s=>{const k=storyKey(s),d=$('story'),box=d.querySelector('.page'),foot=d.querySelector('footer');if(!k)return;d.querySelector('h2').textContent=s.film.t||s.al.t;box.replaceChildren();foot.replaceChildren();linesSoon(box,'Loading…');if(!d.open)d.showModal();
  withStories(()=>{if(!d.open)return;box.replaceChildren();const x=window.STORY?.[k];if(!x){el('p','The story is missing. Double-click “Update Oli” in your music folder, then reload this page.',box,'m');return}
    for(const[level,head,text]of x[1]){if(head)el(level>2?'h4':'h3',head,box);for(const p of text.split(/\n+/))if(p.trim())el('p',p,box)}
    const link=(t,u)=>{const a=el('a',t,foot);a.href=u;a.target='_blank';a.rel='noopener noreferrer'};foot.append('From the Wikipedia article “');link(x[0],'https://en.wikipedia.org/wiki/'+encodeURIComponent(x[0].replaceAll(' ','_')));foot.append('”, ');link('CC BY-SA 4.0','https://creativecommons.org/licenses/by-sa/4.0/');foot.append(', as text only.');box.focus({preventScroll:true});d.scrollTop=0})};
