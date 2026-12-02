function maxForImpact(pool,pct){
 const r=Number(pct)/100,a=1-pool.fee;
 if(!Number.isFinite(r)||r<=0||r>=a)throw new RangeError('Impact threshold out of range.');
 return r*pool.quote/(a*(a-r));
}
function comparison(pools,spend){const rows=pools.map(p=>evaluate(p,spend));return {rows,extraSol:rows[0].out-rows[1].out,outputShortfallPct:100*(rows[0].out-rows[1].out)/rows[0].out};}
if(typeof module!=='undefined')module.exports={maxForImpact,comparison};
