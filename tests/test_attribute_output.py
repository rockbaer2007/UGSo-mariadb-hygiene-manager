"""Resume both local output phases without SQL access to the Recorder."""
from collections import Counter, defaultdict
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'ugso_mariadb_hygiene/app'))
import analyse
import attribut_scan
import lastschutz


class OutputTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=str(Path(self.temp.name)/'attributes.db')
        Path(self.path).write_bytes(b'old completed result')
        self.db=sqlite3.connect(self.path+'.scan')
        self.db.executescript('''CREATE TABLE scan(key TEXT PRIMARY KEY,value TEXT);
            CREATE TABLE gruppen(mid TEXT,aid INTEGER,first_ts REAL,last_ts REAL,bytes INTEGER,PRIMARY KEY(mid,aid));
            CREATE INDEX gruppen_aid ON gruppen(aid);
            CREATE TABLE neueste(mid TEXT PRIMARY KEY,aid INTEGER);''')
        self.info={'fingerprint':'synthetic','started':str(time.time()),'upper':'2000','phase':'output','complete':'0'}
        self.db.executemany('INSERT INTO scan VALUES (?,?)',self.info.items())
        self.groups=[(json.dumps(i%6 if i%6 else None),i,None if i%37==0 else i*86400,
                      None if i%37==0 else (i+1)*86400,10+i%17) for i in range(1,1204)]
        self.groups += [('null',5000,86400,172800,17),('1',5000,86400,172800,17)]
        self.latest={'1':1201,'null':1200}
        self.db.executemany('INSERT INTO gruppen VALUES (?,?,?,?,?)',self.groups)
        self.db.executemany('INSERT INTO neueste VALUES (?,?)',self.latest.items())
        self.db.commit()
    def tearDown(self):
        self.db.close()
        self.temp.cleanup()
    def run_output(self):
        return attribut_scan.ausgabe(self.db,self.path,analyse.ATTR_SCHEMA,lambda ts:int(ts//86400),
                                     analyse._ersetze_datei,{},dict(self.db.execute('SELECT key,value FROM scan')),time.time(),True)
    def assert_result(self):
        shared=Counter(row[1] for row in self.groups)
        expected=defaultdict(lambda:[0,0])
        for mid,aid,first,last,size in self.groups:
            for kind,ts in [('erst',first),('letzt',last),('frei',last)]:
                if kind=='frei' and (shared[aid]>1 or self.latest.get(mid)==aid):continue
                key=(json.loads(mid),None if ts is None else int(ts//86400),kind)
                expected[key][0]+=1
                expected[key][1]+=size
        with closing(sqlite3.connect(self.path)) as output:
            rows=output.execute('SELECT * FROM attr_tage').fetchall()
            actual={tuple(row[:3]):list(row[3:]) for row in rows}
            self.assertEqual(len(rows),len(actual),'NULL keys must not duplicate after resume')
            self.assertEqual(actual,dict(expected))
            self.assertEqual(dict(output.execute('SELECT schluessel,wert FROM info'))['zuordnungen'],str(len(self.groups)))
        self.assertEqual(dict(self.db.execute('SELECT key,value FROM scan'))['complete'],'1')

    def test_migrates_old_output_and_matches_independent_grouping(self):
        with closing(sqlite3.connect(self.path+'.neu')) as old:
            old.executescript(analyse.ATTR_SCHEMA)
            old.execute("INSERT INTO attr_tage VALUES (99,99,'erst',99,99)")
            old.commit()
        self.run_output()
        self.assert_result()

    def test_recovers_old_output_after_process_crash_with_hot_journal(self):
        code = '''import sqlite3,os,sys
db=sqlite3.connect(sys.argv[1])
db.executescript(sys.argv[2])
db.execute("PRAGMA cache_size=1")
db.execute("BEGIN IMMEDIATE")
db.executemany("INSERT INTO attr_tage VALUES (?,1,'erst',1,1)",[(i,) for i in range(5000)])
os._exit(0)
'''
        subprocess.run([sys.executable,'-c',code,self.path+'.neu',analyse.ATTR_SCHEMA],check=True)
        self.assertTrue(Path(self.path+'.neu-journal').exists())
        self.run_output()
        self.assert_result()

    def test_cancel_after_committed_aggregation_pages_resumes_without_double_count(self):
        calls=0
        def stop():
            nonlocal calls
            calls+=1
            if calls==3:raise lastschutz.AnalyseGestoppt('test pause')
        with patch.object(attribut_scan,'_pause',side_effect=stop):
            with self.assertRaises(lastschutz.AnalyseGestoppt):self.run_output()
        self.assertEqual(dict(self.db.execute('SELECT key,value FROM scan'))['output_count'],'1000')
        self.assertEqual(Path(self.path).read_bytes(),b'old completed result')
        self.run_output()
        self.assert_result()

    def test_failure_inside_page_rolls_back_aggregates_and_cursor_together(self):
        calls=0
        def tag(ts):
            nonlocal calls
            calls+=1
            if calls==1600:raise ValueError('injected conversion failure')
            return int(ts//86400)
        with self.assertRaisesRegex(ValueError,'injected'):
            attribut_scan.ausgabe(self.db,self.path,analyse.ATTR_SCHEMA,tag,analyse._ersetze_datei,{},self.info.copy(),time.time(),True)
        self.assertEqual(dict(self.db.execute('SELECT key,value FROM scan'))['output_count'],'500')
        self.assertEqual(Path(self.path).read_bytes(),b'old completed result')
        self.run_output()
        self.assert_result()

    def test_publish_cursor_is_atomic_with_inserted_null_key_rows(self):
        def stop():
            if Path(self.path+'.neu').exists():
                with closing(sqlite3.connect(self.path+'.neu')) as output:
                    info=dict(output.execute('SELECT schluessel,wert FROM info'))
                    if int(info.get('_output_cursor','0'))>0:
                        raise lastschutz.AnalyseGestoppt('publish pause')
        with patch.object(attribut_scan,'_pause',side_effect=stop):
            with self.assertRaises(lastschutz.AnalyseGestoppt):self.run_output()
        self.assertEqual(dict(self.db.execute('SELECT key,value FROM scan'))['phase'],'publish')
        self.assertEqual(Path(self.path).read_bytes(),b'old completed result')
        self.run_output()
        self.assert_result()

    def test_output_obeys_pause_and_three_minute_budget(self):
        with lastschutz.begrenzt() as limits:
            calls=0
            def wait(seconds):
                nonlocal calls
                self.assertGreaterEqual(seconds,0.49)
                calls+=1
                if calls==3:limits.start-=181
                return False
            with patch.object(limits.stop,'wait',side_effect=wait):
                with self.assertRaises(lastschutz.AnalyseGestoppt):self.run_output()
        self.assertEqual(dict(self.db.execute('SELECT key,value FROM scan'))['output_count'],'1000')
        self.run_output()
        self.assert_result()
