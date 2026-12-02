from pathlib import Path
src=Path('index.html').read_text()
s=src.replace('Same sticker price.<br>Different execution.','Your price is not your fill.').replace('Compare two real SOL/USDC markets. No wallet, no order, no transaction.','See how much a thin market can cost before you place an order. Two real SOL/USDC pools. No wallet needed.')
s=s.replace('</style>', '''
.answer{margin:12px 0 15px;padding:13px 15px;border-left:3px solid var(--green);border-radius:0 10px 10px 0;background:#1a2a27;color:var(--cream)}
.answer strong{color:var(--green)} .curve{margin-top:14px;padding:15px 18px;background:var(--panel);border:1px solid var(--line);border-radius:14px}
.curve h2{margin:0;font-size:19px}.chart{width:100%;height:auto;max-height:210px;display:block;margin:7px 0 4px;overflow:visible}.chart text{fill:var(--dim);font:13px system-ui}.legend{display:flex;flex-wrap:wrap;gap:12px;font-size:13px;color:var(--dim)}.legend .deep{color:var(--green)}.legend .thin{color:var(--gold)}.proof{margin:8px 0 0;font-size:13px}.proof strong{color:var(--cream)}
@media(max-width:690px){.curve{padding:10px}.chart text{font-size:17px}.toolbar{margin-top:14px}.answer{font-size:14px}}
</style>''')
s=s.replace('<div class="grid"','<p id="answer" class="answer" aria-live="polite"></p><div class="grid"')
s=s.replace('<div class="footer">','''<section class="curve" aria-labelledby="curve-title"><h2 id="curve-title">When does depth start to matter?</h2><p>Curve cost as a share of the input. Same model, different reserves.</p><div id="chart"></div><div class="legend"><span class="deep">● Deep pool</span><span class="thin">● Thin pool</span><span>Vertical marker: selected amount</span></div><p class="proof" id="threshold"></p></section><div class="footer">''')
s=s.replace('<script src="engine.js"></script>','<script src="engine.js"></script><script src="comparison.js"></script>')
s=s.replace('const results=SNAPSHOT.pool.map(p=>[p,evaluate(p,q)]);','''const comp=comparison(SNAPSHOT.pool,q);
 const results=SNAPSHOT.pool.map((p,i)=>[p,comp.rows[i]]);
 document.querySelector('#answer').innerHTML='For the same <strong>'+num(q)+' USDC</strong>, the thin pool returns <strong>'+num(comp.extraSol,4)+' fewer SOL</strong> ('+num(comp.outputShortfallPct,2)+'% less output).';
 drawChart(q);''')
s=s.replace("document.querySelector('#err').textContent=e.message;grid.replaceChildren();","document.querySelector('#err').textContent=e.message;grid.replaceChildren();document.querySelector('#answer').textContent='Enter a valid amount to compare estimated outputs.';document.querySelector('#chart').replaceChildren();")
helper='''
function drawChart(amount){
 const lo=.01,hi=10000,w=930,h=205,l=66,r=38,t=14,b=34;
 const x=a=>l+(Math.log10(Math.max(lo,a))-Math.log10(lo))/(Math.log10(hi)-Math.log10(lo))*(w-l-r);
 const y=p=>h-b-p/100*(h-t-b);
 const vals=Array.from({length:121},(_,i)=>10**(-2+i/20));
 const path=(p)=>vals.map((a,i)=>(i?'L':'M')+x(a).toFixed(2)+' '+y(evaluate(p,Math.min(hi,a)).impactPct).toFixed(2)).join(' ');
 const grid=[0,25,50,75,100].map(v=>'<path d="M'+l+' '+y(v)+'H'+(w-r)+'" stroke="#354845"/><text x="'+(l-9)+'" y="'+(y(v)+4)+'" text-anchor="end">'+v+'%</text>').join('');
 const ticks=[.01,1,100,1000,10000].map(v=>'<text x="'+x(v)+'" y="'+(h-10)+'" text-anchor="middle">'+v.toLocaleString('en-US')+'</text>').join('');
 const colors=['#bdf1a9','#ffba8f'];
 document.querySelector('#chart').innerHTML='<svg class="chart" role="img" aria-label="Curve cost by swap size, from 0.01 to 10,000 USDC on a log scale" viewBox="0 0 '+w+' '+h+'">'+grid+ticks+'<path d="M'+x(amount)+' '+t+'V'+(h-b)+'" stroke="#f3f5e8" stroke-dasharray="4 5"/>'+SNAPSHOT.pool.map((p,i)=>'<path d="'+path(p)+'" stroke="'+colors[i]+'" stroke-width="3" fill="none"/><circle cx="'+x(amount)+'" cy="'+y(evaluate(p,amount).impactPct)+'" r="5" fill="'+colors[i]+'"/>').join('')+'</svg>';
 const cut=maxForImpact(SNAPSHOT.pool[1],1), deep=maxForImpact(SNAPSHOT.pool[0],1);
 document.querySelector('#threshold').innerHTML='<strong>1% curve-cost threshold:</strong> '+num(cut)+' USDC in the thin pool; '+(deep>10000?'beyond the 10,000 USDC demo range in the deep pool.':num(deep)+' USDC in the deep pool.');
}
'''
s=s.replace("document.querySelector('#date').textContent",helper+"\ndocument.querySelector('#date').textContent")
s=s.replace('No network fees, rounding, routing, order-book interactions or prediction of price moves are included.','No network fees, rounding, routing, order-book interactions or prediction of price moves are included. The chart uses a logarithmic input scale. The displayed curve-cost share is not slippage tolerance or the pool’s post-trade spot price change.')
s=s.replace('<small>READ-ONLY&nbsp; / &nbsp;SOLANA</small>','<small id="freshness">SAVED SNAPSHOT</small>')
s=s.replace('<span id="err" role="status"></span>','<button id="refresh" type="button" hidden>Refresh market data</button><span id="err" role="status"></span>')
s=s.replace('<p id="date"></p>','<p id="date"></p><p id="refresh-status" role="status"></p><div id="provenance"></div>')
s=s.replace("document.querySelector('#date').textContent='Data snapshot • '+new Date(SNAPSHOT.captured).toISOString().replace('T',' ').slice(0,16)+' UTC • Raydium AMM v4';",'''function sourcePanel(){
 const t=new Date(SNAPSHOT.captured).toISOString().replace('T',' ').slice(0,19);
 document.querySelector('#date').textContent='Fetched '+t+' UTC · Raydium AMM v4';
 const box=document.querySelector('#provenance');box.replaceChildren();
 for(const x of Object.values(SNAPSHOT.sources??{})){
  const a=document.createElement('a');a.textContent=x.name+' • '+x.fetched_at.slice(11,19)+' UTC';a.href=x.url;a.target='_blank';a.rel='noopener noreferrer';box.append(a,document.createTextNode('  ·  '));
 }
}
sourcePanel();
const refresh=document.querySelector('#refresh');
const fresh=document.querySelector('#freshness'), msg=document.querySelector('#refresh-status');
async function refreshMarkets(){
 refresh.disabled=true;msg.textContent='Fetching both sources…';
 try{
  const resp=await fetch('/api/snapshot',{cache:'no-store'});if(!resp.ok)throw Error('Upstream error');
  const d=await resp.json();if(!Array.isArray(d.pool)||d.pool.length!==2)throw Error('Bad snapshot');
  window.SNAPSHOT=d;fresh.textContent='REFRESHED · READ ONLY';msg.textContent=d.cache_age_seconds>0?'Validated server snapshot · '+d.cache_age_seconds+' s in cache.':'Both public sources refreshed.';
  sourcePanel();render();
 }catch{fresh.textContent='LAST VALID SNAPSHOT'; msg.textContent='Refresh unavailable. Showing the last valid snapshot, not live data.';}
 finally{refresh.disabled=false;}
}
if(location.protocol==='http:'||location.protocol==='https:'){refresh.hidden=false;refresh.addEventListener('click',refreshMarkets);}else{msg.textContent='Offline copy. Run the included server to refresh from both sources.';}
''')
Path('v2-template.html').write_text(s)
for f in ['snapshot.js','engine.js','comparison.js']:
 s=s.replace('<script src="'+f+'"></script>','<script>'+Path(f).read_text()+'</script>')
Path('Liquidity-Lens-v2.html').write_text(s)
