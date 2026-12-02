const ids=['58oQChx4yWmvKdwLLZzBi4ChoCc2fqCUWBkwMihLYQo2','5oAvct85WyF7Sj73VYHbyFJkdRJ28D8m4z4Sxjvzuc6n'];
const sol='So11111111111111111111111111111111111111112',usdc='EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v';
const v4='675kPX9MHTjS2zt1qfr1NYHuzeLXfQM9H24wFSUt1Mp8';
const ray='https://api-v3.raydium.io/pools/info/ids?ids='+ids.join(',');
const mcp='https://mcp.api.coingecko.com/mcp';
const timeout=()=>AbortSignal.timeout(14000);
const date=()=>new Date().toISOString();
async function market(){
 let session;
 async function rpc(method,params,id){
  const res=await fetch(mcp,{method:'POST',signal:timeout(),headers:{'Content-Type':'application/json','Accept':'application/json, text/event-stream',...(session?{'Mcp-Session-Id':session,'MCP-Protocol-Version':'2025-03-26'}:{})},body:JSON.stringify({jsonrpc:'2.0',method,...(params?{params}:{}),...(id?{id}:{})})});
  if(!res.ok)throw Error('CoinGecko HTTP '+res.status);
  session=res.headers.get('mcp-session-id')||session;
  if(!id)return null;
  let t=await res.text();
  if(!/json/i.test(res.headers.get('content-type')||''))t=t.split('\n').find(l=>l.startsWith('data: '))?.slice(6)||'{}';
  const d=JSON.parse(t);
  if(d.error)throw Error('CoinGecko RPC error');
  return d.result;
 }
 await rpc('initialize',{protocolVersion:'2025-03-26',capabilities:{},clientInfo:{name:'liquidity-lens',version:'0.2.0'}},1);
 if(!session)throw Error('CoinGecko session missing');
 await rpc('notifications/initialized');
 const code='async function run(client) { const result = await client.onchain.networks.pools.multi.getAddresses('+JSON.stringify(ids.join(','))+', {network:"solana"}); return result.data.map(({id, attributes:a, relationships:r})=>({id, attributes:{base_token_price_quote_token:a.base_token_price_quote_token,reserve_in_usd:a.reserve_in_usd,volume_usd:a.volume_usd},relationships:{base_token:r.base_token,quote_token:r.quote_token}}));}';
 const out=await rpc('tools/call',{name:'execute',arguments:{code,intent:'Read two public Solana pool market observations'}},2);
 const rows=JSON.parse(out.content[0].text).result;
 return [rows,date()];
}
async function depth(){
 const r=await fetch(ray,{signal:timeout(),headers:{Accept:'application/json'}});
 if(!r.ok)throw Error('Raydium HTTP '+r.status);
 const a=await r.json();if(!a.success)throw Error('No Raydium liquidity');return [a.data,date()];
}
let cached, pending;
async function snapshot(){
 const age=cached?(Date.now()-cached.received)/1000:Infinity;
 if(age<20)return {...cached.snapshot,cache_age_seconds:+age.toFixed(1)};
 if(!pending) pending=(async()=>{
  const [[r,rt],[m,mt]]=await Promise.all([depth(),market()]);
  const pool=ids.map((id,i)=>{
   const a=r.find(x=>x.id===id),b=m.find(x=>x.id==='solana_'+id);
   if(a?.programId!==v4||a.mintA.address!==sol||a.mintB.address!==usdc||b?.relationships.base_token.data.id!=='solana_'+sol||b.relationships.quote_token.data.id!=='solana_'+usdc)throw Error('Pool identity mismatch');
   const p={id,name:i?'Thin pool':'Deep pool',gecko:'https://www.geckoterminal.com/solana/pools/'+id,base:+a.mintAmountA,quote:+a.mintAmountB,fee:+a.feeRate,price:+b.attributes.base_token_price_quote_token,tvl:+b.attributes.reserve_in_usd,volume:+b.attributes.volume_usd.h24};
   if(![p.base,p.quote,p.fee,p.price,p.tvl,p.volume].every(Number.isFinite)||Math.min(p.base,p.quote,p.price,p.tvl)<=0||p.fee<0||p.fee>=.1)throw Error('Invalid pool values');
   return p;
  });
  const s={captured:rt>mt?rt:mt,pool,sources:{market:{name:'CoinGecko On-Chain API (public MCP)',url:'https://mcp.api.coingecko.com/',fetched_at:mt},reserves:{name:'Raydium public API',url:ray,fetched_at:rt}}};
  cached={received:Date.now(),snapshot:s};
  return {...s,cache_age_seconds:0};
 })().finally(()=>{pending=null;});
 return await pending;
}
const headers = {
 "Cache-Control":"no-store",
 "Netlify-CDN-Cache-Control":"no-store",
 "X-Content-Type-Options":"nosniff"
};

export default async function handle(request) {
 if (request.method !== "GET") return Response.json({error:"Method not allowed."}, {
   status:405, headers:{...headers, Allow:"GET"}
 });
 try {
   return Response.json(await snapshot(), {headers});
 } catch {
   return Response.json({error:"Upstream data unavailable. No old value passed off as fresh."}, {status:503,headers});
 }
}
