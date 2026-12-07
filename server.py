import http.server,json,subprocess,tempfile,pathlib,os,threading
import storage
ROOT=pathlib.Path(__file__).parent
PORT=8766
LOCK=threading.Lock()
SCHEMA={'type':'object','properties':{'summary':{'type':'string'},'tasks':{'type':'array','items':{'type':'string'}},'insights':{'type':'array','items':{'type':'string'}},'questions':{'type':'array','items':{'type':'string'}}},'required':['summary','tasks','insights','questions'],'additionalProperties':False}
class Handler(http.server.BaseHTTPRequestHandler):
 def log_message(self,*args): pass
 def send(self,status,data):
  b=json.dumps(data,ensure_ascii=False).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(b)
 def do_GET(self):
  if self.headers.get('Host')!=f'127.0.0.1:{PORT}':return self.send(403,{'error':'Host denied'})
  if self.path=='/':
   self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.end_headers();self.wfile.write((ROOT/'index.html').read_bytes())
  elif self.path=='/leaf.svg':
   self.send_response(200);self.send_header('Content-Type','image/svg+xml');self.end_headers();self.wfile.write((ROOT/'leaf.svg').read_bytes())
  elif self.path=='/health': self.send(200,{'ok':True,'app':'leafnote','version':'0.3.0','data_dir':str(storage.DIRECTORY)})
  elif self.path=='/storage': self.send(200,storage.load())
  else:self.send(404,{'error':'Not found'})
 def do_POST(self):
  if self.path not in ['/organize','/notebook','/settings']:return self.send(404,{'error':'Not found'})
  if self.headers.get('Origin')!=f'http://127.0.0.1:{PORT}':return self.send(403,{'error':'Origin denied'})
  if self.headers.get('Content-Type')!='application/json':return self.send(415,{'error':'JSON required'})
  try:
   n=int(self.headers.get('Content-Length','0'))
   if n>10000000:raise ValueError('内容过长，请选择一部分整理。')
   body=json.loads(self.rfile.read(n))
   if self.path=='/notebook':return self.send(200,{'revision':storage.store(body['data'],body['revision'])})
   if self.path=='/settings':
    storage.configure(body);return self.send(200,{'ok':True})
   if not (storage.load().get('settings') or {}).get('ai'):return self.send(403,{'error':'请先在设置中启用可选 AI 整理。'})
   draft=body['draft']
   if not isinstance(draft,str) or not draft.strip():raise ValueError('先写下一点想法。')
  except (ValueError,KeyError) as e:return self.send(409 if str(e)=='CONFLICT' else 400,{'error':str(e)})
  if not LOCK.acquire(False):return self.send(409,{'error':'已有一次整理正在进行，请稍等。'})
  try:
   auth=subprocess.run(['codex','login','status'],capture_output=True,text=True,timeout=15)
   if auth.returncode or 'ChatGPT' not in auth.stdout+auth.stderr:raise ValueError('请先在本机 Codex 登录 ChatGPT 订阅账号。此 demo 不会改用 API key。')
   with tempfile.TemporaryDirectory(prefix='prompt-space-') as d:
    schema=pathlib.Path(d)/'schema.json';schema.write_text(json.dumps(SCHEMA));out=pathlib.Path(d)/'result.json'
    prompt=draft
    p=subprocess.run(['codex','exec','--ignore-user-config','--ephemeral','--skip-git-repo-check','--sandbox','read-only','-C',d,'--output-schema',str(schema),'--output-last-message',str(out),'-'],input=prompt,text=True,capture_output=True,timeout=180)
    if p.returncode or not out.exists():raise ValueError('Codex 整理未成功。请检查登录状态、网络或订阅额度后重试；原文已保留。')
    result=json.loads(out.read_text());self.send(200,result)
  except subprocess.TimeoutExpired:self.send(504,{'error':'这次整理等待超时，原文已保留，请稍后重试。'})
  except Exception as e:self.send(503,{'error':str(e)})
  finally:LOCK.release()
http.server.ThreadingHTTPServer(('127.0.0.1',PORT),Handler).serve_forever()
