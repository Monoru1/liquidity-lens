import http from 'node:http';
import fs from 'node:fs/promises';
import handle from '../netlify/functions/snapshot.mjs';

const html = await fs.readFile(new URL('../public/index.html', import.meta.url));
const port = Number(process.env.PORT ?? 8789);
http.createServer(async (req,res)=>{
 const url=new URL(req.url,'http://127.0.0.1:'+port);
 if (url.pathname==='/api/snapshot'){
  const output=await handle(new Request(url,{method:req.method}));
  res.writeHead(output.status,Object.fromEntries(output.headers));
  return res.end(Buffer.from(await output.arrayBuffer()));
 }
 if(url.pathname==='/'){
  res.writeHead(200,{'Content-Type':'text/html; charset=utf-8'});
  return res.end(html);
 }
 res.writeHead(404).end();
}).listen(port,'127.0.0.1',()=>console.log('Listening on http://127.0.0.1:'+port));
