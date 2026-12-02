const assert=require('node:assert/strict');
const {evaluate}=require('./engine.js');
const fs=require('node:fs');let snap=JSON.parse(fs.readFileSync('snapshot.js','utf8').replace(/^window.SNAPSHOT = /,'').replace(/;\s*$/,''));
const close=(a,b)=>assert(Math.abs(a-b)<1e-8);
const simple=evaluate({base:10,quote:100,fee:0,price:10},100);
close(simple.out,5);close(simple.effective,20);close(simple.liquidity,50);
for(const pool of snap.pool)for(const amount of [1,100,1000,10000]){
 const r=evaluate(pool,amount); const net=amount-r.poolFee;
 assert(r.out>0&&r.out<pool.base&&r.liquidity>0);
 close(r.poolFee+r.liquidity,amount-r.out*r.mid);
 close(r.out,(pool.base*net)/(pool.quote+net));
}
assert(evaluate(snap.pool[1],1000).impactPct>evaluate(snap.pool[0],1000).impactPct);
assert.throws(()=>evaluate(snap.pool[0],0));
console.log('10 checks across a known test case and real pool snapshots: fees, depth, output, invalid amounts.');
