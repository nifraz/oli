/* ---- sound analysis ---- checked against the reference numbers in tests/reference.
   It knows nothing of the page, because it also runs in workers: they get this function as text */
function ANALYSIS(){
  const FLOOR=-140,{PI,abs,min,max,floor,sqrt,log10,sin,cos}=Math,dB=x=>x>1e-12?max(FLOOR,20*log10(x)):FLOOR;

  /* a transform of n points, n a power of four, in place in re and im. fill(i, x, y) puts point i where the transform wants it */
  const fft=n=>{const re=new Float64Array(n),im=new Float64Array(n),at=new Uint32Array(n),stages=[];let digits=0;while(4**digits<n)digits++;if(4**digits!==n)throw Error('fft '+n);
    for(let i=0;i<n;i++){let r=0,x=i;for(let k=0;k<digits;k++){r=r<<2|x&3;x>>=2}at[i]=r}
    for(let h=1;h<n;h*=4){const w=new Float64Array(6*h);for(let j=0;j<h;j++)for(let k=1;k<4;k++){const t=-2*PI*j*k/(4*h);w[6*j+2*k-2]=cos(t);w[6*j+2*k-1]=sin(t)}stages.push([h,w])}
    return{re,im,at,run(){for(const[h,w]of stages)for(let s=0;s<n;s+=4*h)for(let j=0,k=0;j<h;j++,k+=6){const a=s+j,b=a+h,c=b+h,d=c+h;
      const br=re[b]*w[k]-im[b]*w[k+1],bi=re[b]*w[k+1]+im[b]*w[k],cr=re[c]*w[k+2]-im[c]*w[k+3],ci=re[c]*w[k+3]+im[c]*w[k+2],dr=re[d]*w[k+4]-im[d]*w[k+5],di=re[d]*w[k+5]+im[d]*w[k+4];
      const pr=re[a]+cr,pi=im[a]+ci,qr=re[a]-cr,qi=im[a]-ci,sr=br+dr,si=bi+di,tr=br-dr,ti=bi-di;
      re[a]=pr+sr;im[a]=pi+si;re[b]=qr+ti;im[b]=qi-tr;re[c]=pr-sr;im[c]=pi-si;re[d]=qr-ti;im[d]=qi+tr}}}};

  /* how frequencies lie along an axis of so many steps. Every step owns a stretch of them, so nothing between two steps is lost */
  const map=(scale,width,fmin,fmax)=>{const line=scale==='linear',freq=t=>line?fmin+(fmax-fmin)*t:fmin*(fmax/fmin)**t,edges=Float64Array.from({length:width+1},(_,i)=>freq(i/width));
    return{scale,width,fmin,fmax,edges,centres:Float64Array.from({length:width},(_,i)=>sqrt(edges[i]*edges[i+1])),freq,at:f=>line?(f-fmin)/(fmax-fmin):f<=0?0:Math.log(f/fmin)/Math.log(fmax/fmin)}};

  /* what each step of an axis gets when the treble is lifted by so many dB an octave. 1 kHz stays as it is */
  const tilt=(m,much)=>m.centres.map(f=>much*Math.log2(max(f,20)/1000));

  /* the spectrum of both channels. "balanced" uses long pieces of sound for the bass and short ones for the treble. "smooth" is as quick as "fast", but
     reads the bass at four times as many frequencies, as if the piece of 4,096 were followed by silence up to 16,384. For the bass, one sample of 16 is
     enough once everything above it is filtered out, so this takes a transform of 1,024 */
  const DETAIL={fast:[[4096],[]],smooth:[[[1024,4096,16],4096],[300]],balanced:[[16384,4096,1024],[300,3000]]},BLEND=1.35;
  /* lets through what is below the middle of the new range */
  const sieve=by=>{const n=8*by,h=Float64Array.from({length:n},(_,k)=>{const t=(k-n/2)/by,x=k/n;return(t?sin(PI*t)/(PI*t):1)*(.42-.5*cos(2*PI*x)+.08*cos(4*PI*x))}),sum=h.reduce((a,b)=>a+b);return h.map(v=>v/sum)};
  const spectrum=(rate,detail,hop=0)=>{const[sizes,corners]=DETAIL[detail]||DETAIL.fast;let calls=0,mode='',plans=new Map();
    const bands=sizes.map((size,i)=>{const[n,long=n,by=1]=[size].flat(),w=new Float64Array(long);let sum=0;for(let k=0;k<long;k++)sum+=w[k]=.5-.5*cos(2*PI*k/(long-1));
      return{n,long,by,w,sieve:by>1?sieve(by):null,x:by>1?[0,1].map(()=>new Float64Array(long+8*by)):null,f:fft(n),l:new Float64Array(n/2+1),r:new Float64Array(n/2+1),top:corners[i]??rate/2,bin:rate/n/by,scale:by/sum,every:hop&&n>=.15*rate?max(1,floor(rate/60/hop+1e-9)):1}});
    const read=(b,f0,f1,fc)=>{const half=b.n/2,k0=max(0,Math.ceil(f0/b.bin)),k1=min(half,floor(f1/b.bin));if(k1>=k0)return{b,k0,k1};const p=fc/b.bin,i=floor(p);return i>=half?{b,k0:half,k1:half}:{b,k0:i,k1:-1,t:p-i}};
    const planOf=m=>{let p=plans.get(m);if(p)return p;p=[];for(let x=0;x<m.width;x++){const f0=m.edges[x],f1=m.edges[x+1],fc=m.centres[x];let i=bands.findIndex(b=>fc<b.top);if(i<0)i=bands.length-1;const parts=[[read(bands[i],f0,f1,fc),0]];
        if(i<bands.length-1){const lo=bands[i].top/BLEND;if(fc>lo)parts.push([read(bands[i+1],f0,f1,fc),min(1,Math.log(fc/lo)/Math.log(BLEND))])}
        if(i>0){const hi=bands[i-1].top*BLEND;if(fc<hi)parts.push([read(bands[i-1],f0,f1,fc),min(1,Math.log(hi/fc)/Math.log(BLEND))])}p.push(parts)}
      if(plans.size>3)plans.clear();plans.set(m,p);return p};
    const value=(r,p,peak)=>{const s=r.b.scale;if(r.k1<0)return s*(sqrt(p[r.k0])*(1-r.t)+sqrt(p[r.k0+1])*r.t);let v=0;if(peak){for(let k=r.k0;k<=r.k1;k++)if(p[k]>v)v=p[k]}else{let top=0;for(let k=r.k0;k<=r.k1;k++){v+=p[k];if(p[k]>top)top=p[k]}v=max(top,v*r.b.long/r.b.n/r.b.by)}return s*sqrt(v)};
    const thin=({long,by,w,sieve:h,x:[p,q],f:{re,im,at}},L,R,o,m)=>{const edge=h.length/2,taps=h.length;re.fill(0);im.fill(0);for(let i=0;i<long;i++){const x=L[o+i],y=R[o+i],g=w[i];if(m==='lr'){p[edge+i]=x*g;q[edge+i]=y*g}else{p[edge+i]=(x+y)/2*g;q[edge+i]=m==='ms'?(x-y)/2*g:p[edge+i]}}
      for(let i=0,j=0;j<long;i++,j+=by){let x=0,y=0;for(let k=0;k<taps;k++){x+=h[k]*p[j+k];y+=h[k]*q[j+k]}re[at[i]]=x;im[at[i]]=y}};
    return{size:bands[0].n*bands[0].by,
      /* the sound that ends just before place "end" of both arrays. mode: left and right, middle and sides, or both mixed */
      compute(L,R,end,m='lr'){end=Math.round(end);/* a column is 367.5 samples at 44.1 kHz, and at half a sample there is nothing */const all=m!==mode;mode=m;const call=calls++;for(const b of bands){if(!all&&call%b.every)continue;const{n,w,f:{re,im,at,run},l,r}=b,o=end-b.long,half=n/2;
          if(b.by>1)thin(b,L,R,o,m);else if(m==='lr')for(let i=0;i<n;i++){const k=at[i];re[k]=L[o+i]*w[i];im[k]=R[o+i]*w[i]}
          else if(m==='ms')for(let i=0;i<n;i++){const k=at[i],x=L[o+i],y=R[o+i],h=w[i]/2;re[k]=(x+y)*h;im[k]=(x-y)*h}
          else for(let i=0;i<n;i++){const k=at[i];re[k]=im[k]=(L[o+i]+R[o+i])/2*w[i]}
          run();for(let k=0;k<=half;k++){const j=n-k&n-1,a=re[k]+re[j],c=im[k]-im[j],d=im[k]+im[j],e=re[k]-re[j];l[k]=a*a+c*c;r[k]=d*d+e*e}l[0]/=4;r[0]/=4;l[half]/=4;r[half]/=4}},
      /* levels in dB for each step of the axis. The largest in the step, or all of them together */
      project(m,a,b,peak){const p=planOf(m);for(let x=0;x<p.length;x++){const q=p[x];let u=value(q[0][0],q[0][0].b.l,peak),v=value(q[0][0],q[0][0].b.r,peak);
          for(let i=1;i<q.length;i++){const[r,t]=q[i];u=u*(1-t)+value(r,r.b.l,peak)*t;v=v*(1-t)+value(r,r.b.r,peak)*t}a[x]=dB(u);b[x]=dB(v)}}}};

  /* ---- loudness ---- ITU-R BS.1770: K-weighting, the last 0.4 s and 3 s, the whole gated, its range, and peaks between samples */
  const weighting=fs=>{if(abs(fs-48000)<.5)return[[1.53512485958697,-2.69169618940638,1.19839281085285,-1.69065929318241,.73248077421585],[1,-2,1,-1.99004745483398,.99007225036621]];
    /* the filters of the standard, moved to this rate. */
    const k=Math.tan(PI*1681.974450955533/fs),q=k/.7071752369554196,v=10**(3.999843853973347/20),u=v**.4996667741545416,n=1+q+k*k,j=Math.tan(PI*38.13547087602444/fs),p=j/.5003270373238773,m=1+p+j*j;
    return[[(v+u*q+k*k)/n,2*(k*k-v)/n,(v-u*q+k*k)/n,2*(k*k-1)/n,(1-q+k*k)/n],[1,-2,1,2*(j*j-1)/m,(1-p+j*j)/m]]};
  const PHASES=[0,1,2,3].map(p=>{const h=Array.from({length:8},(_,k)=>{const t=k-3-p/4,x=max(0,min(1,(k+p/4)/7));return(abs(t)<1e-9?1:sin(PI*t)/(PI*t))*(.42-.5*cos(2*PI*x)+.08*cos(4*PI*x))}),s=h.reduce((x,y)=>x+y);return h.map(x=>x/s)});
  const lufs=x=>-.691+10*log10(max(x,1e-14)),NONE=-300;
  /* blocks are counted in steps of 0.1 LU from -70 to +5 */
  const blocks=()=>{const n=new Uint32Array(751),of=i=>-70+i*.1,mean=over=>{let s=0,k=0;for(let i=0;i<751;i++)if(n[i]&&of(i)>over){s+=n[i]*10**((of(i)+.691)/10);k+=n[i]}return k?-.691+10*log10(s/k):NONE};
    return{add(ms){if(ms<=0)return;const l=-.691+10*log10(ms);if(l>=-70)n[min(750,floor((l+70)/.1+.5))]++},gated(under){const m=mean(-1/0);if(m<=NONE)return[-70,NONE];const v=mean(m-under);return[v<=NONE?-70:v,m-under]},
      part(over,p){let all=0;for(let i=0;i<751;i++)if(of(i)>over)all+=n[i];if(!all)return NONE;const want=max(1,Math.ceil(all*p));let run=0;for(let i=0;i<751;i++)if(n[i]&&of(i)>over&&(run+=n[i])>=want)return of(i);return NONE}}};
  /* hold: keep the highest peak instead of letting it fall 2 dB a second */
  const loudness=(rate,hold)=>{const[s,h]=weighting(rate),[s0,s1,s2,s3,s4]=s,[,,,h3,h4]=h,short=floor(rate*3),brief=floor(rate*.4),ms=new Float64Array(short),cl=new Float64Array(brief),cr=new Float64Array(brief),step=max(1,floor(rate/10)),longStep=max(1,floor(rate)),fall=hold?1:10**(-.1/rate),B=blocks(),S=blocks(),holdoff=max(1,floor(rate*.2)),LOUD=10**(-1/20);
    /* what it remembers between calls. The loop works on copies, which is much faster */
    let state=[0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,step,longStep,0,0,0];const P=Float64Array.from(PHASES.flat()),MOST=1.0001*max(...PHASES.map(h=>h.reduce((s,x)=>s+abs(x),0)));
    const fixed={s0,s1,s2,s3,s4,h3,h4,short,brief,ms,cl,cr},fall32=fall**32,TOP=new Float64Array(32);let pl=new Float32Array(7),pr=new Float32Array(7);
    const reach=(x,from,m)=>{const top=TOP,Q=P;for(let p=0;p<32;p+=8){const g0=Q[p],g1=Q[p+1],g2=Q[p+2],g3=Q[p+3],g4=Q[p+4],g5=Q[p+5],g6=Q[p+6],g7=Q[p+7];for(let k=0,i=from;k<m;k++,i++){const u=x[i]*g0+x[i+1]*g1+x[i+2]*g2+x[i+3]*g3+x[i+4]*g4+x[i+5]*g5+x[i+6]*g6+x[i+7]*g7,v=u<0?-u:u;if(v>top[k])top[k]=v}}};
    return{process(L,R,n=min(L.length,R.length)){let[a1,a2,b1,b2,c1,c2,d1,d2,w,filled,sumM,sumS,cw,cf,xy,xx,yy,next,nextLong,peak,wait,overs]=state;const{s0,s1,s2,s3,s4,h3,h4,short,brief,ms,cl,cr}=fixed;for(let i=0;i<n;i++){const l=L[i],r=R[i];
        let y=s0*l+a1;a1=s1*l-s3*y+a2;a2=s2*l-s4*y;let z=y+c1;c1=-2*y-h3*z+c2;c2=y-h4*z;let v=z*z;y=s0*r+b1;b1=s1*r-s3*y+b2;b2=s2*r-s4*y;z=y+d1;d1=-2*y-h3*z+d2;d2=y-h4*z;v+=z*z;
        if(filled===short){sumS-=ms[w];sumM-=ms[w>=brief?w-brief:w+short-brief]}else if(w>=brief)sumM-=ms[w-brief];
        ms[w]=v;sumS+=v;sumM+=v;if(++w===short)w=0;if(filled<short)filled++;
        if(!--next){next=step;if(filled>=brief)B.add(sumM/brief)}if(!--nextLong){nextLong=longStep;if(filled>=short)S.add(sumS/short)}
        if(cf===brief){const p=cl[cw],q=cr[cw];xy-=p*q;xx-=p*p;yy-=q*q}else cf++;cl[cw]=l;cr[cw]=r;xy+=l*r;xx+=l*l;yy+=r*r;if(++cw===brief)cw=0;
      }
      /* the peaks between samples: four points for each. They are never above MOST times the largest sample near them, so most pieces can be passed over */
      if(pl.length<n+7){const x=pl,y=pr;pl=new Float32Array(n+7);pr=new Float32Array(n+7);pl.set(x.subarray(0,7));pr.set(y.subarray(0,7))}pl.set(n<L.length?L.subarray(0,n):L,7);pr.set(n<R.length?R.subarray(0,n):R,7);
      for(let i=0;i<n;i+=32){const m=min(32,n-i);let big=0;for(let k=i;k<i+m+7;k++){const x=pl[k],y=pr[k];if(x>big)big=x;else if(-x>big)big=-x;if(y>big)big=y;else if(-y>big)big=-y}
        const down=m===32?fall32:fall**m;if(MOST*big<=peak*down&&MOST*big<=LOUD){peak*=down;wait=wait>m?wait-m:0;continue}
        TOP.fill(0);reach(pl,i,m);reach(pr,i,m);for(let k=0;k<m;k++){const top=TOP[k];peak*=fall;if(top>peak)peak=top;if(wait>0)wait--;if(top>LOUD&&!wait){overs++;wait=holdoff}}}
      pl.copyWithin(0,n,n+7);pr.copyWithin(0,n,n+7);state=[a1,a2,b1,b2,c1,c2,d1,d2,w,filled,sumM,sumS,cw,cf,xy,xx,yy,next,nextLong,peak,wait,overs]},
      read(){const[,,,,,,,,,filled,sumM,sumS,,cf,xy,xx,yy,,,peak,,overs]=state,[whole]=B.gated(10),[,gate]=S.gated(20),hi=S.part(gate,.95),lo=S.part(gate,.1),m=min(filled,brief),both=sqrt(max(0,xx)*max(0,yy)),rl=cf?sqrt(max(0,xx)/cf):0,rr=cf?sqrt(max(0,yy)/cf):0,rms=sqrt((rl*rl+rr*rr)/2);
        return{m:m?lufs(sumM/m):-70,s:filled?lufs(sumS/filled):-70,i:whole,lra:hi>NONE&&lo>NONE?max(0,hi-lo):0,tp:20*log10(max(peak,1e-9)),crest:rms>1e-9?20*log10(max(peak,1e-9)/rms):0,corr:both>1e-12?xy/both:0,bal:rl+rr>1e-9?(rr-rl)/(rl+rr):0,overs}}}};

  /* ---- beat, tempo and brightness ---- from how the spectrum changes, so many times a second */
  const features=rate=>{const recent=new Float64Array(max(3,Math.round(1.5*rate))),line=new Float64Array(max(4,Math.round(512/60*rate)));let prev=null,rn=0,rh=0,head=0,count=0,sinceHit=1,sinceTempo=0;
    const F={flux:0,hit:false,pulse:0,bpm:0,centroid:.5,update(db,dt=1/rate){F.hit=false;const n=db.length;if(n<8)return;if(prev?.length!==n){prev=Float64Array.from(db);return}
        let rise=0,weight=0,energy=0;for(let i=0;i<n;i++){const v=db[i],d=v-prev[i];if(d>0)rise+=d;prev[i]=v;if(v>FLOOR){const a=Math.exp(v*.11512925464970229);energy+=a;weight+=a*i}}F.flux=rise/n;
        if(energy>1e-12)F.centroid+=(weight/energy/(n-1)-F.centroid)*(1-Math.exp(-dt/.45));
        line[head]=F.flux;head=(head+1)%line.length;if(count<line.length)count++;
        sinceHit+=dt;let mean=0,far=0;for(let i=0;i<rn;i++)mean+=recent[i];if(rn)mean/=rn;for(let i=0;i<rn;i++)far+=(recent[i]-mean)**2;
        if(rn>=floor(recent.length/3)&&F.flux>max(.05,mean+1.6*(rn>1?sqrt(far/(rn-1)):0))&&sinceHit>=.06){F.hit=true;sinceHit=0}
        recent[rh]=F.flux;rh=(rh+1)%recent.length;if(rn<recent.length)rn++;
        F.pulse=F.hit?1:F.pulse*Math.exp(-dt/.2);sinceTempo+=dt;if(sinceTempo>=.5){sinceTempo=0;F.bpm=tempo(count<line.length?line.slice(0,count):[...line.slice(head),...line.slice(0,head)],rate)}}};return F};

  /* ---- the tempo ---- of a song, or of the last seconds, from the flux "rate" times a second. A rhythm often repeats best after one and a half beats, so one repeat
     says little. After a real beat the sound repeats at half a beat too, and at two, three and four beats. How much each of them counts, and how
     usual a tempo is, was learned from 169 songs whose tempo was known. Twice or half the tempo can fit as well, so this stays a good guess */
  const tempo=(flux,rate)=>{const n=Math.round(12*rate),far=4*rate+8,sums=new Float64Array(far+2);let pieces=0;
    for(let o=0;o===0||o+n<=flux.length;o+=n>>1){const x=flux.slice(o,o+n),N=x.length;if(N<n/2)break;let mean=0;for(const v of x)mean+=v/N;for(let i=0;i<N;i++)x[i]-=mean;
      const cor=k=>{let s=0;for(let i=k;i<N;i++)s+=x[i]*x[i-k];return s/(N-k)},all=cor(0);if(all<25/rate/rate)continue;pieces++;for(let k=0;k<sums.length&&k<N;k++)sums[k]+=cor(k)/all}
    if(!pieces)return 0;const at=k=>{const i=Math.floor(k);return(sums[i]+(sums[i+1]-sums[i])*(k-i))/pieces};let best=-1/0,beat=0,sure=0;
    for(let t=60;t<=200;t*=1.01){const b=60*rate/t,l=Math.log2(t/120),fit=at(b/2)+2*at(b)+1.9*at(2*b)+1.7*at(3*b)+1.7*at(4*b),s=fit+1.1*l-3*l*l;if(s>best){best=s;beat=b;sure=fit/8.3}}
    if(sure<.06)return 0;
    /* four beats on, the place of the peak is known four times as well */
    const from=Math.round(4*beat*.98);let g=from;for(let k=from;k<=4*beat*1.02;k++)if(sums[k]>sums[g])g=k;const p=sums[g-1],q=sums[g+1],d=p-2*sums[g]+q;return 60*rate*4/(g+(d<0?Math.max(-1,Math.min(1,(p-q)/2/d)):0))};

  /* ---- the levels worth showing ---- follows the quiet and loud ends of the music, slowly */
  const range=(low=.25)=>{const n=new Float32Array(152);let ready=false;const at=(all,p)=>{let s=0;for(let i=0;i<152;i++)if((s+=n[i])>=all*p)return i-140;return 12},to=(v,step)=>max(-step,min(step,v));
    const R={floor:-100,ceiling:-10,reset(){n.fill(0);ready=false},observe(db,decay){for(let i=0;i<152;i++)n[i]*=decay;for(let i=0;i<db.length;i++)n[max(0,min(151,Math.trunc(db[i]+140)))]++},
      update(dt){let all=0;for(const v of n)all+=v;if(all<=0)return;let lo=at(all,low),hi=max(-55,at(all,.999)+3);if(hi-lo>90)lo=hi-90;if(hi-lo<35){const m=(hi+lo)/2;lo=m-17.5;hi=m+17.5}
        if(!ready){R.floor=lo;R.ceiling=hi;ready=true}else{R.floor+=to(lo-R.floor,9*dt);R.ceiling+=to(hi-R.ceiling,9*dt)}}};return R};

  /* the nearest note, and how many hundredths of a semitone away */
  const NAMES=['C','C#','D','D#','E','F','F#','G','G#','A','A#','B'],note=f=>{if(!(f>0))return null;const m=69+12*Math.log2(f/440),n=Math.round(m);return[NAMES[(n%12+12)%12]+(Math.trunc(n/12)-1),(m-n)*100]};

  /* ---- colours ---- stops of place in hundredths, red, green, blue */
  const STOPS={
    Turbo:'0,48,18,59 5,60,45,124 10,66,72,174 15,68,98,211 20,66,124,236 25,58,149,250 30,44,173,250 35,30,193,235 40,26,209,210 45,37,221,180 50,62,231,148 55,96,238,116 60,133,243,88 65,169,246,66 70,202,243,53 75,227,232,50 80,246,213,49 85,253,186,45 90,251,153,38 95,226,84,17 100,122,4,3',
    Magma:'0,0,0,4 6,8,6,30 13,20,14,54 19,35,18,81 25,55,17,108 31,76,17,122 38,97,25,127 44,118,33,129 50,139,41,129 56,161,48,126 63,183,56,120 69,205,65,111 75,225,79,98 81,241,101,86 88,251,132,86 94,254,176,120 97,253,205,148 100,252,253,191',
    Inferno:'0,0,0,4 6,10,7,35 13,24,11,63 19,42,11,91 25,62,9,113 31,81,15,124 38,100,24,128 44,120,32,128 50,140,41,124 56,160,50,117 63,180,60,107 69,199,72,94 75,216,87,78 81,231,105,59 88,243,128,37 94,249,193,31 97,251,225,86 100,252,255,164',
    Viridis:'0,68,1,84 6,72,21,103 13,72,40,120 19,69,55,129 25,64,70,136 31,57,85,140 38,51,99,141 44,45,112,142 50,40,125,142 56,35,138,141 63,31,150,139 69,32,163,134 75,41,175,127 81,60,187,117 88,109,205,89 94,170,220,50 100,253,231,37',
    NostalgiaRed:'0,0,0,0 15,32,0,8 30,96,0,16 45,160,8,8 60,216,40,0 72,248,96,0 82,255,160,16 90,255,208,64 96,255,240,160 100,255,255,255',
    Ice:'0,0,0,8 20,8,24,72 40,12,64,140 60,22,120,196 78,70,182,226 90,150,224,240 100,240,253,255',
    Grey:'0,0,0,0 100,255,255,255',
    Plasma:'0,13,8,135 6,43,4,142 13,65,4,146 19,86,1,145 25,106,0,138 31,125,3,128 38,143,13,116 44,159,29,104 50,174,44,93 56,188,60,83 63,201,76,73 69,213,93,63 75,224,111,53 81,234,131,43 88,242,152,33 94,248,176,24 97,251,201,27 100,240,249,33',
    Cividis:'0,0,34,78 6,0,42,92 13,0,51,104 19,22,60,106 25,44,69,105 31,60,78,105 38,74,87,106 44,86,96,108 50,98,105,111 56,110,114,114 63,122,123,117 69,135,133,116 75,148,143,113 81,162,154,108 88,177,165,100 94,193,177,90 97,210,190,77 100,253,231,55',
    Twilight:'0,18,12,32 10,36,32,76 20,52,62,118 30,72,98,150 40,114,138,172 50,176,176,184 60,198,152,150 70,196,114,110 80,172,74,82 90,118,42,66 100,42,16,38',
    Ocean:'0,0,6,12 18,0,34,52 36,0,68,88 54,0,110,118 70,16,156,148 83,88,200,186 93,168,228,222 100,236,252,252',
    Phosphor:'0,0,4,0 20,0,32,8 40,0,72,16 60,16,128,28 76,64,184,48 88,138,226,96 96,204,246,168 100,244,255,232',
    Ember:'0,4,0,0 16,40,4,4 32,88,10,6 48,140,26,8 62,190,52,8 74,226,92,12 84,245,140,28 92,252,190,74 97,254,226,150 100,255,248,230'};
  const even=v=>{const f=floor(v),d=v-f;return d>.5||d===.5&&f%2?f+1:f}; // halves go to the even number
  const lut=name=>{const s=(STOPS[name]||STOPS.Turbo).split(' ').map(x=>x.split(',').map(Number)),out=new Uint8Array(1024);let k=0;for(let i=0;i<256;i++){const t=i/255;while(k<s.length-2&&t>s[k+1][0]/100)k++;const[p,...a]=s[k],[q,...b]=s[k+1],f=max(0,min(1,(t-p/100)/(q/100-p/100)));for(let j=0;j<3;j++)out[4*i+j]=even(a[j]+(b[j]-a[j])*f);out[4*i+3]=255}return out};
  return{FLOOR,dB,fft,map,tilt,spectrum,loudness,features,tempo,range,note,lut,PALETTES:Object.keys(STOPS)}}
const DSP=HD.dsp=ANALYSIS();
/* a worker that has the analysis as DSP, and runs body */
const makeWorker=body=>{const u=URL.createObjectURL(new Blob(['const DSP=('+ANALYSIS+')();('+body+')()'],{type:'text/javascript'})),w=new Worker(u);w.done=()=>{w.terminate();URL.revokeObjectURL(u)};return w};

