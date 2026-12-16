function makeEngine(D){
const MERGE=D.merge||{1000085:{1000008:2},1000084:{1000009:2},1000079:{1000008:1,1000009:1},1000102:{1000011:2}};
const THM=D.thm||{17:{1000031:1}};
const BLD={},ITM={},PET={},EQ={};
for(const b of D.bld)BLD[b.id]=b;for(const i of D.items)ITM[i.id]=i;for(const p of D.pets)PET[p.id]=p;for(const e of D.eq)EQ[e.id]=e;
const GID={};for(const k in D.gate)GID[D.gate[k]]=k;
const TH_ID=1000001;
const capR=(rth,th)=>{let m=0;rth.forEach((t,i)=>{if(t<=th)m=i+1});return m};
const allowed=(id,th)=>(D.allow[th]||{})[id]||0;
const wallMax=th=>capR(D.wall.rth,th);

function consumed(S,id){
 let c=0;
 for(const m in MERGE)if(MERGE[m][id])c+=MERGE[m][id]*((S.bl[m]||[]).length);
 for(const t in THM)if(+t<=S.th&&THM[t][id])c+=THM[t][id];
 return c;
}
function missing(S,id){return Math.max(0,allowed(id,S.th)-(S.bl[id]||[]).length-consumed(S,id))}
function gateLv(S,k){const a=S.bl[D.gate[k]]||[];return a.length?Math.max(...a):0}
function builders(S){return(S.bl[D.bhut]||[]).length+((S.bl[D.bob]||[]).length?1:0)}

function preset(th){
 const S={v:2,th,bl:{},lv:{},pets:{},eq:{},help:{},wall:{},run:{},thw:D.thw[th]?1:0,ts:0};
 for(const b of D.bld){if(b.id===TH_ID)continue;const n=allowed(b.id,th);if(!n)continue;const L=capR(b.rth,th-1);S.bl[b.id]=Array(n).fill(L)}
 for(const id in MERGE)delete S.bl[id];
 const wn=allowed(D.wall.id,th);if(wn)S.wall[capR(D.wall.rth,th-1)||1]=wn;
 for(const it of D.items){if(it.uth>th-1)continue;S.lv[it.id]=Math.max(1,capR(it.rth,th-1))}
 for(const p of D.pets){if(p.rth[0]>th-1)continue;S.pets[p.id]=Math.max(1,capR(p.rth,th-1))}
 for(const e of D.eq){if(e.ep||e.rth[0]>th-1)continue;S.eq[e.id]=Math.max(1,capR(e.rth,th-1))}
 for(const h in D.help)if(th>=10)S.help[h]=2;
 S.nb=builders(S);
 return S;
}

function importExport(txt){
 let v;try{v=JSON.parse(String(txt).trim())}catch(e){return{err:"Bu metin okunamadı. Oyundan kopyaladığın metnin tamamını yapıştır."}}
 if(!v||!Array.isArray(v.buildings))return{err:"Bu bir köy verisi gibi görünmüyor."};
 const thE=v.buildings.find(b=>b.data===TH_ID);
 if(!thE)return{err:"Belediye Binası bulunamadı."};
 const th=thE.lvl;if(th>D.th)return{err:`KB${th} bu sürümün verisinde yok (en fazla KB${D.th}).`};
 const ts=+v.timestamp||Math.floor(Date.now()/1000);
 const S={v:2,th,bl:{},lv:{},pets:{},eq:{},help:{},wall:{},run:{},thw:thE.weapon||(D.thw[th]?1:0),ts};
 const unk=new Set();
 for(const e of v.buildings){
  if(e.data===TH_ID)continue;
  if(e.data===D.wall.id){S.wall[e.lvl]=(S.wall[e.lvl]||0)+(e.cnt||1);continue}
  if(!BLD[e.data]){if(e.lvl!==undefined&&![1000093,1000097,D.bob].includes(e.data))unk.add(e.data);continue}
  const a=S.bl[e.data]||(S.bl[e.data]=[]);
  const n=e.cnt||1;
  for(let i=0;i<n;i++){if(e.timer&&i===0)S.run["b"+e.data+":"+a.length]=ts+e.timer;a.push(e.lvl||0)}
 }
 if(v.buildings.some(b=>b.data===D.bob))S.bl[D.bob]=[1];
 for(const k of["heroes","units","siege_machines","spells"])for(const e of v[k]||[]){
  if(!ITM[e.data]){unk.add(e.data);continue}
  S.lv[e.data]=e.lvl||0;if(e.timer)S.run["i"+e.data]=ts+e.timer;
 }
 for(const e of v.pets||[]){if(!PET[e.data]){unk.add(e.data);continue}S.pets[e.data]=e.lvl||0;if(e.timer)S.run["p"+e.data]=ts+e.timer}
 for(const e of v.equipment||[]){if(!EQ[e.data]){unk.add(e.data);continue}S.eq[e.data]=e.lvl||0}
 for(const e of v.helpers||[])if(D.help[e.data])S.help[e.data]=e.lvl||0;
 S.nb=builders(S);
 return{S,unk:[...unk]};
}

const ORDER={war:["gate","hero","off","def","res"],def:["gate","def","hero","off","res"],farm:["gate","res","hero","off","def"],fast:["gate"]};

function plan(S,o){
 const now=o.now||Date.now()/1000,th=S.th,B=Math.max(1,o.nb||S.nb||1);
 const hm=id=>{const h=D.help[id];const l=S.help[id]||0;return h&&l?(h.m[l-1]||0):0};
 const appH=hm(93000000),labH=hm(93000001);
 const fB0=1-(o.discB||0)/100,fB=fB0*(o.appKey?1:(23*B)/(23*B+appH)),fBa=fB0*23/(23+appH),fL=(1-(o.discL||0)/100)*23/(23+labH);
 const rem=k=>{const r=S.run[k];return r?Math.max(0,r-now):null};
 const fk=k=>o.appKey===k?fBa:fB,sk=(k,to)=>o.skip&&o.skip.k===k&&o.skip.to===to?0:1;
 const chains=[];
 const pendingUnlock={};
 // lab items + heroes
 for(const it of D.items){
  if(it.uth>th)continue;
  const hero=it.c==="hero",cur=S.lv[it.id]||0,m=capR(it.rth,th),steps=[];
  if(cur===0){steps.push({to:1,dur:0,cost:0,x:1,req:{g:it.pb,l:it.ub}});pendingUnlock[it.pb]=1}
  for(let L=Math.max(cur,1);L<m;L++){
   const run=L===cur?rem("i"+it.id):null;
   const ck=(hero?"h":"i")+it.id;
   steps.push({to:L+1,cost:run!==null?0:it.cost[L-1],r:it.r,dur:run!==null?run:it.time[L-1]*(hero?fk(ck):fL)*sk(ck,L+1),run:run!==null,req:{g:hero?"hh":"lab",l:it.rq[L]}});
  }
  if(!steps.length&&cur>=m&&rem("i"+it.id)!==null)steps.push({to:cur+1,cost:0,r:it.r,dur:rem("i"+it.id),run:true,ghost:true});
  if(steps.length)chains.push({k:(hero?"h":"i")+it.id,id:it.id,lane:hero?"b":"l",cls:hero?"hero":"lab",n:it.n,src:it,steps,i:0,fav:!!(o.fav||{})[it.id]});
 }
 for(const p of D.pets){
  if(p.rth[0]>th)continue;
  const cur=S.pets[p.id]||0,m=capR(p.rth,th),steps=[];
  if(cur===0){steps.push({to:1,dur:0,cost:0,x:1,req:{g:"ph",l:p.rq[0]}});pendingUnlock.ph=1}
  for(let L=Math.max(cur,1);L<m;L++){
   const run=L===cur?rem("p"+p.id):null;
   steps.push({to:L+1,cost:run!==null?0:p.cost[L-1],r:"d",dur:run!==null?run:p.time[L-1],run:run!==null,req:{g:"ph",l:p.rq[L]}});
  }
  if(!steps.length&&cur>=m&&rem("p"+p.id)!==null)steps.push({to:cur+1,cost:0,r:"d",dur:rem("p"+p.id),run:true,ghost:true});
  if(steps.length)chains.push({k:"p"+p.id,id:p.id,lane:"p",cls:"pet",n:p.n,steps,i:0});
 }
 // buildings
 for(const b of D.bld){
  if(b.id===TH_ID)continue;
  const inst=[...(S.bl[b.id]||[])],nm=missing(S,b.id);
  if(MERGE[b.id]&&!inst.length)continue;
  for(let i=0;i<nm;i++)inst.push(0);
  const m=capR(b.rth,th),gate=GID[b.id];
  inst.forEach((cur,k)=>{
   const steps=[];
   for(let L=cur;L<m;L++){
    const run=L===cur?rem("b"+b.id+":"+k):null;
    const ck="b"+b.id+":"+k;
    steps.push({to:L+1,cost:run!==null?0:b.cost[L],r:b.r,dur:run!==null?run:b.time[L]*fk(ck)*sk(ck,L+1),run:run!==null,nw:L===0});
   }
   const rg=rem("b"+b.id+":"+k);if(!steps.length&&rg!==null)steps.push({to:cur+1,cost:0,r:b.r,dur:rg,run:true,ghost:true});
   if(steps.length)chains.push({k:"b"+b.id+":"+k,id:b.id,lane:"b",cls:gate?"gate":(b.c==="util"?"def":b.c),gate,n:b.n+(inst.length>1?" #"+(k+1):""),steps,i:0});
  });
 }
 const W=D.thw[th];
 if(W){const w=Math.max(1,S.thw||1),steps=[];for(let L=w;L<W.cost.length;L++)steps.push({to:L+1,cost:W.cost[L],r:W.r,dur:W.time[L]*fB});if(steps.length)chains.push({k:"w",lane:"b",cls:"def",n:W.n,steps,i:0})}
 // gates used for production-building unlocks count as gate class
 for(const c of chains)if(c.gate&&["bar","dbar","ws","sf","dsf","sqb"].includes(c.gate)&&!pendingUnlock[c.gate])c.cls="off";

 const gl={};for(const k in D.gate)gl[k]=gateLv(S,k);
 const remW=c=>{let s=0;for(let j=c.i;j<c.steps.length;j++)s+=c.steps[j].dur;return s};
 const ord=ORDER[o.goal]||ORDER.war;
 const rank=c=>{if(c.cls==="gate")return 0;const i=ord.indexOf(c.cls);return i<0?(o.goal==="fast"?1:ord.length):i};
 const useR=!!o.useRes,inc=o.inc||{g:0,e:0,d:0},stock=o.stock||{g:0,e:0,d:0},spent={g:0,e:0,d:0};
 const avail=(r,t)=>useR?stock[r]+inc[r]*t/86400-spent[r]:Infinity;
 const sl=o.sleep&&o.sleep.on?o.sleep:null;
 const minOf=t=>{const d=new Date((now+t)*1000);return d.getHours()*60+d.getMinutes()+d.getSeconds()/60};
 const asleep=t=>{if(!sl)return false;const m=minOf(t),a=sl.a,b=sl.b;return a<b?(m>=a&&m<b):(m>=a||m<b)};
 const wake=t=>{const m=minOf(t);return t+(((sl.b-m)%1440+1440)%1440)*60};

 const bFree=Array(B).fill(0);let lFree=0,pFree=0,labBld=0,phBld=0;
 const jobs=[],running=[],stuck=new Set(),warn=[];
 const labChain=chains.find(c=>c.gate==="lab"),phChain=chains.find(c=>c.gate==="ph");
 const start=(c,t,laneName,idx)=>{
  const s=c.steps[c.i];
  if(!s.run)spent[s.r]+=s.cost;
  const end=t+s.dur;c.busy=true;
  const j={c,s,lane:laneName,idx,start:t,end,n:c.n,to:s.to,cost:s.cost,r:s.r,cls:c.cls,run:!!s.run,nw:!!s.nw,ghost:!!s.ghost};
  jobs.push(j);running.push(j);
  if(c.gate==="lab")labBld=end;if(c.gate==="ph")phBld=end;
  return end;
 };
 // pre-assign running jobs
 for(const c of chains){const s=c.steps[0];if(!s||!s.run)continue;
  if(c.lane==="b"){let bi=bFree.indexOf(Math.min(...bFree));bFree[bi]=start(c,0,"b",bi)}
  else if(c.lane==="l")lFree=Math.max(lFree,start(c,0,"l",0));
  else pFree=Math.max(pFree,start(c,0,"p",0));
 }
 const ready=(c,t)=>{
  if(c.busy||c.i>=c.steps.length||stuck.has(c))return false;
  const s=c.steps[c.i];
  if(s.req&&gl[s.req.g]<s.req.l)return false;
  if(c.gate==="lab"&&(lFree>t))return false;
  if(c.gate==="ph"&&(pFree>t))return false;
  return true;
 };
 const pick=(cands,t,waits)=>{
  if(!cands.length)return null;
  const top=cands[0],ts=top.steps[top.i];
  if(avail(ts.r,t)>=ts.cost)return top;
  const need=ts.cost-avail(ts.r,t);
  if(inc[ts.r]>0)waits.push(t+need/inc[ts.r]*86400+1);else{stuck.add(top);warn.push(top.n);return pick(cands.slice(1),t,waits)}
  for(const c of cands.slice(1)){const s=c.steps[c.i];if(s.r!==ts.r&&avail(s.r,t)>=s.cost)return c}
  return null;
 };
 const holdLab=t=>labChain&&!stuck.has(labChain)&&labChain.i<labChain.steps.length&&!labChain.busy&&chains.some(c=>c.lane==="l"&&!c.busy&&c.i<c.steps.length&&c.steps[c.i].req&&c.steps[c.i].req.g==="lab"&&c.steps[c.i].req.l>gl.lab);
 const holdPh=t=>phChain&&!stuck.has(phChain)&&phChain.i<phChain.steps.length&&!phChain.busy&&chains.some(c=>c.lane==="p"&&!c.busy&&c.i<c.steps.length&&c.steps[c.i].req.l>gl.ph);
 let t=0,guard=0;
 while(guard++<60000){
  running.sort((a,b)=>a.end-b.end);
  while(running.length&&running[0].end<=t+1e-6){const j=running.shift();j.c.busy=false;j.c.i++;if(j.c.gate)gl[j.c.gate]=Math.max(gl[j.c.gate],j.to)}
  let moved=true;while(moved){moved=false;for(const c of chains){if(!c.busy&&c.i<c.steps.length&&c.steps[c.i].x&&gl[c.steps[c.i].req.g]>=c.steps[c.i].req.l){c.i++;moved=true}}}
  const waits=[];
  if(asleep(t)){waits.push(wake(t))}
  else{
   for(let bi=0;bi<B;bi++){
    if(bFree[bi]>t+1e-6)continue;
    const cands=chains.filter(c=>c.lane==="b"&&ready(c,t)).sort((a,b)=>rank(a)-rank(b)||remW(b)-remW(a));
    const c=pick(cands,t,waits);if(!c)break;
    bFree[bi]=start(c,t,"b",bi);
   }
   if(lFree<=t+1e-6&&labBld<=t+1e-6&&!holdLab(t)){
    const cands=chains.filter(c=>c.lane==="l"&&ready(c,t)).sort((a,b)=>(b.fav-a.fav)||remW(b)-remW(a));
    const c=pick(cands,t,waits);if(c)lFree=start(c,t,"l",0);
   }
   if(pFree<=t+1e-6&&phBld<=t+1e-6&&!holdPh(t)){
    const cands=chains.filter(c=>c.lane==="p"&&ready(c,t)).sort((a,b)=>remW(b)-remW(a));
    const c=pick(cands,t,waits);if(c)pFree=start(c,t,"p",0);
   }
  }
  if(running.some(j=>j.end<=t+1e-6))continue;
  const nx=[...running.map(j=>j.end),...waits,...bFree,lFree,pFree,labBld,phBld].filter(x=>x>t+1e-6);
  const left=chains.some(c=>c.i<c.steps.length&&!stuck.has(c));
  if(!nx.length||(!left&&!running.length))break;
  t=Math.min(...nx);
 }
 const unfinished=chains.filter(c=>c.i<c.steps.length).map(c=>c.n);
 const end=jobs.reduce((m,j)=>Math.max(m,j.end),0);
 const busyB=jobs.filter(j=>j.lane==="b").reduce((s,j)=>s+(j.end-j.start),0);
 const tot={g:0,e:0,d:0};for(const j of jobs)if(!j.run)tot[j.r]+=j.cost;
 const laneEnd=l=>jobs.filter(j=>j.lane===l).reduce((m,j)=>Math.max(m,j.end),0);
 const bEnd=jobs.filter(j=>j.lane==="b").reduce((m,j)=>Math.max(m,j.end),0);
 const cw={};for(const j of jobs)if(j.lane==="b")cw[j.c.k]=(cw[j.c.k]||0)+(j.end-j.start);
 let crit=null;for(const c of chains)if(c.lane==="b"&&cw[c.k]&&(!crit||cw[c.k]>crit.d))crit={n:c.n,d:cw[c.k],k:c.k,hero:c.cls==="hero"};
 const le=[];for(let i=0;i<B;i++)le.push(jobs.filter(j=>j.lane==="b"&&j.idx===i).reduce((m,j)=>Math.max(m,j.end),0));
 const full=Math.min(...le),lb=Math.max(busyB/B,crit?crit.d:0);
 return{jobs,end,B,crit,chains,full,lb,wb:busyB/B,util:bEnd?busyB/(B*bEnd):0,tot,stuck:[...new Set(warn)],unfinished,lab:laneEnd("l"),pet:laneEnd("p"),bld:laneEnd("b"),fB,fL,appH,labH};
}

function eqPlan(S,favs){
 const rows=[];
 for(const e of D.eq){
  const cur=S.eq[e.id]||0;if(!cur)continue;
  const m=capR(e.rth,S.th);const need=[0,0,0];
  for(let L=cur;L<m;L++)for(let k=0;k<3;k++)need[k]+=e.o[L-1][k];
  rows.push({e,cur,m,need,fav:!!(favs||{})[e.id]});
 }
 return rows;
}
function wallPlan(S){
 const m=wallMax(S.th);let cost=0,n=0,maxed=0;
 for(const l in S.wall){const c=S.wall[l];n+=c;if(+l>=m){maxed+=c;continue}let s=0;for(let L=+l;L<m;L++)s+=D.wall.cost[L];cost+=s*c}
 return{m,cost,n,maxed};
}
// Koy verisi alindiktan sonra suresi dolan yukseltmeleri tamamlanmis say (seviyeyi bir artir).
function settle(S,now){
 let n=0;
 for(const k of Object.keys(S.run||{})){
  if(S.run[k]>now)continue;
  if(k[0]==="i"){const id=k.slice(1);S.lv[id]=(S.lv[id]||0)+1}
  else if(k[0]==="p"){const id=k.slice(1);S.pets[id]=(S.pets[id]||0)+1}
  else if(k[0]==="b"){const[id,i]=k.slice(1).split(":");const a=S.bl[id];if(a&&a[+i]!==undefined)a[+i]++}
  delete S.run[k];n++;
 }
 return n;
}
return{plan,preset,importExport,settle,eqPlan,wallPlan,capR,allowed,missing,builders,gateLv,BLD,ITM,PET,EQ,MERGE};
}
if(typeof module!=="undefined")module.exports=makeEngine;
