"""Generate fictitious source snapshots; never opens application databases."""
import csv,json,sqlite3
from pathlib import Path
from datetime import datetime,timezone
from hub import EPOCH

def make(root):
 root=Path(root);root.mkdir(parents=True,exist_ok=True)
 secs=(datetime(2026,12,12,9,tzinfo=timezone.utc)-EPOCH).total_seconds()
 for source in ['imessage','whatsapp']:
  path=root/(source+'.sqlite')
  if path.exists():raise FileExistsError('Use a new demo directory')
  with sqlite3.connect(path) as db:
   if source=='imessage':
    db.executescript('CREATE TABLE chat(guid TEXT); CREATE TABLE message(guid TEXT,date INTEGER,text TEXT); CREATE TABLE chat_message_join(chat_id INTEGER,message_id INTEGER);')
    db.execute('INSERT INTO chat VALUES (?)',('demo-approved',));db.execute('INSERT INTO message VALUES (?,?,?)',('demo-im-1',int(secs*1e9),'CASE-101: delivery moved to Tuesday.'))
    db.execute('INSERT INTO chat_message_join VALUES (1,1)')
   else:
    db.executescript('CREATE TABLE ZWACHATSESSION(Z_PK INTEGER,ZCONTACTJID TEXT); CREATE TABLE ZWAMESSAGE(ZSTANZAID TEXT,ZCHATSESSION INTEGER,ZMESSAGEDATE REAL,ZTEXT TEXT);')
    db.execute('INSERT INTO ZWACHATSESSION VALUES (1,?)',('demo-approved',));db.execute('INSERT INTO ZWAMESSAGE VALUES (?,1,?,?)',('demo-wa-1',secs+60,'CASE-101: please confirm the delivery date.'))
 for source,text in [('email','CASE-101: supplier confirms Wednesday, conflicting with the earlier message.'),('slack','Separate staffing discussion; no case reference.')]:
  with (root/(source+'.csv')).open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=['id','channel','timestamp','subject','text']);w.writeheader();w.writerow(dict(id='demo-'+source+'-1',channel='demo-approved',timestamp='2026-12-12T09:02:00Z',subject='Fictional operations',text=text))
 cfg={'sources':[dict(source=s,instance='synthetic-instance',path=s+('.sqlite' if s in ('imessage','whatsapp') else '.csv'),allow=['demo-approved']) for s in ['imessage','whatsapp','email','slack']]}
 (root/'config.json').write_text(json.dumps(cfg,indent=2))

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('directory');make(p.parse_args().directory)
