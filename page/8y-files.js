/* ---- songs from outside ---- "Open with Oli" in the file manager, or files dropped on the page. A song that the library has plays as that one. Any other is a guest until Oli is closed: it holds its own file (s.file) and is in no list and no filter.
   Without a library the guests are one, for the time being ("passing"), and the queue of last time is left alone */
const guestWords={},guestAlbums=new Set();
/* the cover inside a file, or null. The scan leaves it out, since albums have theirs in the folder */
async function artIn(file){const at=async(a,b)=>new Uint8Array(await file.slice(a,b).arrayBuffer()),n=(b,i)=>mp4Uint(b,i,4),head=await at(0,16);
  if(boxName(head,0)==='fLaC'){for(let p=4,last=0;!last&&p+4<=file.size;){const h=await at(p,p+4),size=mp4Uint(h,1,3);last=h[0]&128;if((h[0]&127)===6)return flacPicture(await at(p+4,p+4+size));p+=4+size}return null}
  if(boxName(head,4)!=='ftyp')return otherPicture(file);
  for(let p=0;p+8<=file.size;){const h=await at(p,p+16);let size=n(h,0),from=8;if(size===1){size=mp4Uint(h,8,8);from=16}size||=file.size-p;if(size<from)return null;
    if(boxName(h,4)==='moov'){const b=await at(p+from,p+size);for(const[x,y]of mp4Inside(b,['udta','meta']))for(const[c,d]of mp4Inside(b,['ilst','covr','data'],x+4,y))return new Blob([b.subarray(c+8,d)]);return null}p+=size}return null}
/* albums of these files, like those of a library */
async function guestsOf(files){const albums=new Map();
  for(const f of files){const{library,lyrics}=await buildScanned([[f.name,async()=>f]],new Map(),'guest'),a=library.albums[0],key=a.t+'\n'+(a.by||[]).join();Object.assign(guestWords,lyrics);for(const s of a.s){s.file=f;s.q||=a.q}
    const had=albums.get(key);if(had){had.s.push(...a.s);continue}albums.set(key,a);a.p='Opened files/'+key.replace('\n',' ').trim();
    const art=await artIn(f).catch(()=>null);if(art?.size){a.art=art;a.pic=URL.createObjectURL(art);a.c='cover';a.h=await coverHue(art)||undefined}}
  return[...albums.values()]}
HD.openFiles=async files=>{const written=files.filter(f=>/\.m3u8?$/i.test(f.name));if(written.length&&LIB){HD.importM3u8(written);files=files.filter(f=>!written.includes(f));if(!files.length)return}const mine=[],others=new Map();for(const f of files)SCAN_AUDIO.test(f.name)?mine.push(f):otherKind(others,f.name);const n=howMany(others);
  if(!mine.length){if(n)HD.say('Oli can’t play '+(n>1?'these':'this')+': '+saidOthers(others)+'. It plays '+PLAYS+'.');return}
  const albums=await guestsOf(mine);if(window.LYRICS)Object.assign(LYRICS,guestWords);
  if(!LIB){HD.setSourceBackend({...filesSource(new Map(),'Opened files',{lyrics:guestWords}),passing:true});HD.mountLibrary({v:1,built:'',albums},{});HD.play(HD.songs,0);
    HD.notice('passing','Oli plays the files that you opened. Your own library is not open.',['Open my library',()=>showConnect(true)],['Close'])}
  else{const ss=albums.flatMap(a=>{const all=a.s.map(s=>HD.byId.get(s.i)||s);if(all.some(s=>s.file)){indexAlbum(a);guestAlbums.add(a.p);for(const s of a.s)s.r_=1e9}return all});
    if(pos<0)HD.play(ss,0);else{HD.playNext(ss);failed=0;way=1;load(pos+1,true)}}
  if(n)HD.say('Left out '+saidOthers(others)+'. Oli plays '+PLAYS+'.')};
/* those that came with the start wait for the library, or until it is clear that none opens by itself */
let waiting_=null,begun=false;const filesCome=fs=>{if(LIB||begun)return HD.openFiles(fs);waiting_=fs};
const filesGo=()=>{begun=true;const fs=waiting_;waiting_=null;if(fs)HD.openFiles(fs)};
