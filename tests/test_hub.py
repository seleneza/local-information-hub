import unittest,tempfile,sqlite3,json,hashlib
from pathlib import Path
import hub,make_demo

class HubTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);make_demo.make(self.root/'input')
 def tearDown(self):self.tmp.cleanup()
 def test_multisource_and_repeat(self):
  config=self.root/'input/config.json';out=self.root/'output'
  before={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (self.root/'input').iterdir()}
  first=hub.run(config,out);second=hub.run(config,out)
  self.assertEqual(first,dict(inserted=4,updated=0,unchanged=0,messages=4,candidate_links=3))
  self.assertEqual(second['inserted'],0);self.assertEqual(second['unchanged'],4)
  self.assertEqual(before,{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (self.root/'input').iterdir()})
  bundle=json.loads((out/'bundle.json').read_text());self.assertEqual(len(bundle['messages']),4)
  self.assertTrue(any('Wednesday' in r['text'] for r in bundle['messages']))
  self.assertTrue(any('Tuesday' in r['text'] for r in bundle['messages']))
 def test_denied_scope(self):
  self.assertEqual(hub.collect_sqlite(self.root/'input/imessage.sqlite','imessage','demo',[]),[])
  self.assertEqual(hub.collect_csv(self.root/'input/email.csv','email','demo',['another-channel']),[])
 def test_updated_message_not_duplicated(self):
  rows=hub.collect_csv(self.root/'input/email.csv','email','demo',['demo-approved'])
  with sqlite3.connect(':memory:') as db:
   hub.ingest(db,rows);rows[0]['text']='Corrected text'
   self.assertEqual(hub.ingest(db,rows)['updated'],1)
   self.assertEqual(db.execute('SELECT count(*) FROM messages').fetchone()[0],1)
 def test_source_namespace(self):
  a=dict(source='email',instance='demo',source_id='same',channel='demo',timestamp=None,text='x',subject='')
  self.assertNotEqual(hub.normalise(a)['id'],hub.normalise(dict(a,source='slack'))['id'])
 def test_missing_timezone_rejected(self):
  a=dict(source='email',instance='demo',source_id='1',channel='demo',timestamp='2026-12-12T09:00:00',text='x',subject='')
  with self.assertRaises(ValueError):hub.normalise(a)
 def test_read_only(self):
  c=hub.read_only(self.root/'input/imessage.sqlite')
  try:
   with self.assertRaises(sqlite3.OperationalError):c.execute('DELETE FROM message')
  finally:c.close()
if __name__=='__main__':unittest.main()
