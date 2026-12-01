"""No HA access: failure recovery of the one-shot administrative workflow."""
import importlib.util
from pathlib import Path
import unittest

spec=importlib.util.spec_from_file_location('cutover',Path(__file__).parents[1]/'scripts/recorder_cutover.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


class CutoverRecoveryTests(unittest.TestCase):
    def run_case(self,fail=None):
        calls=[]
        def action(name):
            calls.append(name)
            if name==fail:raise ValueError('injected')
        def api(path,body):action(path)
        try:module.switch(api,lambda:action('migrate'),lambda:action('write'),lambda:action('restore'),lambda:action('verify'),lambda stage:None)
        except ValueError:pass
        return calls

    def test_success_orders_migration_check_start_and_verify(self):
        self.assertEqual(self.run_case(),['/core/stop','migrate','write','/core/check','/core/start','verify'])

    def test_migration_failure_restarts_without_config_change(self):
        self.assertEqual(self.run_case('migrate'),['/core/stop','migrate','/core/start'])

    def test_partial_config_write_restores_and_restarts(self):
        self.assertEqual(self.run_case('write'),['/core/stop','migrate','write','restore','/core/start'])

    def test_config_check_failure_restores_and_restarts(self):
        calls=self.run_case('/core/check')
        self.assertEqual(calls[-2:],['restore','/core/start'])

    def test_live_check_failure_stops_restores_and_restarts(self):
        calls=self.run_case('verify')
        self.assertEqual(calls[-3:],['/core/stop','restore','/core/start'])

    def test_restore_failure_still_attempts_restart(self):
        calls=[]
        def bad():raise ValueError('injected')
        with self.assertRaises(ValueError):
            module.switch(lambda path,body:calls.append(path),lambda:None,bad,bad,lambda:None,lambda stage:None)
        self.assertEqual(calls[-1],'/core/start')
