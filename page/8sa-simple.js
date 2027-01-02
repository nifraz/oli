/* ---- simple ---- fewer buttons, and words on those that stay. Nothing is taken away for good: all that is hidden is in the menus, in Settings and behind Ctrl+K, and turning it off brings everything back as it was */
const simple=()=>setting('simple',false)===true;
/* the bar for that: what one needs to listen, whatever else was chosen for it */
const simpleBar=o=>({...o,...BARSTYLES.two[2],place:o.place,vol:'slider',marks:'heart',aud:'none',ten:false,rest:'none',off:Object.keys(BARTOOLS).filter(k=>!['bl','bq'].includes(k))});
const dressSimple=()=>{document.body.classList.toggle('simple',simple());for(const[id,t]of[['bl','Lyrics'],['bq','Playing']])$(id).dataset.word=t};
HD.setSimple=on=>{setSetting('simple',on||undefined);dressSimple();dressBar(true);HD.refresh();$('simple').checked=simple();HD.say(on?'Fewer buttons now. Ctrl+K and the menus have the rest.':'All buttons are back.',()=>HD.setSimple(!on))};
dressSimple();$('simple').checked=simple();$('simple').onchange=()=>HD.setSimple($('simple').checked);
