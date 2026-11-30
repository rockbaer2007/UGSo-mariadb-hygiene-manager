"""Exercise temporary controller without network, credentials or production data."""
import importlib.util
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

source = Path(__file__).resolve().parents[1]/'scripts/full-analysis-test.py'
spec = importlib.util.spec_from_file_location('full_test_controller',source)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ControllerTests(unittest.TestCase):
    def test_existing_key_is_read_from_only_own_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            nested = io.BytesIO()
            secret = b'K'*40
            with tarfile.open(fileobj=nested,mode='w:gz') as archive:
                entry=tarfile.TarInfo('data/schluessel.txt');entry.size=len(secret)
                archive.addfile(entry,io.BytesIO(secret))
            path=Path(tmp)/'own.tar'
            with tarfile.open(path,'w') as outer:
                data=nested.getvalue();entry=tarfile.TarInfo(module.SLUG+'.tar.gz');entry.size=len(data)
                outer.addfile(entry,io.BytesIO(data))
            self.assertEqual(module.backup_key(path),'K'*40)

    def test_only_regular_budget_pause_may_resume(self):
        self.assertEqual(module.verdict({'fehler':module.BUDGET_MESSAGE},None),'pause')
        self.assertEqual(module.verdict({'attribut_analyse_zeit':20},10),'complete')
        for status in ({'fehler':'SQL error'}, {}, {'attribut_analyse_zeit':10},
                       {'laeuft':True,'job':'loeschen'}):
            with self.assertRaises(RuntimeError):module.verdict(status,10)

    def test_api_and_credential_destination_are_pinned(self):
        c=module.Controller('unused')
        for args in [(module.BASE,'/api/auto/loeschlauf',{}),
                     ('http://other-host','/api/auto/status',None)]:
            with self.assertRaises(ValueError):c.request(*args,app=True)
        with self.assertRaises(ValueError):
            c.supervisor('/addons/core_mariadb/stop',{})

    def run_fake(self, statuses, expected_version='0.1.6'):
        class Fake(module.Controller):
            def __init__(self, folder):
                super().__init__(folder,expected_version=expected_version)
                self.options={'db_passwort':'DO-NOT-LOG','attribut_analyse_freigegeben':False,
                              'analyse_automatisch':False,'loeschen_freigegeben':False,'automatik_freigegeben':False}
                self.calls=[];self.statuses=iter(statuses)
            def supervisor(self,path,body=None,raw=False):
                self.calls.append((path,body))
                if path.endswith('/info'):return {'version':expected_version,'state':'started','options':dict(self.options)}
                if path.endswith('/options'):self.options=dict(body['options'])
                if path.endswith('/logs'):return ''
                return {}
            def backup(self,name):self.calls.append(('backup',None));return 'test'
            def wait_ready(self):return {}
            def monitor(self,begin):pass
            def app(self,path,body=None):
                self.calls.append((path,body))
                if body is not None:return {'gestartet':True}
                return next(self.statuses)
        with tempfile.TemporaryDirectory() as tmp, patch.object(module,'backup_key',return_value='K'*40), patch.object(module.time,'sleep'), redirect_stdout(io.StringIO()) as output:
            c=Fake(Path(tmp)/'new-test')
            c.run()
            saved=json.loads((c.folder/'progress.json').read_text())
            self.assertNotIn('DO-NOT-LOG',json.dumps(saved)+output.getvalue())
            self.assertFalse(c.options['attribut_analyse_freigegeben'])
            self.assertFalse(c.options['loeschen_freigegeben'])
            return saved,c.calls

    def test_budget_pause_resumes_then_complete_restores_options(self):
        saved,calls=self.run_fake([{}, {'fehler':module.BUDGET_MESSAGE}, {'attribut_analyse_zeit':20}])
        self.assertEqual(saved['result'],'complete')
        self.assertEqual(saved['segments'],2)
        self.assertTrue(saved['other_options_preserved'])
        self.assertEqual(sum(path=='/api/auto/attribut_analyse' for path,_ in calls),2)

    def test_unknown_failure_stops_and_restores_options_without_retry(self):
        saved,calls=self.run_fake([{}, {'fehler':'unexpected SQL failure'}])
        self.assertEqual(saved['result'],'stopped')
        self.assertEqual(saved['segments'],1)
        self.assertFalse(any('loesch' in path or 'purge' in path for path,_ in calls))

    def test_explicit_017_target_completes_and_restores_permissions(self):
        saved,calls=self.run_fake([{}, {'attribut_analyse_zeit':20}],expected_version='0.1.7')
        self.assertEqual(saved['version'],'0.1.7')
        self.assertEqual(saved['result'],'complete')
        self.assertTrue(saved['other_options_preserved'])
