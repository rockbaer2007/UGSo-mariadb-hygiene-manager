"""Loopback-only UI preview with synthetic SQLite Recorder data and no HA calls.

It intentionally disables scheduling, discovery and all deletion entry points.
Use the MariaDB test suite separately for real server coverage.
"""
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'ugso_mariadb_hygiene/app'),str(ROOT/'tests')]
from fixtures import seed


def run():
    with tempfile.TemporaryDirectory(prefix='ugso-hygiene-preview-') as tmp:
        base=Path(tmp)
        os.environ['DBH_DATA']=tmp
        source=str(base/'recorder.db')
        con=sqlite3.connect(source);seed(con);con.close()
        (base/'options.json').write_text(json.dumps({'db_typ':'sqlite','db_pfad':source,'loeschen_freigegeben':False,'purge_keep_days':3650}))
        import main
        from aiohttp import web
        main.HA_CONFIG=str(base/'ha');Path(main.HA_CONFIG).mkdir()
        storage=Path(main.HA_CONFIG)/'.storage';storage.mkdir()
        (storage/'core.entity_registry').write_text(json.dumps({'data':{'entities':[{'entity_id':'sensor.ugso_test','platform':'demo'}],'deleted_entities':[]}}))
        (Path(main.HA_CONFIG)/'configuration.yaml').write_text('recorder:\n  purge_keep_days: 3650\n  auto_purge: false\n  auto_repack: false\n')
        main.ENTITY_REGISTRY=str(base/'ha/.storage/core.entity_registry')
        main._ha_version=lambda:'2026.11.3'
        main._integration_abfragen=lambda:None
        main.loeschen.integration_dienste=lambda *args:set()
        main.loeschen.backup_laeuft=lambda *args:(False,None)
        main.analyse.hole_zustaende=lambda *args: [{'entity_id':'sensor.ugso_test','state':'10','attributes':{'unit_of_measurement':'W','friendly_name':'UGSo Test'}}]
        main._analyse_sync()
        main.analyse.attribut_analyse(source, main.ATTR)
        app=main.erstelle_app();app.on_startup.clear()
        print('Local synthetic preview: http://127.0.0.1:4189/ — no Home Assistant connection.',flush=True)
        web.run_app(app,host='127.0.0.1',port=4189,access_log=None)


if __name__=='__main__':run()
