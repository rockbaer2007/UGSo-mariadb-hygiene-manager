"""Run actual guard functions against a fake HA instance; no HA installation."""
import ast
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock

SOURCE=Path(__file__).resolve().parents[1]/'custom_components/ugso_mariadb_hygiene/__init__.py'


class GuardTests(unittest.TestCase):
    def setUp(self):
        module=ast.parse(SOURCE.read_text(encoding='utf-8'))
        nodes=[n for n in module.body if isinstance(n,ast.FunctionDef) and n.name in ['_pruefe_ziel','_pruefe_recorder']]
        @contextmanager
        def session_scope(session):yield session
        self.instance=SimpleNamespace(dialect_name='mysql',schema_version=53,get_session=lambda:SimpleNamespace(execute=lambda sql:SimpleNamespace(one=lambda:('homeassistant',42)),get_bind=lambda:SimpleNamespace(url=SimpleNamespace(host='core-mariadb',port=3306))))
        self.namespace={'SupportedDialect':SimpleNamespace(SQLITE='sqlite',MYSQL='mysql'),
            'HomeAssistantError':RuntimeError,'DOMAIN':'ugso_mariadb_hygiene','SCHEMA_VERSION':53,
            'get_instance':lambda _:self.instance,'kompatibilitaet':SimpleNamespace(freigegeben=lambda k,v:v==53),
            'session_scope':session_scope,'text':lambda sql:sql}
        exec(compile(ast.Module(body=nodes,type_ignores=[]),str(SOURCE),'exec'),self.namespace)
        self.hass=SimpleNamespace(data={'ugso_mariadb_hygiene':{'kompat':{'von':53,'bis':53}}})

    def test_matching_mariadb_target(self):
        self.namespace['_pruefe_ziel'](self.instance,{'erwartete_db':'homeassistant','erwarteter_server':42,'erwarteter_host':'core-mariadb'})

    def test_missing_identity_refuses_deletion(self):
        with self.assertRaises(RuntimeError):self.namespace['_pruefe_ziel'](self.instance,{})

    def test_wrong_database_or_server_refuses_deletion(self):
        for target in [{'erwartete_db':'other','erwarteter_server':42,'erwarteter_host':'core-mariadb'},{'erwartete_db':'homeassistant','erwarteter_server':99,'erwarteter_host':'core-mariadb'}, {'erwartete_db':'homeassistant','erwarteter_server':42,'erwarteter_host':'other-host'}]:
            with self.assertRaises(RuntimeError):self.namespace['_pruefe_ziel'](self.instance,target)

    def test_schema_guard_remains_active(self):
        self.assertIs(self.namespace['_pruefe_recorder'](self.hass),self.instance)
        self.instance.schema_version=54
        with self.assertRaises(RuntimeError):self.namespace['_pruefe_recorder'](self.hass)

    def test_other_dialects_rejected(self):
        self.instance.dialect_name='postgresql'
        with self.assertRaises(RuntimeError):self.namespace['_pruefe_recorder'](self.hass)


class PurgeServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_mariadb_large_write_is_refused_before_queueing(self):
        tree=ast.parse(SOURCE.read_text(encoding='utf-8'))
        nodes=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0)]
        nodes += [node for node in tree.body if isinstance(node,ast.AsyncFunctionDef) and node.name=='_purge']
        instance=SimpleNamespace(dialect_name='mysql',queue_task=Mock())
        namespace={'HomeAssistantError':RuntimeError,'DOMAIN':'test','time':__import__('time'),
            'SupportedDialect':SimpleNamespace(MYSQL='mysql'),'kern':SimpleNamespace(BATCH=500),
            '_pruefe_recorder':lambda hass:instance,'_pruefe_ziel':Mock()}
        exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),str(SOURCE),'exec'),namespace)
        hass=SimpleNamespace(async_add_executor_job=AsyncMock())
        call=SimpleNamespace(data={'alle':True,'tabelle':'statistics','mit_meta':False,'nur_zaehlen':False,'max_zeilen':501})
        with self.assertRaisesRegex(RuntimeError,'500'):
            await namespace['_purge'](hass,call)
        instance.queue_task.assert_not_called()


if __name__=='__main__':unittest.main()
