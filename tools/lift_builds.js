// no build may be worse than the one for other rolls with its rolls set to these: then that one is the answer. node tools/lift_builds.js [write], after make_builds.js
const fs=require('fs'),A=__dirname+'/../app/',Calc=require(A+'calc.js'),G=Calc.load(JSON.parse(fs.readFileSync(A+'data.json','utf8'))),L=JSON.parse(fs.readFileSync(A+'builds.json','utf8'));
const goals={nuke:'nuke',tank:'ehp',balance:'balance',balance_play:'balance',gs:'gear_score'},v=(i,o,k)=>Calc.evaluate(G,i,o)[k];let n=0;
for(const k of Object.keys(L).filter(k=>!/_(avg|high)$/.test(k)))for(const [end,far,froms] of [['',1,['_high','_avg']],['_high',.75,['','_avg']],['_avg',.5,['','_high']]])L[k+end].forEach((r,at)=>{const key=goals[k]||'total_dps';
 for(const f of froms){const m=L[k+f].find(x=>x.type===r.type);if(JSON.stringify(m.items).includes('reverberation'))continue;const items=Calc.itemsAt(G,m.items,far),a=v(items,m.o,key),b=v(L[k+end][at].items,L[k+end][at].o,key);
  if(a>b*1.00001){n++;console.log(k+end,r.type,Math.round(b),'->',Math.round(a),(100*(a/b-1)).toFixed(2)+'%','from',f||'max');L[k+end][at]={...m,items}}}});
for(const k in L){const key=goals[k.replace(/_(avg|high)$/,'')]||'total_dps';L[k].sort((x,y)=>v(y.items,y.o,key)-v(x.items,x.o,key))}
console.log(n,'better');if(process.argv[2]==='write')fs.writeFileSync(A+'builds.json',JSON.stringify(L));
