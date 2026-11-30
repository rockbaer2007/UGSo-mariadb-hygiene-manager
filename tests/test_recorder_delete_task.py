"""Execute the real task and callbacks with fake HA services and real SQLite SQL.

This covers our Recorder glue, not a full installed Home Assistant runtime.
"""
import ast
import asyncio
from contextlib import contextmanager
from dataclasses import dataclass
import logging
from pathlib import Path
import sqlite3
import time
from types import SimpleNamespace
import unittest

from fixtures import seed
from test_delete_transactions import Db, kern

SOURCE=Path(__file__).resolve().parents[1]/'custom_components/ugso_mariadb_hygiene/__init__.py'


class RecorderTaskTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.con=sqlite3.connect(':memory:')
        seed(self.con)
        self.db=Db(self.con)
        self.events=[]
        self.attrs=[]
        self.stats=[]
        self.cleared=[]
        self.hass=SimpleNamespace(loop=asyncio.get_running_loop())
        self.instance=SimpleNamespace(hass=self.hass,dialect_name='sqlite',get_session=lambda:self.db,
            event_data_manager=SimpleNamespace(evict_purged=self.events.append),
            state_attributes_manager=SimpleNamespace(evict_purged=self.attrs.append))
        @contextmanager
        def session_scope(session):
            try:
                yield session
                session.con.commit()
            except Exception:
                session.con.rollback()
                raise
        namespace={'dataclass':dataclass,'RecorderTask':object,'time':time,'TAG':86400,
            '_LOGGER':logging.getLogger('test_delete_task'),'kern':kern,'_Db':lambda s,**kwargs:s,
            'SupportedDialect':SimpleNamespace(MYSQL='mysql'),
            'session_scope':session_scope,'rec_statistics':SimpleNamespace(
                clear_statistics=lambda instance,names:self.cleared.append(names),
                get_short_term_statistics_run_cache=lambda hass:SimpleNamespace(remove_metadata_ids=self.stats.append))}
        tree=ast.parse(SOURCE.read_text(encoding='utf-8'))
        selected=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0)]
        selected += [node for node in tree.body if isinstance(node,(ast.FunctionDef,ast.ClassDef))
                     and node.name in ('_cache_bereinigen','PurgeTask','_setze')]
        exec(compile(ast.fix_missing_locations(ast.Module(body=selected,type_ignores=[])),str(SOURCE),'exec'),namespace)
        self.task=namespace['PurgeTask']

    async def asyncTearDown(self):self.con.close()

    async def run_task(self,table='events',**options):
        data=dict(alle=False,vor_ts=time.time()+1,max_zeilen=100,nur_zaehlen=False,mit_meta=False,
                  tabelle=table,namen=['call_service' if table=='events' else 'sensor.ugso_test'])
        data.update(options)
        future=self.hass.loop.create_future()
        self.task(self.hass,data,future).run(self.instance)
        return await future

    async def test_event_cache_eviction_and_response(self):
        result=await self.run_task()
        self.assertEqual(result['event_data_geloescht'],1)
        self.assertEqual(self.events,[{1}])
        self.assertNotIn('freie_data_ids',result)

    async def test_preview_does_not_clear_any_cache_or_metadata(self):
        await self.run_task('statistics',alle=True,mit_meta=True,nur_zaehlen=True)
        self.assertEqual(self.events+self.attrs+self.stats+self.cleared,[])

    async def test_short_term_cache_cleared_for_committed_metadata_ids(self):
        await self.run_task('statistics_short_term')
        self.assertEqual(self.stats,[[1]])

    async def test_nonempty_short_term_prevents_metadata_clear(self):
        result=await self.run_task('statistics',alle=True,mit_meta=True)
        self.assertFalse(result['meta_geloescht'])
        self.assertEqual(result['meta_behalten'],['sensor.ugso_test'])
        self.assertEqual(self.cleared,[])
        self.assertEqual(self.db.query('SELECT COUNT(*) FROM statistics_short_term')[0][0],4)

    async def test_empty_both_series_allows_only_selected_metadata_clear(self):
        await self.run_task('statistics_short_term')
        result=await self.run_task('statistics',alle=True,mit_meta=True)
        self.assertTrue(result['meta_geloescht'])
        self.assertEqual(self.cleared,[['sensor.ugso_test']])

    async def test_failure_after_committed_event_batch_keeps_cache_eviction(self):
        self.db.execute('DELETE FROM events')
        self.db.execute('DELETE FROM event_data')
        self.db.insert_many('INSERT INTO event_data VALUES (?,1,?)',[(i,'test') for i in range(1,504)])
        self.db.insert_many('INSERT INTO events (event_id,event_type_id,data_id,time_fired_ts) VALUES (?,1,?,1)',[(i,i) for i in range(1,504)])
        self.con.commit()
        self.db.fail_sql=lambda sql:sql.startswith('DELETE FROM event_data') and self.db.commits==1
        with self.assertRaisesRegex(RuntimeError,'injected'):
            await self.run_task(max_zeilen=503)
        self.assertEqual(len(self.events),1)
        self.assertEqual(len(self.events[0]),500)
        self.assertEqual(self.db.query('SELECT COUNT(*) FROM events')[0][0],3)
