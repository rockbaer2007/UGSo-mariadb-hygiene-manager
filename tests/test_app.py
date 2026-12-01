"""HTTP and plan checks without Supervisor or a Home Assistant connection."""
import asyncio
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch, AsyncMock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'ugso_mariadb_hygiene/app'))
from aiohttp.test_utils import TestClient, TestServer
import main
import analyse
import datenbank
import probelauf
import regeln
from fixtures import seed


class AppTests(unittest.IsolatedAsyncioTestCase):
    async def test_preview_remains_ingress_only_even_with_app_key(self):
        request=SimpleNamespace(path='/api/loeschen/zaehlvorschau',remote='192.0.2.1',
                                headers={'X-DBH-Schluessel':'synthetic'})
        handler=AsyncMock()
        response=await main.nur_ingress(request,handler)
        self.assertEqual(response.status,403);handler.assert_not_called()

    async def test_recorder_preview_works_with_deletion_disabled_without_worker(self):
        result={'nur_zaehlen':True,'ergebnis':{'vorher':9,'geloescht':0,'rest':9}}
        with patch.object(main.loeschen,'zaehlvorschau_kurz',return_value=result) as preview, \
             patch.object(main,'_starte_lauf') as start:
            response=await self.client.post('/api/loeschen/zaehlvorschau',json={'name':'sensor.test','vor_ts':100})
            self.assertEqual(response.status,200);self.assertEqual(await response.json(),result)
            preview.assert_called_once();start.assert_not_called()
        self.assertFalse(main.optionen().get('loeschen_freigegeben'))

    async def test_preview_cannot_accept_write_fields_or_run_during_job(self):
        with patch.object(main.loeschen,'zaehlvorschau_kurz') as preview:
            for extra in ({'nur_zaehlen':False},{'alle':True},{'max_zeilen':500},{'tabelle':'events'}):
                response=await self.client.post('/api/loeschen/zaehlvorschau',json={'name':'sensor.test','vor_ts':100,**extra})
                self.assertEqual(response.status,400)
            main.Z.job={'art':'analyse'}
            response=await self.client.post('/api/loeschen/zaehlvorschau',json={'name':'sensor.test','vor_ts':100})
            self.assertEqual(response.status,409);preview.assert_not_called()

    async def test_preview_does_not_expose_transport_errors(self):
        with patch.object(main.loeschen,'zaehlvorschau_kurz',side_effect=RuntimeError('sensitive-test-token')):
            response=await self.client.post('/api/loeschen/zaehlvorschau',json={'name':'sensor.test','vor_ts':100})
            self.assertEqual(response.status,502)
            self.assertNotIn('sensitive-test-token',await response.text())

    async def asyncSetUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.base=Path(self.tmp.name)
        self.db=str(self.base/'recorder.db')
        con=sqlite3.connect(self.db);seed(con);con.close()
        self.paths={k:str(self.base/name) for k,name in {
            'DATA':'data','OPTIONEN_PFAD':'options.json','CACHE':'cache.db','ATTR':'attributes.db',
            'ZUWACHS':'growth.db','BESTAND':'stock.db','STRUKTUR':'structure.db','REGELN':'rules.json',
            'HALTEN':'hold.json','UNBENUTZT_HALTEN':'unused.json','HA_CONFIG':'ha','SICHERUNGEN':'backups',
            'LAEUFE':'runs','BERICHT':'report.json','BERICHT_BASIS':'basis.json','BERICHT_STAENDE':'reports'}.items()}
        (self.base/'ha').mkdir()
        (self.base/'options.json').write_text(json.dumps({'db_typ':'sqlite','db_pfad':self.db,'db_passwort':'never-return-this','loeschen_freigegeben':False}))
        self.patches=[patch.object(main,k,v) for k,v in self.paths.items()]
        self.patches += [patch.dict(os.environ,{'DBH_DATA':self.tmp.name}),
            patch.object(main,'_integration_abfragen',lambda:None),patch.object(main,'_ha_version',lambda:'2026.11.3'),
            patch.object(main.loeschen,'integration_dienste',lambda *a:set()),
            patch.object(main.loeschen,'backup_laeuft',lambda *a:(False,None))]
        for p in self.patches:p.start()
        self.patches.append(patch.object(main,'Z',main.Zustand()))
        self.patches[-1].start()
        analyse.analyse(self.db,main.CACHE,[],set(),set(),3650,struktur_pfad=main.STRUKTUR)
        analyse.attribut_analyse(self.db,main.ATTR)
        app=main.erstelle_app();app.on_startup.clear()
        self.client=TestClient(TestServer(app));await self.client.start_server()

    async def asyncTearDown(self):
        await self.client.close()
        for p in reversed(self.patches):p.stop()
        self.tmp.cleanup()

    async def test_status_has_no_password(self):
        response=await self.client.get('/api/status')
        self.assertEqual(response.status,200)
        text=await response.text()
        self.assertNotIn('never-return-this',text)
        self.assertNotIn('db_passwort',text)

    async def test_job_elapsed_uses_server_monotonic_clock(self):
        main.Z.job = {'art': 'attribute', 'start': 99999999999}
        main.Z.job_monoton = 100
        with patch.object(main, '_monotonic', return_value=112.5):
            data = await (await self.client.get('/api/status')).json()
        self.assertEqual(data['job']['dauer_s'], 12.5)
        self.assertEqual(data['job']['start'], 99999999999)
        self.assertNotIn('dauer_s', main.Z.job)

    async def test_readonly_connection_test(self):
        response=await self.client.post('/api/database/test',json={})
        self.assertEqual(response.status,200)
        result=await response.json()
        self.assertTrue(result['read_only'])
        self.assertEqual(result['schema'],53)

    async def test_connection_reports_empty_database_without_initializing_it(self):
        empty = str(self.base/'empty-recorder.db')
        sqlite3.connect(empty).close()
        before = Path(empty).read_bytes()
        with patch.object(main, 'optionen', return_value={'db_typ':'sqlite','db_pfad':empty}):
            response = await self.client.post('/api/database/test', json={})
            result = await response.json()
        self.assertEqual(response.status,409)
        self.assertTrue(result['connected'])
        self.assertFalse(result['schema_ready'])
        self.assertTrue(result['read_only'])
        self.assertEqual(set(result['fehlende_tabellen']),datenbank.RECORDER_TABELLEN)
        self.assertIn('Recorder-Schema',result['fehler'])
        self.assertEqual(Path(empty).read_bytes(),before)

    async def test_connection_reports_missing_table_without_authentication_error(self):
        con=sqlite3.connect(self.db);con.execute('DROP TABLE statistics_short_term');con.close()
        response=await self.client.post('/api/database/test',json={})
        result=await response.json()
        self.assertEqual(response.status,409)
        self.assertTrue(result['connected'])
        self.assertEqual(result['fehlende_tabellen'],['statistics_short_term'])
        self.assertNotIn('Passwort',result['fehler'])

    async def test_connection_reports_missing_schema_marker(self):
        con=sqlite3.connect(self.db);con.execute('DELETE FROM schema_changes');con.commit();con.close()
        result=await (await self.client.post('/api/database/test',json={})).json()
        self.assertTrue(result['connected'])
        self.assertFalse(result['schema_ready'])
        self.assertIsNone(result['schema'])
        self.assertEqual(result['fehlende_tabellen'],[])

    async def test_connection_failure_never_exposes_driver_credentials(self):
        with patch.object(main.datenbank,'verbindungsstatus',side_effect=RuntimeError('never-return-this')):
            response=await self.client.post('/api/database/test',json={})
            self.assertEqual(response.status,400)
            self.assertNotIn('never-return-this',await response.text())

    async def test_cancel_route_does_not_stop_unrelated_jobs(self):
        response = await self.client.post('/api/analyse/abbrechen', json={})
        self.assertEqual(response.status, 409)
        main.Z.job = {'art': 'loeschen'}
        response = await self.client.post('/api/analyse/abbrechen', json={})
        self.assertEqual(response.status, 409)
        self.assertEqual(main.Z.job['art'], 'loeschen')

    async def test_preserved_structure_endpoint(self):
        response=await self.client.get('/api/struktur')
        self.assertEqual(response.status,200)
        data=await response.json();self.assertEqual(data['stand']['zeilen']['states'],5)

    async def test_shell_and_static_assets(self):
        for path in ['/','/assets/ugso.js','/assets/ugso.css']:
            response=await self.client.get(path);self.assertEqual(response.status,200,path)
        html=await (await self.client.get('/')).text()
        for tab in ['dash','ana','ent','events','lts','opt','regeln','loeschen','protokoll','probe','hilfe']:
            self.assertIn(f'data-tab="{tab}"',html)

    async def test_integration_route_requires_key(self):
        response=await self.client.get('/api/auto/status')
        self.assertEqual(response.status,403)

    async def test_preview_never_changes_source(self):
        rules=regeln.lade(main.REGELN,main.VORLAGE)
        result=probelauf.rechne(main.CACHE,main.ATTR,rules)
        self.assertIsInstance(result,dict)
        con=sqlite3.connect(self.db)
        self.assertEqual(con.execute('SELECT COUNT(*) FROM states').fetchone()[0],5)
        con.close()

    async def test_disabled_manual_deletion_never_starts_worker(self):
        with patch.object(main,'_starte_lauf') as start, patch.dict(os.environ,{'SUPERVISOR_TOKEN':'synthetic-test-only'}):
            response=await self.client.post('/api/loeschen/start',json={})
            self.assertEqual(response.status,409)
            self.assertIn('Hauptschalter aus',(await response.json())['fehler'])
            start.assert_not_called()
        con=sqlite3.connect(self.db)
        self.assertEqual(con.execute('SELECT COUNT(*) FROM states').fetchone()[0],5)
        con.close()


if __name__=='__main__':unittest.main()
