import argparse,json,pathlib,subprocess,sys,time,urllib.request,os
p=argparse.ArgumentParser();p.add_argument('--data-dir');args=p.parse_args()
url='http://127.0.0.1:8766'
def health():
 try:
  with urllib.request.urlopen(url+'/health',timeout=2) as r:return json.load(r)
 except Exception:return None
h=health()
if h and h.get('app')!='leafnote':sys.exit('Port 8766 is occupied by another app or an old Leafnote version. Stop that server before launching.')
if h:
 if args.data_dir and pathlib.Path(args.data_dir).expanduser().resolve()!=pathlib.Path(h['data_dir']):sys.exit('Leafnote is already using a different storage directory. No data was changed.')
else:
 folder=pathlib.Path(args.data_dir or os.environ.get('LEAFNOTE_DATA_DIR',str(pathlib.Path.home()/'Documents'/'Leafnote'))).expanduser().resolve();folder.mkdir(parents=True,exist_ok=True)
 env=os.environ.copy();env['LEAFNOTE_DATA_DIR']=str(folder)
 with open(folder/'server.log','ab') as log:subprocess.Popen([sys.executable,str(pathlib.Path(__file__).with_name('server.py'))],env=env,stdout=log,stderr=log,start_new_session=True)
 for _ in range(40):
  time.sleep(.15);h=health()
  if h:break
 if not h:sys.exit('Leafnote failed to start. See server.log in the selected data folder.')
print(json.dumps({'url':url,'data_dir':h['data_dir'],'running':True},ensure_ascii=False))
