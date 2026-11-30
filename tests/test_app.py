"""HTTP and plan checks without Supervisor or a Home Assistant connection."""
import asyncio
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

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
