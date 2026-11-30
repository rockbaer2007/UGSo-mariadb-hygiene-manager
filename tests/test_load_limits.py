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


class JobTests(unittest.IsolatedAsyncioTestCase):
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
