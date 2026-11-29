"""Run actual guard functions against a fake HA instance; no HA installation."""
import ast
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
import unittest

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


if __name__=='__main__':unittest.main()
