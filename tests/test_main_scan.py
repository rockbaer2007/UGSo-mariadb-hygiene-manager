"""Independent GROUP BY parity, cancellation and bounded main-analysis SQL."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ugso_mariadb_hygiene/app'))
import analyse
import datenbank
import haupt_scan
import lastschutz
from fixtures import seed


class Recorder:
    """SQL-executing synthetic Recorder; no mock answers for aggregate data."""
    dialect = 'mariadb'

    def __init__(self, path):
        self.db = sqlite3.connect(f'file:{path}?mode=ro', uri=True)
        self.queries = []
        self.server = 42
        self.fail_page = False

    def execute(self, sql, params=()):
        self.queries.append((sql, params))
        if sql == 'SELECT @@server_id':
            return datenbank.Ergebnis([(self.server,)])
        if self.fail_page and 'ORDER BY state_id LIMIT' in sql:
            self.fail_page = False
            raise sqlite3.DatabaseError('MariaDB query failed (error 1969); no Recorder data was changed.')
        return self.db.execute(sql, params)

    def close(self):
        self.db.close()

    abort = close


class MainScanTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = str(Path(self.tmp.name) / 'recorder.db')
        self.cache = str(Path(self.tmp.name) / 'cache.db')
        self.now = 1800000000.0
        self.abschnitte = [[0, self.now-5*86400, 3600], [self.now-5*86400, self.now+86400, 7200]]
        with closing(sqlite3.connect(self.path)) as db:
            seed(db)
            # IDs deliberately sparse and unrelated to timestamp order; include
            # NULLs and ID zero, orphan metadata/types and future timestamps.
            db.execute('INSERT INTO states(state_id,metadata_id,last_updated_ts) VALUES (0,1,?)', (self.now,))
            for table, (pk, ts) in list(haupt_scan.TABLES.items())[:4]:
                mid = 'event_type_id' if table == 'events' else 'metadata_id'
                db.executemany(f'INSERT INTO {table}({pk},{mid},{ts}) VALUES (?,?,?)',
                    [(10+i*3, None if i%7 == 0 else 999 if i%5 == 0 else 1,
                      None if i%11 == 0 else self.now + ((i%19)-15)*86400 + (i%3)*120)
                     for i in range(130)])
            db.commit()
        self.ha = Recorder(self.path)
        self.block_patch = patch.object(haupt_scan, 'BLOCK', 7)
        self.block_patch.start()

    def tearDown(self):
        self.ha.close()
        self.block_patch.stop()
        self.tmp.cleanup()

    def new(self, cache=None):
        return haupt_scan.HauptScan(self.ha, cache or self.cache, self.now, self.abschnitte, {})

    def expected(self, table):
        pk, ts = haupt_scan.TABLES[table]
        if table == 'events':
            query = (f'SELECT t.event_type,{analyse.tag_sql("e."+ts, self.abschnitte)},COUNT(*) '
                     'FROM events e JOIN event_types t ON e.event_type_id=t.event_type_id GROUP BY 1,2')
        else:
            query = (f'SELECT metadata_id,{analyse.tag_sql(ts, self.abschnitte)},COUNT(*),MIN({ts}),MAX({ts}) '
                     f'FROM {table} GROUP BY 1,2')
        return {tuple(row[:2]): tuple(row[2:]) for row in self.ha.db.execute(query)}

    def assert_groups(self, scan, table):
        actual = scan.gruppen(table, analyse.tag_sql)
        self.assertEqual(len(actual), len({row[:2] for row in actual}))
        self.assertEqual({row[:2]: row[2:] for row in actual}, self.expected(table))

    def test_all_tables_match_grouping_and_every_recorder_page_is_bounded(self):
        with closing(self.new()) as scan:
            for table in list(haupt_scan.TABLES)[:4]:
                self.assert_groups(scan, table)
            recent = self.ha.db.execute('SELECT COUNT(*) FROM events WHERE time_fired_ts>=?',
                                      (self.now-7*86400,)).fetchone()[0]
            self.assertEqual(int(scan.info['events_recent']), recent)
            self.assertEqual(scan.anzahl('state_attributes'), 2)
            self.assertEqual(scan.anzahl('event_data'), 1)
        pages = [(sql, params) for sql, params in self.ha.queries if ' LIMIT ?' in sql]
        self.assertGreater(len(pages), 60)
        for sql, params in pages:
            self.assertNotIn('GROUP BY', sql)
            self.assertNotIn('OFFSET', sql)
            self.assertIn('>? AND ', sql)
            self.assertEqual(params[-1], 7)

    def test_cancel_before_or_after_page_commit_resumes_exactly_once(self):
        for stop_at in (2, 4):
            with self.subTest(stop_at=stop_at):
                cache = self.cache + str(stop_at)
                calls = 0
                def stop():
                    nonlocal calls
                    calls += 1
                    if calls == stop_at:
                        raise lastschutz.AnalyseGestoppt('synthetic stop')
                with closing(self.new(cache)) as scan, patch.object(haupt_scan, 'pruefen', side_effect=stop):
                    with self.assertRaises(lastschutz.AnalyseGestoppt):
                        scan.gruppen('states', analyse.tag_sql)
                with closing(self.new(cache)) as scan:
                    self.assert_groups(scan, 'states')
                    self.assertEqual(scan.resumed, stop_at == 4)

    def test_upper_bound_excludes_inserts_until_next_completed_scan(self):
        with closing(self.new()) as scan:
            with closing(sqlite3.connect(self.path)) as db:
                db.execute('INSERT INTO states(state_id,metadata_id,last_updated_ts) VALUES (99999,1,?)', (self.now,))
                db.commit()
            first = sum(row[2] for row in scan.gruppen('states', analyse.tag_sql))
        with closing(self.new()) as scan:
            self.assertEqual(sum(row[2] for row in scan.gruppen('states', analyse.tag_sql)), first)
            scan.fertig()
        with closing(self.new()) as scan:
            self.assertEqual(sum(row[2] for row in scan.gruppen('states', analyse.tag_sql)), first+1)

    def test_identity_change_and_expired_checkpoint_start_fresh(self):
        for expired in (False, True):
            with self.subTest(expired=expired):
                with closing(self.new()) as scan:
                    scan.gruppen('states', analyse.tag_sql)
                    if expired:
                        with scan.local:
                            scan._speichern(started=self.now-86401)
                    else:
                        self.ha.server += 1
                with closing(self.new()) as scan:
                    self.assertFalse(scan.resumed)
                    self.assert_groups(scan, 'states')

    def test_timed_out_page_keeps_checkpoint_and_reduces_next_page_size(self):
        with patch.object(haupt_scan, 'BLOCK', 1000):
            self.ha.fail_page = True
            with closing(self.new()) as scan:
                with self.assertRaisesRegex(lastschutz.AnalyseGestoppt, 'Prüfpunkt erhalten'):
                    scan.gruppen('states', analyse.tag_sql)
                self.assertEqual(scan.info['states_cursor'], '-1')
                self.assertEqual(scan.info['states_block'], '500')
            with closing(self.new()) as scan:
                self.assert_groups(scan, 'states')

    def test_scan_resumes_after_all_reads_before_cache_publication(self):
        Path(self.cache).write_bytes(b'old completed cache')
        with closing(self.new()) as scan:
            for table in list(haupt_scan.TABLES)[:4]:
                self.assert_groups(scan, table)
        with closing(self.new()) as scan:
            self.ha.queries.clear()
            for table in list(haupt_scan.TABLES)[:4]:
                self.assert_groups(scan, table)
            self.assertEqual(self.ha.queries, [])
            self.assertEqual(Path(self.cache).read_bytes(), b'old completed cache')
