import importlib.util
import gc
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import time
import unittest
from datetime import datetime
from decimal import Decimal
from contextlib import closing
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'ugso_mariadb_hygiene/app'))
import analyse
import datenbank
import eventsplit
import struktur
import werte
import kompatibilitaet
from fixtures import seed

spec = importlib.util.spec_from_file_location('kern', ROOT / 'custom_components/ugso_mariadb_hygiene/kern.py')
kern = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kern)


class SQLTests(unittest.TestCase):
    def test_recorder_datetime_snapshot_is_json_serializable(self):
        cursor = unittest.mock.Mock()
        cursor.fetchone.side_effect = [(53, datetime(2026,11,29,12,34,56,123456), Decimal('33.25')), None]
        rows = datenbank.StreamErgebnis(cursor).fetchall()
        self.assertEqual(rows, [(53, '2026-11-29 12:34:56.123456', 33.25)])
        self.assertEqual(json.loads(json.dumps({'schema': rows}))['schema'][0][1],
                         '2026-11-29 12:34:56.123456')

    def test_integer_bucket_truncates(self):
        self.assertEqual(datenbank.sql_mariadb('SELECT CAST((x + 3600) / ? AS INTEGER)'), 'SELECT TRUNCATE((x + 3600) / %s, 0)')

    def test_literals_and_percent(self):
        self.assertEqual(datenbank.sql_mariadb("SELECT '?' WHERE v LIKE 'x%' AND n=?"), "SELECT '?' WHERE v LIKE 'x%%' AND n=%s")

    def test_json(self):
        self.assertIn('JSON_UNQUOTE(JSON_EXTRACT', datenbank.sql_mariadb("SELECT json_extract(x, '$.domain')"))

    def test_identity(self):
        manifest = json.loads((ROOT/'custom_components/ugso_mariadb_hygiene/manifest.json').read_text())
        self.assertEqual(manifest['domain'], 'ugso_mariadb_hygiene')
        self.assertEqual(manifest['version'], json.loads((ROOT/'package.json').read_text())['version'])
        self.assertIn('Andreas Felsch', (ROOT/'LICENSE').read_text())

    def test_ha_locale_keys_and_placeholders(self):
        import re
        import yaml
        def flatten(value,prefix=''):
            out={}
            for key,item in value.items():
                path=prefix+'.'+key
                if isinstance(item,dict):out.update(flatten(item,path))
                else:out[path]=item
            return out
        de=flatten(json.loads((ROOT/'custom_components/ugso_mariadb_hygiene/translations/de.json').read_text(encoding='utf-8')))
        for locale in ['en','fr']:
            data=flatten(json.loads((ROOT/f'custom_components/ugso_mariadb_hygiene/translations/{locale}.json').read_text(encoding='utf-8')))
            self.assertEqual(set(data),set(de))
            for key in de:
                self.assertEqual(set(re.findall(r'\{\w+\}',de[key])),set(re.findall(r'\{\w+\}',data[key])),(locale,key))
            app=yaml.safe_load((ROOT/f'ugso_mariadb_hygiene/translations/{locale}.yaml').read_text(encoding='utf-8'))
            original=yaml.safe_load((ROOT/'ugso_mariadb_hygiene/translations/de.yaml').read_text(encoding='utf-8'))
            self.assertEqual(set(flatten(app)),set(flatten(original)))

    def test_source_identity_and_redaction(self):
        with patch.object(datenbank,'optionen',return_value={'db_name':'one'}):
            one=datenbank.identitaet('mariadb')
        with patch.object(datenbank,'optionen',return_value={'db_name':'two'}):
            self.assertNotEqual(one,datenbank.identitaet('mariadb'))
        self.assertEqual(datenbank.public_options({'db_passwort':'secret','db_host':'core-mariadb'}),{'db_host':'core-mariadb'})

    def test_running_job_keeps_its_database_options(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{'DBH_DATA':tmp}):
            path=Path(tmp)/'options.json';path.write_text(json.dumps({'db_name':'original'}))
            with datenbank.feste_optionen(datenbank.optionen()):
                path.write_text(json.dumps({'db_name':'changed'}))
                self.assertEqual(datenbank.optionen()['db_name'],'original')
            self.assertEqual(datenbank.optionen()['db_name'],'changed')


class SQLiteTests(unittest.TestCase):
    def test_read_only_and_schema(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp)/'recorder.db')
            con = sqlite3.connect(path); seed(con); con.close()
            db = datenbank.oeffne(path)
            with self.assertRaises(sqlite3.Error): db.execute('DELETE FROM states')
            db.close()
            self.assertEqual(kompatibilitaet.schema_der_db(path), 53)
            self.assertGreater(datenbank.groesse(path), 0)


@unittest.skipUnless(os.environ.get('UGSO_TEST_MARIADB_PORT'), 'local MariaDB not configured')
class MariaDBTests(unittest.TestCase):
    def test_paged_main_cache_matches_sqlite_with_real_mariadb(self):
        import haupt_scan
        import lastschutz
        from fixtures import TABLES
        reference = str(Path(self.temp.name)/'main-page-reference.db')
        with closing(sqlite3.connect(reference)) as con:
            seed(con)
            for table in TABLES:
                with self.admin.cursor() as cur:
                    cur.execute('SELECT * FROM ' + table)
                    rows = cur.fetchall()
                con.execute('DELETE FROM ' + table)
                if rows:
                    converted = [tuple(v.isoformat(sep=' ') if isinstance(v, datetime) else v for v in row) for row in rows]
                    con.executemany('INSERT INTO ' + table + ' VALUES (' + ','.join('?'*len(rows[0])) + ')', converted)
            con.commit()
        target = str(Path(self.temp.name)/'main-page-maria.db')
        local = str(Path(self.temp.name)/'main-page-sqlite.db')
        queries = []
        execute = datenbank.MariaDB.execute
        def capture(db, sql, params=()):
            queries.append(sql)
            return execute(db, sql, params)
        with patch.object(haupt_scan, 'BLOCK', 2), patch.object(datenbank.MariaDB, 'execute', capture):
            calls = 0
            def stop():
                nonlocal calls
                calls += 1
                if calls == 4:
                    raise lastschutz.AnalyseGestoppt('test pause')
            Path(target).write_bytes(b'old main cache')
            with patch.object(haupt_scan, 'pruefen', side_effect=stop):
                with self.assertRaises(lastschutz.AnalyseGestoppt):
                    analyse.analyse('mariadb', target, [], set(), set(), 10)
            self.assertEqual(Path(target).read_bytes(), b'old main cache')
            # Accelerate real budget boundaries, not query answers: the same
            # MariaDB scan must finish through multiple automatic rest periods.
            import threading
            stop_event = threading.Event()
            with patch.object(lastschutz, 'ABSCHNITT_S', 0.02), \
                 patch.object(lastschutz, 'ERHOLUNG_S', 0.001), \
                 patch.object(stop_event, 'wait', wraps=stop_event.wait) as waits, \
                 lastschutz.begrenzt(stop_event):
                analyse.analyse('mariadb', target, [], set(), set(), 10,
                                struktur_pfad=str(Path(self.temp.name)/'main-page-structure.db'))
            self.assertGreater(sum(c.args == (0.001,) for c in waits.call_args_list), 2)
        analyse.analyse(reference, local, [], set(), set(), 10)
        for table in ('entitaet','st_tage','lts_tage','kurz_tage','ev_tage','lts_ohne_entitaet'):
            with closing(sqlite3.connect(target)) as m, closing(sqlite3.connect(local)) as s:
                self.assertEqual(m.execute('SELECT * FROM '+table+' ORDER BY 1,2').fetchall(),
                                 s.execute('SELECT * FROM '+table+' ORDER BY 1,2').fetchall(), table)
        with closing(sqlite3.connect(target+'.haupt.scan')) as checkpoint:
            self.assertEqual(dict(checkpoint.execute('SELECT key,value FROM scan'))['complete'], '1')
        for sql in queries:
            for table in ('states','statistics','statistics_short_term','events'):
                if f' FROM {table} GROUP BY' in sql:
                    self.fail('Unbounded Recorder grouping: '+sql)

    def test_stream_cleanup_does_not_read_closed_socket(self):
        failures = []
        with patch.object(sys, 'unraisablehook', failures.append):
            for operation in ('completed', 'abort', 'transport_closed'):
                with self.subTest(operation=operation):
                    db = datenbank.MariaDB(self.opts)
                    result = db.execute('SELECT state_id FROM states ORDER BY state_id')
                    self.assertIsNotNone(result.fetchone())
                    if operation == 'completed':
                        db.close()
                    else:
                        # A stopped scan must not drain unread rows. Also cover
                        # transport cleanup by the outer load-limit context.
                        if operation == 'transport_closed':
                            db.con.close()
                        with patch.object(db.con, '_read_packet', side_effect=AssertionError('drained on abort')):
                            db.abort()
                    db.abort()  # Final cleanup after normal close is harmless.
                    del result, db
                    gc.collect()
        self.assertEqual(failures, [], [str(x.exc_value) for x in failures])

    def test_saved_output_resume_closes_recorder_before_local_work(self):
        import attribut_scan
        output = str(Path(self.temp.name) / 'cleanup-output.db')
        # Stop exactly at the local output boundary; preserve a real checkpoint.
        with patch.object(attribut_scan, 'ausgabe', side_effect=RuntimeError('test output pause')):
            with self.assertRaisesRegex(RuntimeError, 'test output pause'):
                analyse.attribut_analyse('mariadb', output)
        failures = []
        real_output = attribut_scan.ausgabe
        real_open = datenbank.oeffne
        connections = []
        def capture(*args, **kwargs):
            db = real_open(*args, **kwargs)
            connections.append(db)
            return db
        def output_after_close(*args, **kwargs):
            self.assertFalse(connections[-1].con.open)
            self.assertIsNone(connections[-1].active)
            return real_output(*args, **kwargs)
        with patch.object(sys, 'unraisablehook', failures.append), \
             patch.object(datenbank, 'oeffne', side_effect=capture), \
             patch.object(attribut_scan, 'ausgabe', side_effect=output_after_close):
            result = analyse.attribut_analyse('mariadb', output)
            gc.collect()
        self.assertTrue(result['fortgesetzt'])
        self.assertEqual(failures, [], [str(x.exc_value) for x in failures])

    def test_attribute_scan_resumes_committed_pages_and_preserves_old_cache(self):
        import attribut_scan
        import lastschutz
        output = str(Path(self.temp.name) / 'resumed-attributes.db')
        Path(output).write_bytes(b'previous completed cache')
        def interrupt_after_page():
            if Path(output + '.scan').exists():
                with closing(sqlite3.connect(output + '.scan')) as checkpoint:
                    row = checkpoint.execute("SELECT value FROM scan WHERE key='cursor'").fetchone()
                    if row and row[0] == '2':
                        raise lastschutz.AnalyseGestoppt('test interruption after committed page')
        with patch.object(attribut_scan, 'BLOCK', 2), patch.object(attribut_scan, 'pruefen', side_effect=interrupt_after_page):
            with self.assertRaises(lastschutz.AnalyseGestoppt):
                analyse.attribut_analyse('mariadb', output)
        self.assertEqual(Path(output).read_bytes(), b'previous completed cache')
        with closing(sqlite3.connect(output + '.scan')) as checkpoint:
            self.assertEqual(dict(checkpoint.execute('SELECT key,value FROM scan'))['cursor'], '2')
        # A newer state belongs to the next scan, not to the captured ID range.
        def cleanup_new_state():
            with self.admin.cursor() as c:
                c.execute('DELETE FROM states WHERE state_id=6')
        self.addCleanup(cleanup_new_state)
        with self.admin.cursor() as c:
            c.execute('INSERT INTO states (state_id,metadata_id,attributes_id,state,last_updated_ts) VALUES (6,2,2,%s,%s)', ('3', time.time()+1))
        with patch.object(attribut_scan, 'BLOCK', 2):
            result = analyse.attribut_analyse('mariadb', output)
        self.assertTrue(result['fortgesetzt'])
        self.assertEqual(result['zuordnungen'], 3)
        with closing(sqlite3.connect(output)) as cache:
            self.assertEqual(dict(cache.execute('SELECT schluessel,wert FROM info'))['scan_bis_state_id'], '5')
        cleanup_new_state()
        reference = str(Path(self.temp.name) / 'fresh-attributes.db')
        analyse.attribut_analyse('mariadb', reference)
        def rows(path):
            with closing(sqlite3.connect(path)) as cache:
                return cache.execute('SELECT * FROM attr_tage ORDER BY metadata_id,tag,art').fetchall()
        self.assertEqual(rows(output), rows(reference))
        with closing(sqlite3.connect(output + '.scan')) as checkpoint:
            self.assertEqual(dict(checkpoint.execute('SELECT key,value FROM scan'))['complete'], '1')
        self.assertFalse(analyse.attribut_analyse('mariadb', output)['fortgesetzt'])

    def test_analysis_query_timeout_and_cleanup(self):
        import lastschutz
        with datenbank.feste_optionen(self.opts), lastschutz.begrenzt() as limits:
            db = datenbank.oeffne('mariadb')
            self.assertEqual(db.execute('SELECT @@max_statement_time').fetchone()[0], 5)
            before = time.monotonic()
            with self.assertRaises(sqlite3.DatabaseError):
                db.execute('SELECT SLEEP(6)').fetchall()
            self.assertLess(time.monotonic() - before, 9)
            self.assertEqual(len(limits.verbindungen), 1)
        self.assertFalse(db.con.open)

    @classmethod
    def setUpClass(cls):
        import pymysql
        cls.port = int(os.environ['UGSO_TEST_MARIADB_PORT'])
        cls.name = 'ugso_hygiene_test_' + str(os.getpid())
        cls.admin = pymysql.connect(host='127.0.0.1',port=cls.port,user='root',autocommit=True)
        cls.password = __import__('secrets').token_urlsafe(30)
        with cls.admin.cursor() as c:
            c.execute(f'CREATE DATABASE `{cls.name}` CHARACTER SET utf8mb4')
            c.execute("CREATE USER IF NOT EXISTS 'ugso_readonly'@'%%' IDENTIFIED BY %s", (cls.password,))
            c.execute(f"GRANT SELECT ON `{cls.name}`.* TO 'ugso_readonly'@'%'")
        cls.admin.select_db(cls.name)
        seed(cls.admin, True)
        cls.temp = tempfile.TemporaryDirectory()
        cls.opts = dict(db_host='127.0.0.1',db_port=cls.port,db_name=cls.name,db_benutzer='ugso_readonly',db_passwort=cls.password)
        cls.env = patch.dict(os.environ, {'DBH_DATA':cls.temp.name}); cls.env.start()
        (Path(cls.temp.name)/'options.json').write_text(json.dumps(cls.opts))

    @classmethod
    def tearDownClass(cls):
        with cls.admin.cursor() as c:
            c.execute(f'DROP DATABASE `{cls.name}`')
            c.execute("DROP USER 'ugso_readonly'@'%'")
        cls.admin.close(); cls.env.stop(); cls.temp.cleanup()

    def test_connection_and_readonly(self):
        status = datenbank.verbindungsstatus('mariadb')
        self.assertTrue(status['connected'])
        self.assertTrue(status['schema_ready'])
        self.assertEqual(status['schema'],53)
        db = datenbank.oeffne('mariadb')
        self.assertEqual(db.execute('SELECT COUNT(*) FROM states').fetchone()[0],5)
        for sql in ['DELETE FROM states','UPDATE states SET state=1','SET autocommit=1']:
            with self.assertRaises(sqlite3.DatabaseError): db.execute(sql)
        self.assertEqual(db.execute("SELECT CAST(1.9 AS INTEGER), CAST('33.25' AS REAL)").fetchone(),(1,33.25))
        db.close()

    def test_empty_mariadb_is_connected_but_not_initialized(self):
        empty = self.name + '_empty'
        with self.admin.cursor() as cur:
            cur.execute(f'CREATE DATABASE `{empty}` CHARACTER SET utf8mb4')
            cur.execute(f"GRANT SELECT ON `{empty}`.* TO 'ugso_readonly'@'%'")
        try:
            with patch.object(datenbank,'optionen',return_value={**self.opts,'db_name':empty}):
                result=datenbank.verbindungsstatus('mariadb')
            self.assertTrue(result['connected'])
            self.assertFalse(result['ok'])
            self.assertFalse(result['schema_ready'])
            self.assertEqual(set(result['fehlende_tabellen']),datenbank.RECORDER_TABELLEN)
            with self.admin.cursor() as cur:
                cur.execute('SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=%s',(empty,))
                self.assertEqual(cur.fetchone()[0],0)
        finally:
            with self.admin.cursor() as cur:cur.execute(f'DROP DATABASE `{empty}`')

    @unittest.skipUnless(os.environ.get('UGSO_TEST_MARIADB_BIN'), 'MariaDB dump/client not configured')
    def test_backup_restore(self):
        import subprocess
        binaries=Path(os.environ['UGSO_TEST_MARIADB_BIN'])
        common=['--no-defaults','--host=127.0.0.1',f'--port={self.port}','--user=root']
        dump=subprocess.run([str(binaries/'mariadb-dump.exe'),*common,'--single-transaction','--skip-lock-tables',self.name],capture_output=True,check=True).stdout
        restored=self.name+'_restored'
        with self.admin.cursor() as c:c.execute(f'CREATE DATABASE `{restored}`')
        try:
            subprocess.run([str(binaries/'mariadb.exe'),*common,restored],input=dump,capture_output=True,check=True)
            with self.admin.cursor() as c:
                c.execute(f'SELECT COUNT(*) FROM `{restored}`.states');self.assertEqual(c.fetchone()[0],5)
                c.execute(f'SELECT schema_version FROM `{restored}`.schema_changes');self.assertEqual(c.fetchone()[0],53)
        finally:
            with self.admin.cursor() as c:c.execute(f'DROP DATABASE `{restored}`')

    def test_server_enforces_readonly(self):
        db = datenbank.oeffne('mariadb')
        with db.con.cursor() as c:
            with self.assertRaises(Exception): c.execute('DELETE FROM states')
        db.close()

    def test_secret_is_not_in_error(self):
        opts = dict(self.opts,db_passwort='incorrect-secret-@:%')
        with self.assertRaises(sqlite3.DatabaseError) as ctx: datenbank.MariaDB(opts)
        self.assertNotIn(opts['db_passwort'], str(ctx.exception))

    def test_structure_and_schema(self):
        db = datenbank.oeffne('mariadb')
        target = str(Path(self.temp.name)/'structure.db')
        result = struktur.erfasse(db,target)
        self.assertEqual(result['zeilen']['states'],5)
        self.assertTrue(result['datei']['geschaetzt'])
        self.assertIn('states',result['spalten'])
        self.assertEqual(result['details']['schema'][0][1], '2026-11-29 12:34:56')
        json.dumps(result)
        db.close()
        self.assertEqual(kompatibilitaet.schema_der_db('mariadb'),53)
        self.assertGreater(datenbank.groesse('mariadb'),0)

    def test_full_analysis_and_attributes(self):
        cache = str(Path(self.temp.name)/'cache.db')
        result = analyse.analyse('mariadb',cache,[],set(),set(),3650,
            zuwachs_pfad=str(Path(self.temp.name)/'growth.db'),zuwachs_monate=24,
            struktur_pfad=str(Path(self.temp.name)/'structure.db'),bestand_pfad=str(Path(self.temp.name)/'stock.db'))
        self.assertEqual(result['entitaeten'],2)
        con=sqlite3.connect(cache)
        self.assertEqual(con.execute('SELECT SUM(n) FROM st_tage').fetchone()[0],5)
        con.close()
        analyse.attribut_analyse('mariadb',str(Path(self.temp.name)/'attributes.db'))

    def test_attribute_batches_match_sqlite_and_protect_latest_for_every_entity(self):
        # A second entity with unique old and newest attributes catches a nested
        # streaming cursor closing the outer ID iterator after its first entity.
        local = str(Path(self.temp.name)/'attribute-reference.db')
        reference = sqlite3.connect(local)
        seed(reference)
        now = time.time()
        additions = [
            ("INSERT INTO state_attributes VALUES (101,101,?),(102,102,?)", ('old', 'new')),
            ("INSERT INTO states (state_id,metadata_id,attributes_id,state,last_updated_ts) VALUES (101,2,101,?,?),(102,2,102,?,?)", ('1',now-3*86400,'2',now+60)),
            ("INSERT INTO states (state_id,metadata_id,attributes_id,state,last_updated_ts) VALUES (103,999,1,?,?)", ('3',now)),
            ("INSERT INTO states (state_id,metadata_id,attributes_id,state,last_updated_ts) VALUES (104,NULL,1,?,?)", ('4',now)),
            ("INSERT INTO states (state_id,metadata_id,attributes_id,state,last_updated_ts) VALUES (105,NULL,2,?,?)", ('5',now)),
        ]
        try:
            for sql, params in additions:
                reference.execute(sql, params)
                with self.admin.cursor() as c:
                    c.execute(sql.replace('?', '%s'), params)
            reference.commit()
            reference.close()
            maria_cache = str(Path(self.temp.name)/'attribute-batched.db')
            sqlite_cache = str(Path(self.temp.name)/'attribute-reference-cache.db')
            analyse.attribut_analyse('mariadb', maria_cache)
            analyse.attribut_analyse(local, sqlite_cache)
            def rows(path):
                with closing(sqlite3.connect(path)) as cache:
                    # MariaDB LENGTH counts UTF-8 bytes; SQLite counts characters.
                    # The grouping, dates and eligibility must still match exactly.
                    return cache.execute('SELECT metadata_id,tag,art,zeilen FROM attr_tage ORDER BY metadata_id,tag,art').fetchall()
            self.assertEqual(rows(maria_cache), rows(sqlite_cache))
            with closing(sqlite3.connect(maria_cache)) as cache:
                free = cache.execute("SELECT SUM(zeilen) FROM attr_tage WHERE metadata_id=2 AND art='frei'").fetchone()[0]
                self.assertEqual(free, 1)
                self.assertGreater(cache.execute('SELECT COUNT(*) FROM attr_tage WHERE metadata_id=999').fetchone()[0], 0)
        finally:
            reference.close()
            with self.admin.cursor() as c:
                c.execute('DELETE FROM states WHERE state_id IN (101,102,103,104,105)')
                c.execute('DELETE FROM state_attributes WHERE attributes_id IN (101,102)')

    def test_values_and_event_drilldown(self):
        data=werte.lies('mariadb','sensor.ugso_test',tage=90)
        self.assertEqual(data['reihen']['states']['zeilen'],3)
        self.assertTrue(data['reihen']['lts']['punkte'])
        data=eventsplit.lies('mariadb','call_service')
        self.assertEqual(data['zeilen'][0]['name'],'light.turn_on')

    def test_statistics_delete_preview_and_limits(self):
        class Db:
            def query(_,sql,params=None):
                with MariaDBTests.admin.cursor() as c:
                    c.execute(sql.replace(':grenze','%(grenze)s'),params or {});return c.fetchall()
            def execute(_,sql,params=None):
                with MariaDBTests.admin.cursor() as c:
                    c.execute(sql.replace(':grenze','%(grenze)s'),params or {});return c.rowcount
            def commit(_): MariaDBTests.admin.commit()
        db=Db(); limit=time.time()-2*86400
        preview=kern.loesche(db,'statistics_short_term',['sensor.ugso_test'],limit,1,True)
        self.assertEqual(preview['vorher'],2)
        deleted=kern.loesche(db,'statistics_short_term',['sensor.ugso_test'],limit,1)
        self.assertEqual(deleted['geloescht'],1)
        self.assertEqual(deleted['rest'],1)

    def test_shared_event_data_retained(self):
        class Db:
            def query(_,sql,params=None):
                with MariaDBTests.admin.cursor() as c:
                    c.execute(sql.replace(':grenze','%(grenze)s'),params or {});return c.fetchall()
            def execute(_,sql,params=None):
                with MariaDBTests.admin.cursor() as c:
                    c.execute(sql.replace(':grenze','%(grenze)s'),params or {});return c.rowcount
            def commit(_): MariaDBTests.admin.commit()
        result=kern.loesche(Db(),'events',['call_service'],time.time()-2*86400,1)
        self.assertEqual(result['geloescht'],1)
        self.assertEqual(result['event_data_geloescht'],0)

    def test_shared_attribute_data_retained(self):
        class Db:
            def query(_,sql,params=None):
                with MariaDBTests.admin.cursor() as c:
                    c.execute(sql.replace(':grenze','%(grenze)s'),params or {});return c.fetchall()
            def execute(_,sql,params=None):
                with MariaDBTests.admin.cursor() as c:
                    c.execute(sql.replace(':grenze','%(grenze)s'),params or {});return c.rowcount
            def commit(_):MariaDBTests.admin.commit()
        result=kern.kuerze_attribute(Db(),['sensor.ugso_test'],time.time()-2*86400)
        self.assertEqual(result['geloescht'],0)
        self.assertEqual(result['behalten'],2)


if __name__ == '__main__': unittest.main()
