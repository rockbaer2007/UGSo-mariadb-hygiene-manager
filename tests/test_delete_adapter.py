"""Test the exact Recorder SQLAlchemy adapter on a local MariaDB transaction."""
import ast
from contextlib import contextmanager
import io
import json
import os
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import patch

from sqlalchemy import URL, create_engine, text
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
