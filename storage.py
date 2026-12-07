import sqlite3,json,pathlib,os
DIRECTORY=pathlib.Path(os.environ.get('LEAFNOTE_DATA_DIR',str(pathlib.Path.home()/'Documents'/'Leafnote'))).expanduser().resolve()
def connect():
 DIRECTORY.mkdir(parents=True,exist_ok=True)
 c=sqlite3.connect(DIRECTORY/'leafnote.sqlite3',timeout=10)
 c.execute('CREATE TABLE IF NOT EXISTS notebook (id INTEGER PRIMARY KEY CHECK(id=1), revision INTEGER NOT NULL, content TEXT NOT NULL)')
 c.execute('CREATE TABLE IF NOT EXISTS settings (id INTEGER PRIMARY KEY CHECK(id=1), content TEXT NOT NULL)')
 c.commit();return c
def load():
 with connect() as c:
  r=c.execute('SELECT revision,content FROM notebook WHERE id=1').fetchone();s=c.execute('SELECT content FROM settings WHERE id=1').fetchone()
 return {'revision':r[0] if r else 0,'data':json.loads(r[1]) if r else None,'settings':json.loads(s[0]) if s else None,'data_dir':str(DIRECTORY)}
def store(data,revision):
 if not isinstance(data,dict) or not isinstance(data.get('pages'),list):raise ValueError('Invalid notebook')
 with connect() as c:
  c.execute('BEGIN IMMEDIATE');r=c.execute('SELECT revision FROM notebook WHERE id=1').fetchone();version=r[0] if r else 0
  if revision!=version:raise ValueError('CONFLICT')
  c.execute('INSERT OR REPLACE INTO notebook VALUES(1,?,?)',(version+1,json.dumps(data,ensure_ascii=False)))
 return version+1
def configure(settings):
 with connect() as c:c.execute('INSERT OR REPLACE INTO settings VALUES(1,?)',(json.dumps({'ai':settings.get('ai') is True,'onboarded':True}),))
