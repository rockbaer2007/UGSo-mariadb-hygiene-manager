"""Test the exact Recorder SQLAlchemy adapter on a local MariaDB transaction."""
import ast
from dataclasses import dataclass
from contextlib import contextmanager
import io
import json
import logging
import os
from pathlib import Path
import sys
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from sqlalchemy import URL, create_engine, text, event
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

import test_delete_transactions as transactions

kern=transactions.kern

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'ugso_mariadb_hygiene/app'))
import loeschen

tree=ast.parse((ROOT/'custom_components/ugso_mariadb_hygiene/__init__.py').read_text(encoding='utf-8'))
namespace={'text':text}
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='_Db'],type_ignores=[]),'<real-recorder-adapter>','exec'),namespace)
Adapter=namespace['_Db']


class AppDispatchTests(unittest.TestCase):
    def test_short_term_preview_sends_only_readonly_request(self):
        guard={'erwarteter_host':'core-mariadb','erwartete_db':'test','erwarteter_server':42}
        @contextmanager
        def response(request,timeout):
            data=json.loads(request.data)
            self.assertEqual(data,dict(tabelle='statistics_short_term',namen=['sensor.test'],
                max_zeilen=1,alle=False,mit_meta=False,nur_zaehlen=True,vor_ts=100.0,**guard))
            yield io.BytesIO(b'{"service_response":{"vorher":9,"geloescht":0,"rest":9,"unbekannt":[]}}')
        with patch.object(loeschen,'integration_dienste',return_value={'purge'}), \
             patch.object(loeschen.datenbank,'schutzdaten',return_value=guard), \
             patch.object(loeschen.urllib.request,'urlopen',side_effect=response), \
             patch.object(loeschen.time,'sleep'):
            result=loeschen.zaehlvorschau_kurz('sensor.test',100,'synthetic')
        self.assertTrue(result['nur_zaehlen']);self.assertEqual(result['ergebnis']['vorher'],9)

    def test_preview_rejects_bad_selection_before_network(self):
        with patch.object(loeschen,'integration_dienste') as services:
            for name,cutoff in [('',100),('sensor.*',100),(' sensor.test',100),
                                ('sensor.test',True),('sensor.test',float('nan')),
                                ('sensor.test',float('inf')),('sensor.test',time.time()+100)]:
                with self.subTest(name=name,cutoff=cutoff),self.assertRaises(loeschen.LoeschFehler):
                    loeschen.zaehlvorschau_kurz(name,cutoff,'synthetic')
            services.assert_not_called()

    def test_disabled_integration_never_dispatches_preview(self):
        with patch.object(loeschen,'integration_dienste',return_value=set()), \
             patch.object(loeschen,'rufe_dienst_b') as dispatch:
            with self.assertRaises(loeschen.LoeschFehler):loeschen.zaehlvorschau_kurz('sensor.test',100,'synthetic')
            dispatch.assert_not_called()

    def test_preview_refuses_inconsistent_response_without_retry(self):
        with patch.object(loeschen,'integration_dienste',return_value={'purge'}), \
             patch.object(loeschen,'rufe_dienst_b') as dispatch:
            for result in [{'vorher':2,'geloescht':1,'rest':1},
                           {'vorher':2,'geloescht':0,'rest':1},
                           {'vorher':2,'geloescht':0,'rest':2,'event_data_geloescht':1},
                           {'vorher':0,'geloescht':0,'rest':0,'unbekannt':['sensor.test']}]:
                dispatch.reset_mock();dispatch.return_value=result
                with self.assertRaises(loeschen.LoeschFehler):loeschen.zaehlvorschau_kurz('sensor.test',100,'synthetic')
                dispatch.assert_called_once()

    def test_mariadb_dispatch_caps_packet_and_pauses_outside_recorder(self):
        guard={'erwarteter_host':'core-mariadb','erwartete_db':'test','erwarteter_server':42}
        @contextmanager
        def response(request,timeout):
            self.assertEqual(json.loads(request.data)['max_zeilen'],500)
            self.assertEqual(json.loads(request.data)['erwartete_db'],'test')
            yield io.BytesIO(b'{"service_response":{"geloescht":500}}')
        with patch.object(loeschen.datenbank,'schutzdaten',return_value=guard),patch.object(loeschen.urllib.request,'urlopen',side_effect=response),patch.object(loeschen.time,'sleep') as pause:
            result=loeschen.rufe_dienst_b('kurz','sensor.test',1,False,False,100000,'synthetic')
        self.assertEqual(result,{'geloescht':500})
        pause.assert_called_once_with(0.5)


@unittest.skipUnless(os.environ.get('UGSO_TEST_MARIADB_PORT'),'local synthetic MariaDB not configured')
class RecorderAdapterTests(unittest.TestCase):
    def test_app_preview_runs_real_task_and_sql_without_writes(self):
        tree=ast.parse((ROOT/'custom_components/ugso_mariadb_hygiene/__init__.py').read_text(encoding='utf-8'))
        recorded=[];cache=unittest.mock.Mock()
        @contextmanager
        def session_scope(session):
            with session:
                try:
                    yield session
                    session.commit()
                except Exception:
                    session.rollback();raise
        ns={'dataclass':dataclass,'RecorderTask':object,'time':time,'TAG':86400,
            '_LOGGER':logging.getLogger('test_app_count_bridge'),'kern':kern,'_Db':Adapter,
            'SupportedDialect':SimpleNamespace(MYSQL='mysql'),'session_scope':session_scope,
            '_cache_bereinigen':cache,'rec_statistics':SimpleNamespace(clear_statistics=cache)}
        nodes=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0)]
        nodes += [n for n in tree.body if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in ('PurgeTask','_setze')]
        exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<actual-recorder-task>','exec'),ns)
        event.listen(self.engine,'before_cursor_execute',lambda con,cur,sql,*a:recorded.append(sql))
        with Session(self.engine) as s:
            before=s.execute(text('SELECT * FROM statistics_short_term ORDER BY id')).all()
        recorded.clear()
        @contextmanager
        def response(request,timeout):
            data=json.loads(request.data);self.assertTrue(data['nur_zaehlen'])
            values=[]
            future=SimpleNamespace(done=lambda:False,set_result=values.append,
                set_exception=lambda error:(_ for _ in ()).throw(error))
            hass=SimpleNamespace(loop=SimpleNamespace(call_soon_threadsafe=lambda fn,*args:fn(*args)))
            instance=SimpleNamespace(dialect_name='mysql',get_session=lambda:Session(self.engine))
            ns['PurgeTask'](hass,data,future).run(instance)
            yield io.BytesIO(json.dumps({'service_response':values[0]}).encode())
        guard={'erwarteter_host':'127.0.0.1','erwartete_db':self.name,'erwarteter_server':42}
        with patch.object(loeschen,'integration_dienste',return_value={'purge'}), \
             patch.object(loeschen.datenbank,'schutzdaten',return_value=guard), \
             patch.object(loeschen.urllib.request,'urlopen',side_effect=response), \
             patch.object(loeschen.time,'sleep'):
            result=loeschen.zaehlvorschau_kurz('sensor.ugso_test',time.time(),'synthetic')
        self.assertEqual(result['ergebnis']['vorher'],4)
        self.assertEqual(result['ergebnis']['geloescht'],0);cache.assert_not_called()
        self.assertTrue(recorded)
        for sql in recorded:
            self.assertTrue(sql.startswith('SET STATEMENT max_statement_time=5, innodb_lock_wait_timeout=2 FOR SELECT '),sql)
        with Session(self.engine) as s:
            self.assertEqual(s.execute(text('SELECT * FROM statistics_short_term ORDER BY id')).all(),before)

    def setUp(self):
        # Reuse only the isolated fixture lifecycle, not inherited test cases.
        transactions.MariaDBDeletionTests.setUp(self)
        self.engine=create_engine(URL.create('mysql+pymysql',username='root',host='127.0.0.1',port=self.port,database=self.name))
    def tearDown(self):
        self.engine.dispose()
        transactions.MariaDBDeletionTests.tearDown(self)

    def test_actual_adapter_select_delete_commit_and_scoped_settings(self):
        with Session(self.engine) as session:
            db=Adapter(session,mariadb=True)
            original=session.execute(text('SELECT @@max_statement_time, @@innodb_lock_wait_timeout')).one()
            self.assertEqual(tuple(db.query('SELECT @@max_statement_time, @@innodb_lock_wait_timeout')[0]),(5.0,2))
            result=kern.loesche(db,'events',['call_service'],10**10,2)
            self.assertEqual(result['geloescht'],2)
            self.assertEqual(tuple(session.execute(text('SELECT @@max_statement_time, @@innodb_lock_wait_timeout')).one()),tuple(original))
            self.assertEqual(db.query('SELECT COUNT(*) FROM events')[0][0],2)

    def test_statement_timeout_without_persisting_setting(self):
        with Session(self.engine) as session:
            db=Adapter(session,mariadb=True)
            before=time.monotonic()
            with self.assertRaises(OperationalError):db.query('SELECT SLEEP(6)')
            self.assertLess(time.monotonic()-before,9)
            session.rollback()
            self.assertEqual(session.execute(text('SELECT @@max_statement_time')).scalar(),0)

    def test_lock_timeout_rolls_back_current_delete(self):
        self.db.execute('UPDATE events SET time_fired_ts=time_fired_ts WHERE event_id=1')
        try:
            with Session(self.engine) as session:
                db=Adapter(session,mariadb=True)
                before=time.monotonic()
                with self.assertRaises(OperationalError):
                    kern.loesche(db,'events',['call_service'],10**10,2)
                session.rollback()
                self.assertLess(time.monotonic()-before,6)
        finally:
            self.con.rollback()
        self.assertEqual(self.db.query('SELECT COUNT(*) FROM events')[0][0],4)
