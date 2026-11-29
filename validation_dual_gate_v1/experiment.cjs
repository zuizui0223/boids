// Dual environmental gates v1; known-truth synthetic study, not fitted biology.
// Frozen before computing scores. Opportunity = attraction to a moving spatial potential
// plus a shared directional field; not a measured intertidal accessibility mask.
// Sensory gate = imposed alignment coefficient, not actual illumination physiology.
// Same random seeds across factorial conditions. Two independently initialized groups
// share the same external field; nearest 3 from independent group supply a ghost.
// B includes focal and all-other mean relative velocity. P is incomplete global proxy;
// E is the exact field (unavailable in most animal records). All panels trained on
// worlds 0..11 and scored on worlds 12..23, equal world weighting.
// Current positions/velocities only; target next velocity. Two components pooled.
// Bootstrap whole simulated worlds; descriptive 3000 draws, not biological CIs.
// Primary gates are the six checks returned below. Report all without rescue.
// Run: node validation_dual_gate_v1/experiment.cjs > result.json
function experiment(){
  // All choices fixed before evaluation. 2D torus, dimensionless synthetic units.
  const N=12,T=360,burn=80,k=3,nworld=24,train=12,D=7;
  const scenarios=[0,.65].flatMap(e=>[0,.08,.35].map(s=>({e,s})));
  const panels={B:[0,1,2],BN:[0,1,2,3],BGhost:[0,1,2,4],BP:[0,1,2,6],BPN:[0,1,2,6,3],BE:[0,1,2,5],BEN:[0,1,2,5,3],BEGhost:[0,1,2,5,4]};
  function rng(seed){let a=seed>>>0;return()=>{a=(a+0x6D2B79F5)>>>0;let t=a;t=Math.imul(t^t>>>15,t|1);t^=t+Math.imul(t^t>>>7,t|61);return ((t^t>>>14)>>>0)/4294967296;};}
  function normal(r){return Math.sqrt(-2*Math.log(Math.max(r(),1e-12)))*Math.cos(2*Math.PI*r());}
  const pi=Math.PI,tw=2*pi,wrap=x=>((x+pi)%tw+tw)%tw-pi;
  function nearest(p,g,i){let a=[];for(let j=0;j<N;j++){if(j===i)continue;let dx=wrap(p[0]-g[j].x),dy=wrap(p[1]-g[j].y);a.push([dx*dx+dy*dy,j]);}a.sort((x,y)=>x[0]-y[0]||x[1]-y[1]);let x=0,y=0;for(let h=0;h<k;h++){x+=g[a[h][1]].vx;y+=g[a[h][1]].vy;}return [x/k,y/k];}
  function init(r){return Array.from({length:N},()=>({x:tw*r()-pi,y:tw*r()-pi,vx:.5*normal(r),vy:.5*normal(r)}));}
  function zero(){return {xx:Array.from({length:D},()=>Array(D).fill(0)),xy:Array(D).fill(0),yy:0,n:0};}
  function add(a,x,y){a.n++;a.yy+=y*y;for(let j=0;j<D;j++){a.xy[j]+=x[j]*y;for(let l=0;l<D;l++)a.xx[j][l]+=x[j]*x[l];}}
  function sum(a,b){a.n+=b.n;a.yy+=b.yy;for(let j=0;j<D;j++){a.xy[j]+=b.xy[j];for(let l=0;l<D;l++)a.xx[j][l]+=b.xx[j][l];}return a;}
  function mean(a){return a.reduce((s,x)=>s+x,0)/a.length;}
  function solve(stats,cols){const m=cols.length;let a=cols.map((j,h)=>[...cols.map((l,z)=>stats.xx[j][l]+(h===z?1e-8:0)),stats.xy[j]]);for(let i=0;i<m;i++){let p=i;for(let j=i+1;j<m;j++)if(Math.abs(a[j][i])>Math.abs(a[p][i]))p=j;[a[i],a[p]]=[a[p],a[i]];let d=a[i][i];if(Math.abs(d)<1e-14)throw Error("singular");for(let j=i;j<=m;j++)a[i][j]/=d;for(let j=0;j<m;j++){if(j===i)continue;let f=a[j][i];for(let z=i;z<=m;z++)a[j][z]-=f*a[i][z];}}return a.map(v=>v[m]);}
  function mse(a,cols,b){let s=a.yy;for(let j=0;j<cols.length;j++){s-=2*b[j]*a.xy[cols[j]];for(let l=0;l<cols.length;l++)s+=b[j]*b[l]*a.xx[cols[j]][cols[l]];}return s/a.n;}
  function field(p,t,phase){const cx=wrap(phase+.019*t),cy=wrap(.7*phase+.013*t),ph=phase+.025*t;const proxy=[.8*Math.cos(ph),.8*Math.sin(ph)];return {F:[Math.sin(cx-p.x)+proxy[0],Math.sin(cy-p.y)+proxy[1]],proxy,cx,cy};}
  function world(w,e,s){const r0=rng(91231+w*727),r1=rng(998321+w*1531),phase=tw*rng(777+w*61)(),rs=[r0,r1];let gs=[init(r0),init(r1)],a=zero(),pol=0,hab=0,occ=0,times=0;
    for(let t=0;t<T;t++){
      const next=[];
      for(let g=0;g<2;g++){
        const v=gs[g],sx=v.reduce((a,p)=>a+p.vx,0),sy=v.reduce((a,p)=>a+p.vy,0),out=[];
        for(let i=0;i<N;i++){
          const p=v[i],f=field(p,t,phase),near=nearest([p.x,p.y],v,i),local=[near[0]-p.vx,near[1]-p.vy],glob=[(sx-p.vx)/(N-1)-p.vx,(sy-p.vy)/(N-1)-p.vy];
          const vx=.55*p.vx+e*f.F[0]+s*local[0]+.5*normal(rs[g]),vy=.55*p.vy+e*f.F[1]+s*local[1]+.5*normal(rs[g]);
          if(g===0&&t>=burn){const ghost=nearest([p.x,p.y],gs[1],-1);add(a,[1,p.vx,glob[0],local[0],ghost[0]-p.vx,f.F[0],f.proxy[0]],vx);add(a,[1,p.vy,glob[1],local[1],ghost[1]-p.vy,f.F[1],f.proxy[1]],vy);let h=(Math.cos(f.cx-p.x)+Math.cos(f.cy-p.y))/2;hab+=h;occ+=h>.5?1:0;}
          out.push({x:wrap(p.x+.16*vx),y:wrap(p.y+.16*vy),vx,vy});
        }
        next.push(out);
      }
      if(t>=burn){let ux=0,uy=0;for(const p of gs[0]){let n=Math.hypot(p.vx,p.vy);if(n>0){ux+=p.vx/n;uy+=p.vy/n;}}pol+=Math.hypot(ux,uy)/N;times++;}
      gs=next;
    }
    if(a.n!==2*N*(T-burn))throw Error("rows");return {a,pol:pol/times,hab:hab/(times*N),occ:occ/(times*N)};
  }
  function stat(xs,seed=20261129){let r=rng(seed),b=[];for(let j=0;j<3000;j++){let a=0;for(let i=0;i<xs.length;i++)a+=xs[Math.floor(r()*xs.length)];b.push(a/xs.length);}b.sort((a,b)=>a-b);return {mean:mean(xs),lo:b[75],hi:b[2924],positive:xs.filter(x=>x>0).length,n:xs.length};}
  const out=[];
  for(const {e,s} of scenarios){
    const worlds=Array.from({length:nworld},(_,w)=>world(w,e,s)),fit=worlds.slice(0,train).reduce((a,w)=>sum(a,w.a),zero());
    let co={};for(const [name,c] of Object.entries(panels))co[name]=solve(fit,c);
    const test=worlds.slice(train).map((w,i)=>{let loss={};for(const [name,c] of Object.entries(panels))loss[name]=mse(w.a,c,co[name]);return {world:i+train,pol:w.pol,hab:w.hab,occ:w.occ,loss};});
    const stats={};for(const [name,func] of Object.entries({raw:t=>t.loss.B-t.loss.BN,rawRealVsGhost:t=>t.loss.BGhost-t.loss.BN,proxy:t=>t.loss.BP-t.loss.BPN,oracle:t=>t.loss.BE-t.loss.BEN,oracleRealVsGhost:t=>t.loss.BEGhost-t.loss.BEN,environment:t=>t.loss.B-t.loss.BE,pol:t=>t.pol,hab:t=>t.hab,occ:t=>t.occ}))stats[name]=stat(test.map(func));
    const ehat=co.BEN[3],shat=co.BEN[4];
    if(!Number.isFinite(ehat)||!Number.isFinite(shat))throw Error("nonfinite");
    out.push({e,s,ehat,shat,stats,co,test});
  }
  const find=(e,s)=>out.find(z=>z.e===e&&z.s===s);
  const envOnly=find(.65,0),socialOnly=find(0,.35);
  const checks={raw_false_positive:envOnly.stats.raw.lo>0,oracle_false_positive_removed:Math.abs(envOnly.stats.oracle.mean)<.0005&&Math.abs(envOnly.shat)<.03,oracle_social_positive:out.filter(z=>z.s>0).every(z=>z.stats.oracle.lo>0),coefficient_recovery:out.every(z=>Math.abs(z.ehat-z.e)<.03&&Math.abs(z.shat-z.s)<.03),opportunity_concentration:envOnly.stats.hab.mean>find(0,0).stats.hab.mean+.2,social_only_concentration_small:Math.abs(socialOnly.stats.hab.mean-find(0,0).stats.hab.mean)<.1};
  return {design:{N,T,burn,k,nworld,train,scenarios,panels,units:"dimensionless scalar velocity-component MSE; 12 paired heldout simulated worlds; no animals"},out,checks};
}
console.log(JSON.stringify(experiment(),null,2));
