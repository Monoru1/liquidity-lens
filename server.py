from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import os,json,time
from pathlib import Path
from threading import Lock
from live_data import snapshot
lock=Lock()
cache=None
cached_at=0
class Handler(BaseHTTPRequestHandler):
 def do_GET(self):
  global cache,cached_at
  route=self.path.split('?')[0]
  if route not in ('/','/api/snapshot','/healthz'):
   self.send_error(404);return
  status=200
  if route=='/':
   body=Path(__file__).with_name('Liquidity-Lens-v2.html').read_bytes();typ='text/html; charset=utf-8'
  else:
   typ='application/json; charset=utf-8'
   if route=='/healthz':data={'ok':True}
   else:
    try:
     with lock:
      age=time.monotonic()-cached_at
      if cache is None or age>=15:
       cache=snapshot();cached_at=time.monotonic();age=0
      data={**cache,'cache_age_seconds':round(age,1)}
    except Exception:
     status=503;data={'error':'A source did not return valid fresh data. Previous values were not silently refreshed.'}
   body=json.dumps(data,allow_nan=False).encode()
  self.send_response(status);self.send_header('Content-Type',typ);self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
if __name__=='__main__':ThreadingHTTPServer((os.environ.get('BIND_ADDRESS','127.0.0.1'),int(os.environ.get('PORT','8765'))),Handler).serve_forever()
