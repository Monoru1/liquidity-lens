function evaluate(p, q) {
  if (!Number.isFinite(q) || q < .01 || q > 10000) throw new RangeError('Enter an amount between 0.01 and 10,000 USDC.');
  const mid=p.quote/p.base, poolFee=q*p.fee, active=q-poolFee;
  const out=p.base*active/(p.quote+active);
  const liquidity=active-out*mid, marketGap=q-out*p.price;
  const feeAndCurve=poolFee+liquidity;
  return {mid,poolFee,out,liquidity,marketGap,feeAndCurve,effective:q/out,impactPct:100*liquidity/q};
}
if(typeof module!=='undefined')module.exports={evaluate};
