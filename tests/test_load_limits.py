import asyncio
import sys
from pathlib import Path
import threading
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ugso_mariadb_hygiene/app'))
import lastschutz
import main


class LimitTests(unittest.TestCase):
    def test_cancel_interrupts_pause_without_query(self):
        stop = threading.Event()
        limits = lastschutz.Grenzen(stop)
        stop.set()
        with self.assertRaises(lastschutz.AnalyseGestoppt):
            limits.vor_abfrage()

    def test_deadline_and_transport_cleanup_on_failure(self):
        transport = Mock(open=True)
        with self.assertRaises(lastschutz.AnalyseGestoppt):
            with lastschutz.begrenzt() as limits:
                limits.verbindungen.append(transport)
                limits.start -= 181
                limits.pruefen()
        transport.close.assert_called_once()
        self.assertIsNone(lastschutz.AKTIV.get())

    def test_attributes_require_explicit_permission(self):
        with patch.object(main, 'optionen', return_value={}), patch.object(main.analyse, 'attribut_analyse') as scan:
            with self.assertRaises(ValueError):
                main._attribut_sync()
            scan.assert_not_called()

    def test_combined_job_keeps_main_result_without_attributes(self):
        with patch.object(main, 'optionen', return_value={}), patch.object(main, '_analyse_sync', return_value={'ok': True}), patch.object(main, '_attribut_sync') as scan:
            result = main._beide_sync()
        self.assertTrue(result['analyse']['ok'])
        self.assertTrue(result['attribute']['uebersprungen'])
        scan.assert_not_called()

    def test_main_continues_after_interruptible_rest_and_restores_phase_budget(self):
        stop = Mock()
        stop.is_set.return_value = False
        stop.wait.return_value = False
        progress = {}
        with lastschutz.begrenzt(stop) as limits:
            with lastschutz.automatische_hauptanalyse(progress):
                for _ in range(3):
                    limits.start -= 181
                    limits.pruefen()
                    self.assertNotIn('pause_s', progress)
            self.assertFalse(limits.automatisch)
            limits.pruefen()
        self.assertEqual(stop.wait.call_count, 3)
        stop.wait.assert_called_with(30)

    def test_abort_during_rest_never_resumes_and_clears_pause_status(self):
        stop = Mock()
        stop.is_set.return_value = False
        def cancel(seconds):
            self.assertEqual(progress['pause_s'], 30)
            return True
        stop.wait.side_effect = cancel
        progress = {}
        with lastschutz.begrenzt(stop) as limits:
            with self.assertRaisesRegex(lastschutz.AnalyseGestoppt, 'abgebrochen'):
                with lastschutz.automatische_hauptanalyse(progress):
                    limits.start -= 181
                    limits.pruefen()
            self.assertNotIn('pause_s', progress)

    def test_sql_stop_is_not_automatically_retried(self):
        with lastschutz.begrenzt() as limits:
            with self.assertRaisesRegex(lastschutz.AnalyseGestoppt, 'SQL timeout'):
                with lastschutz.automatische_hauptanalyse({}):
                    raise lastschutz.AnalyseGestoppt('SQL timeout')
            self.assertFalse(limits.automatisch)


class JobTests(unittest.IsolatedAsyncioTestCase):
    async def wait_for_job(self):
        for _ in range(200):
            if main.Z.job is None:
                return
            await asyncio.sleep(0.01)
        self.fail('worker did not finish')

    async def test_successful_publication_after_deadline_is_not_reported_as_stopped(self):
        def worker():
            lastschutz.AKTIV.get().start -= 181
            return {'published': True}
        with patch.object(main, 'Z', main.Zustand()), patch.object(main, '_bericht_vorberechnen'):
            self.assertTrue(await main.starte_job('analyse', worker))
            await self.wait_for_job()
            self.assertTrue(main.Z.letzter_job['ok'])
            self.assertIsNone(main.Z.letzter_fehler)

    async def test_attribute_stop_keeps_completed_main_phase_explicit(self):
        with patch.object(main, 'Z', main.Zustand()), \
             patch.object(main, 'optionen', return_value={'attribut_analyse_freigegeben': True}), \
             patch.object(main, '_analyse_sync', return_value={'published': True}), \
             patch.object(main, '_attribut_sync', side_effect=lastschutz.AnalyseGestoppt('attribute budget')):
            self.assertTrue(await main.starte_job('beide'))
            await self.wait_for_job()
            self.assertFalse(main.Z.letzter_job['ok'])
            self.assertTrue(main.Z.letzter_job['analyse_fertig'])
            self.assertEqual(main.Z.letzter_job['schritt'], 'attribute')

    async def test_cancel_waits_for_worker_and_prevents_second_job(self):
        started = threading.Event()
        def worker():
            started.set()
            limits = lastschutz.AKTIV.get()
            limits.stop.wait(2)
            limits.pruefen()
        with patch.object(main, 'Z', main.Zustand()):
            self.assertTrue(await main.starte_job('analyse', worker))
            await asyncio.to_thread(started.wait, 2)
            self.assertFalse(await main.starte_job('analyse', worker))
            response = await main.analyse_abbrechen(None)
            self.assertEqual(response.status, 202)
            for _ in range(100):
                if main.Z.job is None:
                    break
                await asyncio.sleep(0.01)
            self.assertIsNone(main.Z.job)
            self.assertTrue(main.Z.letzter_job['abgebrochen'])

    async def test_startup_and_night_are_idle_by_default(self):
        with patch.object(main, 'optionen', return_value={}), patch.object(main, 'starte_job') as start, patch.object(main.asyncio, 'sleep', side_effect=asyncio.CancelledError):
            with self.assertRaises(asyncio.CancelledError):
                await main.nachtlauf()
            start.assert_not_called()
