"""Transactional deletion tests against disposable SQLite/MariaDB Recorder data."""
import importlib.util
import os
from pathlib import Path
import sqlite3
import subprocess
import unittest
import uuid

from fixtures import seed

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('transaction_kern', ROOT/'custom_components/ugso_mariadb_hygiene/kern.py')
kern = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kern)


class Db:
    def __init__(self, con, maria=False):
        self.con, self.maria = con, maria
        self.commits = 0
        self.fail_sql = None
        self.fail_commit = False

    def query(self, sql, params=None):
        if self.maria:
            with self.con.cursor() as cursor:
                cursor.execute(sql.replace(':grenze', '%(grenze)s'), params or {})
                return cursor.fetchall()
        return self.con.execute(sql, params or {}).fetchall()

    def execute(self, sql, params=None):
        if self.fail_sql and self.fail_sql(sql):
            raise RuntimeError('injected transaction failure')
        if self.maria:
            with self.con.cursor() as cursor:
                cursor.execute(sql.replace(':grenze', '%(grenze)s'), params or {})
                return cursor.rowcount
        return self.con.execute(sql, params or {}).rowcount

    def commit(self):
        if self.fail_commit:
            raise RuntimeError('injected commit failure')
        self.con.commit()
        self.commits += 1

    def insert_many(self, sql, rows):
        if self.maria:
            with self.con.cursor() as cursor:
                cursor.executemany(sql.replace('?', '%s'), rows)
        else:
            self.con.executemany(sql, rows)


class DeletionCases:
    def snapshot(self, db=None):
        db = db or self.db
        return {table: list(db.query(f'SELECT * FROM {table} ORDER BY 1')) for table in
                ('states', 'state_attributes', 'states_meta', 'events', 'event_data',
                 'event_types', 'statistics', 'statistics_short_term', 'statistics_meta')}

    def events(self, count=503):
        self.db.execute('DELETE FROM events')
        self.db.execute('DELETE FROM event_data')
        self.db.insert_many('INSERT INTO event_data VALUES (?,1,?)', [(i,'synthetic') for i in range(1,count+1)])
        self.db.insert_many('INSERT INTO events (event_id,event_type_id,data_id,time_fired_ts) VALUES (?,1,?,1)',
                            [(i,i) for i in range(1,count+1)])
        self.con.commit()

    def test_preview_is_completely_read_only(self):
        before = self.snapshot()
        for table, name in [('statistics','sensor.ugso_test'), ('statistics_short_term','sensor.ugso_test'),
                            ('events','call_service'), ('states_attribute','sensor.ugso_test')]:
            kern.loesche(self.db,table,[name],10**10,1,nur_zaehlen=True,
                         nach_commit=lambda _: self.fail('preview committed'))
        self.assertEqual(self.snapshot(),before)
        self.assertEqual(self.db.commits,0)

    def test_scope_cutoff_and_unknown_names(self):
        self.db.execute('UPDATE statistics SET start_ts=id')
        self.con.commit()
        result = kern.loesche(self.db,'statistics',['sensor.ugso_test',"bad'); DELETE FROM states; --"],3,10)
        self.assertEqual(result['geloescht'],2)
        self.assertEqual(list(self.db.query('SELECT id FROM statistics ORDER BY id')),[(3,),(4,)])
        self.assertEqual(self.db.query('SELECT COUNT(*) FROM statistics_short_term')[0][0],4)
        self.assertEqual(self.db.query('SELECT COUNT(*) FROM states')[0][0],5)
        self.assertEqual(len(result['unbekannt']),1)

    def test_exact_row_limit_across_batch_boundary_and_cache_order(self):
        self.events()
        called = []
        def committed(delta):
            self.assertEqual(self.db.commits,len(called)+1)
            for ident in delta['freie_data_ids']:
                self.assertFalse(self.db.query(f'SELECT data_id FROM event_data WHERE data_id={ident}'))
            called.append(delta)
        result = kern.loesche(self.db,'events',['call_service'],2,501,nach_commit=committed)
        self.assertEqual((result['vorher'],result['geloescht'],result['rest']),(503,501,2))
        self.assertEqual(result['event_data_geloescht'],501)
        self.assertEqual(len(called),2)
        self.assertEqual([len(x['freie_data_ids']) for x in called],[500,1])
        self.assertEqual(list(self.db.query('SELECT event_id FROM events ORDER BY event_id')),[(502,),(503,)])

    def test_failed_later_batch_preserves_prior_commits_and_rolls_back_current(self):
        self.events()
        called = []
        self.db.fail_sql = lambda sql: sql.startswith('DELETE FROM event_data') and self.db.commits==1
        with self.assertRaisesRegex(RuntimeError,'injected'):
            try:
                kern.loesche(self.db,'events',['call_service'],2,503,nach_commit=called.append)
            except Exception:
                self.con.rollback()
                raise
        self.assertEqual(len(called),1)
        self.assertEqual(len(called[0]['freie_data_ids']),500)
        self.assertEqual(self.db.query('SELECT COUNT(*) FROM events')[0][0],3)
        self.assertEqual(self.db.query('SELECT COUNT(*) FROM event_data')[0][0],3)

    def test_commit_failure_does_not_evict_or_lose_data(self):
        self.events(3)
        before = self.snapshot()
        self.db.fail_commit=True
        with self.assertRaisesRegex(RuntimeError,'commit failure'):
            try:
                kern.loesche(self.db,'events',['call_service'],2,3,
                             nach_commit=lambda _:self.fail('uncommitted cache eviction'))
            except Exception:
                self.con.rollback()
                raise
        self.assertEqual(self.snapshot(),before)

    def test_shared_event_payload_used_by_other_event_type_stays(self):
        self.db.execute("INSERT INTO event_types VALUES (2,'other')")
        self.db.execute('INSERT INTO events (event_id,event_type_id,data_id,time_fired_ts) VALUES (10,2,1,1)')
        self.con.commit()
        result=kern.loesche(self.db,'events',['call_service'],10**10,10)
        self.assertEqual(result['geloescht'],4)
        self.assertEqual(result['event_data_geloescht'],0)
        self.assertTrue(self.db.query('SELECT data_id FROM event_data WHERE data_id=1'))

    def test_attribute_limit_and_shared_reference_survive_multiple_batches(self):
        self.db.execute("INSERT INTO state_attributes VALUES (10,10,'own old payload')")
        self.db.insert_many('INSERT INTO states (state_id,metadata_id,attributes_id,state,last_updated_ts) VALUES (?,1,10,?,1)',
                            [(i,'1') for i in range(100,603)])
        self.db.execute("INSERT INTO states (state_id,metadata_id,attributes_id,state,last_updated_ts) VALUES (700,1,2,'2',100)")
        self.con.commit()
        first=kern.kuerze_attribute(self.db,['sensor.ugso_test'],2,501)
        self.assertEqual(first['geloescht'],501)
        self.assertEqual(first['attr_zeilen_geloescht'],0)
        self.assertTrue(self.db.query('SELECT attributes_id FROM state_attributes WHERE attributes_id=10'))
        second=kern.kuerze_attribute(self.db,['sensor.ugso_test'],2,501)
        self.assertEqual(second['geloescht'],2)
        self.assertEqual(second['freie_attr_ids'],[10])
        self.assertEqual(self.db.query('SELECT COUNT(*) FROM states')[0][0],509)
        self.assertEqual(self.db.query('SELECT attributes_id FROM states WHERE state_id=700')[0][0],2)
        self.assertEqual(self.db.query('SELECT attributes_id FROM states WHERE state_id=5')[0][0],1)

    def test_latest_and_missing_timestamp_reference_are_protected(self):
        self.db.execute("INSERT INTO state_attributes VALUES (10,10,'shared unknown timestamp')")
        self.db.execute("INSERT INTO states (state_id,metadata_id,attributes_id,state,last_updated_ts) VALUES (10,1,10,'old',1),(11,1,10,'unknown time',NULL),(12,1,2,'latest',1)")
        self.con.commit()
        result=kern.kuerze_attribute(self.db,['sensor.ugso_test'],10**10)
        self.assertEqual(result['geloescht'],0)
        self.assertEqual(self.db.query('SELECT attributes_id FROM states WHERE state_id=12')[0][0],2)
        self.assertEqual(self.db.query('SELECT attributes_id FROM states WHERE state_id=10')[0][0],10)

    def test_metadata_only_after_both_series_are_empty(self):
        kern.loesche(self.db,'statistics',['sensor.ugso_test'],max_zeilen=10,alle=True)
        self.assertEqual(kern.leere_statistik_ids(self.db,['sensor.ugso_test']),[])
        self.assertEqual(self.db.query('SELECT COUNT(*) FROM statistics_short_term')[0][0],4)
        kern.loesche(self.db,'statistics_short_term',['sensor.ugso_test'],max_zeilen=10,alle=True)
        self.assertEqual(kern.leere_statistik_ids(self.db,['sensor.ugso_test','unknown']),['sensor.ugso_test'])

    def test_invalid_limits_refuse_before_any_writes(self):
        before=self.snapshot()
        for limit in (0,-1,True,0.5,1_000_001,float('nan')):
            with self.assertRaises(kern.KernFehler):
                kern.loesche(self.db,'events',['call_service'],1,limit)
        for cutoff in (None,-1,float('inf'),float('nan'),'bad',True):
            with self.assertRaises(kern.KernFehler):
                kern.loesche(self.db,'events',['call_service'],cutoff,1)
        for table,names,all_rows in [('states',['sensor.ugso_test'],False),('events',[],False),('events',['call_service'],True)]:
            with self.assertRaises(kern.KernFehler):
                kern.loesche(self.db,table,names,1,1,alle=all_rows)
        self.assertEqual(self.snapshot(),before)


class SQLiteDeletionTests(DeletionCases,unittest.TestCase):
    def setUp(self):
        self.con=sqlite3.connect(':memory:')
        seed(self.con)
        self.db=Db(self.con)
    def tearDown(self):self.con.close()


@unittest.skipUnless(os.environ.get('UGSO_TEST_MARIADB_PORT'),'local synthetic MariaDB not configured')
class MariaDBDeletionTests(DeletionCases,unittest.TestCase):
    def setUp(self):
        import pymysql
        self.name='ugso_delete_test_'+uuid.uuid4().hex[:12]
        self.port=int(os.environ['UGSO_TEST_MARIADB_PORT'])
        self.con=pymysql.connect(host='127.0.0.1',port=self.port,user='root',autocommit=False)
        with self.con.cursor() as cursor:
            cursor.execute(f'CREATE DATABASE `{self.name}` CHARACTER SET utf8mb4')
        self.con.select_db(self.name)
        seed(self.con,True)
        self.db=Db(self.con,True)
    def tearDown(self):
        self.con.rollback()
        with self.con.cursor() as cursor:cursor.execute(f'DROP DATABASE `{self.name}`')
        self.con.close()

    @unittest.skipUnless(os.environ.get('UGSO_TEST_MARIADB_BIN'),'local dump/client not configured')
    def test_dump_restores_every_value_after_all_supported_deletions(self):
        before=self.snapshot()
        binaries=Path(os.environ['UGSO_TEST_MARIADB_BIN'])
        common=['--no-defaults','--host=127.0.0.1',f'--port={self.port}','--user=root']
        dump=subprocess.run([str(binaries/'mariadb-dump.exe'),*common,'--single-transaction','--skip-lock-tables',self.name],capture_output=True,check=True).stdout
        for table,name in [('events','call_service'),('statistics','sensor.ugso_test'),('statistics_short_term','sensor.ugso_test'),('states_attribute','sensor.ugso_test')]:
            kern.loesche(self.db,table,[name],10**10,100)
        self.assertNotEqual(self.snapshot(),before)
        restored=self.name+'_restored'
        with self.con.cursor() as cursor:cursor.execute(f'CREATE DATABASE `{restored}`')
        try:
            subprocess.run([str(binaries/'mariadb.exe'),*common,restored],input=dump,capture_output=True,check=True)
            self.con.select_db(restored)
            self.assertEqual(self.snapshot(),before)
        finally:
            self.con.rollback()
            self.con.select_db(self.name)
            with self.con.cursor() as cursor:cursor.execute(f'DROP DATABASE `{restored}`')
