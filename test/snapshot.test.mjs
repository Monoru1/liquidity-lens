import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFile} from 'node:fs/promises';

const poolA='58oQChx4yWmvKdwLLZzBi4ChoCc2fqCUWBkwMihLYQo2';
const poolB='5oAvct85WyF7Sj73VYHbyFJkdRJ28D8m4z4Sxjvzuc6n';
const sol='So11111111111111111111111111111111111111112';
const usdc='EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v';
const program='675kPX9MHTjS2zt1qfr1NYHuzeLXfQM9H24wFSUt1Mp8';
const req=new Request('https://example.netlify.app/api/snapshot');
function fakeUpstream({broken=false,badPool=false}={}) {
 const calls=[];
 const pools=[poolA,poolB].map((id,i)=>({
   id,programId:badPool?'invalid':program,mintA:{address:sol},mintB:{address:usdc},
   mintAmountA:100/(i+1),mintAmountB:7000/(i+1),feeRate:0.0025
 }));
 const market=[poolA,poolB].map(id=>({
  id:'solana_'+id,
  relationships:{base_token:{data:{id:'solana_'+sol}}, quote_token:{data:{id:'solana_'+usdc}}},
  attributes:{base_token_price_quote_token:'70',reserve_in_usd:'14000',volume_usd:{h24:'42'}}
 }));
 function respond(url,opt) {
  calls.push([url,opt]);
  if (new URL(url).hostname==='api-v3.raydium.io') return broken?new Response(null,{status:503}):Response.json({success:true,data:pools});
  assert.equal(new URL(url).hostname,'mcp.api.coingecko.com');
  let rpc=JSON.parse(opt.body);
  if(rpc.method==='initialize')return Response.json({result:{}},{headers:{'mcp-session-id':'test-session'}});
  assert.equal(opt.headers['Mcp-Session-Id'],'test-session');
  if(rpc.method==='notifications/initialized')return new Response(null,{status:202});
  assert.equal(rpc.method,'tools/call');
  assert.match(rpc.params.arguments.code,/client\.onchain\.networks\.pools\.multi\.getAddresses/);
  const event={jsonrpc:'2.0',id:2,result:{content:[{text:JSON.stringify({result:market})}]}};
  return new Response('event: message\ndata: '+JSON.stringify(event)+'\n\n',{headers:{'Content-Type':'text/event-stream'}});
 }
 return [respond,calls];
}
let gen=0;
const fixture=async(t,opts)=>{
 const [respond,calls]=fakeUpstream(opts);
 t.mock.method(globalThis,'fetch',respond);
 const {default: handle}=await import('../netlify/functions/snapshot.mjs?test='+ ++gen);
 return [handle,calls];
};

test('routes only the curated demo to the public site', async()=>{
 const config=await readFile(new URL('../netlify.toml',import.meta.url),'utf8');
 const html=await readFile(new URL('../public/index.html',import.meta.url),'utf8');
 assert.match(config,/publish = "public"/);
 assert.match(config,/from = "\/api\/snapshot"/);
 assert.match(config,/to = "\/\.netlify\/functions\/snapshot"/);
 assert.match(html,/<title>Liquidity Lens<\/title>/);
 assert.match(html,/fetch\('\/api\/snapshot',\{cache:'no-store'\}\)/);
 assert.match(html,/SAVED SNAPSHOT/);
});
test('returns two sourced observations, deduplicates concurrent requests, and uses the short cache',async t=>{
 const [handle,calls]=await fixture(t);
 const [first,concurrent]=await Promise.all([handle(req),handle(req)]);
 assert.equal(first.status,200);
 assert.equal(first.headers.get('Cache-Control'),'no-store');
 assert.equal(first.headers.get('Netlify-CDN-Cache-Control'),'no-store');
 const info=await first.json();
 assert.deepEqual(await concurrent.json(), info);
 assert.deepEqual(info.pool.map(p=>p.id),[poolA,poolB]);
 assert.deepEqual(info.pool.map(p=>p.price),[70,70]);
 assert.equal(info.sources.market.name,'CoinGecko On-Chain API (public MCP)');
 assert.equal(info.sources.reserves.name,'Raydium public API');
 assert.ok(Number.isFinite(Date.parse(info.captured)));
 assert.equal(calls.length,4);
 assert.equal((await (await handle(req)).json()).captured,info.captured);
 assert.equal(calls.length,4);
});
test('POST is not supported or forwarded',async t=>{
 const [handle,calls]=await fixture(t);
 const result=await handle(new Request(req,{method:'POST'}));
 assert.equal(result.status,405);
 assert.equal(result.headers.get('Allow'),'GET');
 assert.equal(calls.length,0);
});
for (const opts of [{broken:true},{badPool:true}]) test('fails closed without serving stale values: '+JSON.stringify(opts),async t=>{
 const [handle]=await fixture(t,opts);
 const result=await handle(req);
 assert.equal(result.status,503);
 assert.deepEqual(Object.keys(await result.json()),['error']);
 assert.equal(result.headers.get('Cache-Control'),'no-store');
});
