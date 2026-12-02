"""Fetch live market data without placing, signing or transmitting trades."""
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
from subprocess import check_output
import json, math, os, re
SOL='So11111111111111111111111111111111111111112'
USDC='EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v'
V4='675kPX9MHTjS2zt1qfr1NYHuzeLXfQM9H24wFSUt1Mp8'
POOL_IDS=('58oQChx4yWmvKdwLLZzBi4ChoCc2fqCUWBkwMihLYQo2','5oAvct85WyF7Sj73VYHbyFJkdRJ28D8m4z4Sxjvzuc6n')
POOL_QUERY=','.join(POOL_IDS)
RAY=f'https://api-v3.raydium.io/pools/info/ids?ids={POOL_QUERY}'
KEY=os.environ.get('COINGECKO_API_KEY')
PLAN=os.environ.get('COINGECKO_API_PLAN','demo')
CG_HOST='https://pro-api.coingecko.com' if PLAN=='pro' else 'https://api.coingecko.com'
CG_KEY_TYPE='x-cg-pro-api-key' if PLAN=='pro' else 'x-cg-demo-api-key'
CG=f'{CG_HOST}/api/v3/onchain/networks/solana/pools/multi/{POOL_QUERY}' if KEY else f'https://api.geckoterminal.com/api/v2/networks/solana/pools/multi/{POOL_QUERY}'
def now():return datetime.now(timezone.utc).isoformat(timespec='seconds')
def fetch(url, secret=None):
 args=['curl','-fsS','--max-time','12','-H','Accept: application/json']
 if secret: args+=['-K','-']
 raw=check_output(args+[url],input=(f'header = "{CG_KEY_TYPE}: {secret}"\n'.encode() if secret else None),timeout=14)
 return json.loads(raw),now()
def coingecko_public():
 endpoint='https://mcp.api.coingecko.com/mcp'
 def rpc(method,params=None,msgid=None,sid=None):
  obj={'jsonrpc':'2.0','method':method}
  if params is not None:obj['params']=params
  if msgid is not None:obj['id']=msgid
  h=['-H','Content-Type: application/json','-H','Accept: application/json, text/event-stream']
  if sid:h+=['-H',f'Mcp-Session-Id: {sid}','-H','MCP-Protocol-Version: 2025-03-26']
  out=check_output(['curl','-ifSs','--max-time','15',*h,'--data-binary','@-',endpoint],input=json.dumps(obj).encode(),timeout=17).decode()
  match=re.search(r'^mcp-session-id:\s*([^\s]+)',out,re.I|re.M)
  payload=next((line[6:] for line in out.splitlines() if line.startswith('data: ')),None)
  return (match.group(1) if match else sid),json.loads(payload) if payload else None
 sid,_=rpc('initialize',{'protocolVersion':'2025-03-26','capabilities':{},'clientInfo':{'name':'liquidity-lens','version':'0.2.0'}},1)
 if not sid:raise ValueError('CoinGecko session missing.')
 rpc('notifications/initialized',sid=sid)
 code='async function run(client) { const result = await client.onchain.networks.pools.multi.getAddresses('+json.dumps(POOL_QUERY)+', {network:"solana"}); return result.data.map(({id, attributes:a, relationships:r})=>({id, attributes:{base_token_price_quote_token:a.base_token_price_quote_token,reserve_in_usd:a.reserve_in_usd,volume_usd:a.volume_usd},relationships:{base_token:r.base_token,quote_token:r.quote_token}}));}'
 _,payload=rpc('tools/call',{'name':'execute','arguments':{'code':code,'intent':'Read two public Solana pool market observations'}},2,sid)
 content=json.loads(payload['result']['content'][0]['text'])
 return {'data':content['result']},now()

def snapshot():
 with ThreadPoolExecutor(max_workers=2) as workers:
  ra=workers.submit(fetch,RAY); cg=workers.submit(fetch,CG,KEY) if KEY else workers.submit(coingecko_public)
  a,ray_at=ra.result(); b,cg_at=cg.result()
  if not a.get('success') or not isinstance(b.get('data'),list): raise ValueError('Upstream returned no usable pools.')
  pools=[]
  for i,pid in enumerate(POOL_IDS):
   p=next(x for x in a['data'] if x['id']==pid); g=next(x for x in b['data'] if x['id']=='solana_'+pid); m=g['attributes']
   if (p['programId'],p['mintA']['address'],p['mintB']['address'])!=(V4,SOL,USDC): raise ValueError('Pool method or token pair changed.')
   if (g['relationships']['base_token']['data']['id'],g['relationships']['quote_token']['data']['id'])!=('solana_'+SOL,'solana_'+USDC): raise ValueError('Reference token pair changed.')
   vals={k:float(v) for k,v in dict(base=p['mintAmountA'],quote=p['mintAmountB'],fee=p['feeRate'],price=m['base_token_price_quote_token'],tvl=m['reserve_in_usd'],volume=m['volume_usd']['h24']).items()}
   if not all(map(math.isfinite,vals.values())) or min(vals[k] for k in ['base','quote','price','tvl'])<=0 or not 0<=vals['fee']<.1: raise ValueError('Non-physical reserves, rate or price.')
   pools.append(dict(id=pid,name=('Deep pool','Thin pool')[i],gecko=f'https://www.geckoterminal.com/solana/pools/{pid}',raydium=f'https://raydium.io/liquidity-pools/?pool={pid}',**vals))
  return dict(captured=max(ray_at,cg_at),sources={'market':{'name':'CoinGecko On-Chain API' if KEY else 'CoinGecko On-Chain API (public MCP)','url':'https://mcp.api.coingecko.com/' if not KEY else 'https://docs.coingecko.com/','fetched_at':cg_at},'reserves':{'name':'Raydium public API','url':RAY,'fetched_at':ray_at}},pool=pools)
if __name__=='__main__': print(json.dumps(snapshot(),indent=2,allow_nan=False))
