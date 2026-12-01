"""One-shot, backed-up Recorder cutover on the explicitly authorized Pi 5.

Run inside its existing admin App only. No deletion, automatic retry or publication.
Core is restarted with the original configuration if migration/checks fail.
"""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import time
from types import SimpleNamespace
import urllib.parse
import urllib.request


def switch(api,migrate,write,restore,verify,progress):
    stopped=False;changed=False
    try:
        progress('stopping_core');stopped=True;api('/core/stop',{})
        progress('migrating');migrate()
        progress('configuring');changed=True;write()
        progress('checking_configuration');api('/core/check',{})
        progress('starting_core');api('/core/start',{});stopped=False
        progress('verifying_live');verify()
    except Exception:
        progress('rolling_back')
        if changed and not stopped:
            stopped=True;api('/core/stop',{})
        try:
            if changed:restore()
        finally:
            if stopped:api('/core/start',{})
        raise


def main():
    import recorder_migrate as migration
    root=Path(__file__).resolve().parent
    sys.path.insert(0,str(root/'lib'))
    import pymysql
    os.nice(10)
    job=Path('/share/ugso177-recorder-cutover-20261201')
    job.mkdir(mode=0o700,exist_ok=False)
    state={'status':'running','stage':'preflight','started':time.time()}
    def progress(stage):
        state['stage']=stage;state['updated']=time.time()
        (job/'status.json').write_text(json.dumps(state,indent=2))
        print(stage,flush=True)
    headers={'Authorization':'Bearer '+os.environ['SUPERVISOR_TOKEN'],'Content-Type':'application/json'}
    def api(path,body=None,raw=False):
        request=urllib.request.Request('http://supervisor'+path,headers=headers,data=json.dumps(body).encode() if body is not None else None,method='POST' if body is not None else 'GET')
        response=urllib.request.urlopen(request,timeout=300)
        if raw:return response.read()
        data=json.load(response)
        if path.startswith('/core/api/'):return data
        if data.get('result')!='ok':raise RuntimeError('Supervisor request failed')
        return data.get('data',{})
    info=api('/core/info')
    if info.get('version')!='2026.11.3' or info.get('machine') not in ['raspberrypi5-64','raspberrypi5']:
        raise RuntimeError('Unexpected HA target')
    proof=json.loads(Path('/config/atlas_backups/ugso177-before-recorder-migration.json').read_text())
    backup=api('/backups/'+proof['backup']+'/info')
    if backup.get('type')!='full' or time.time()-proof['time']>1800:raise RuntimeError('Fresh full backup required')
    state['backup']=proof['backup']
    app=api('/addons/local_ugso_mariadb_hygiene/info')
    if app['version']!='0.1.11' or any(app['options'].get(k) for k in ['analyse_automatisch','attribut_analyse_freigegeben','loeschen_freigegeben','automatik_freigegeben']):
        raise RuntimeError('Unexpected App permissions')
    config=Path('/config/configuration.yaml');secrets=Path('/config/secrets.yaml')
    originals={config:config.read_bytes(),secrets:secrets.read_bytes()}
    key='ugso_mariadb_recorder_url_20261201'
    if re.search(rb'^recorder\s*:',originals[config],re.M) or key.encode() in originals[secrets]:raise RuntimeError('Existing Recorder configuration must be reviewed')
    for path,raw in originals.items():
        copy=job/(path.name+'.original');copy.write_bytes(raw);copy.chmod(0o600)
    credentials=Path('/share/ugso-177-mariadb-credentials.json')
    password=json.loads(credentials.read_text())['recorder']
    def db():return pymysql.connect(host='core-mariadb',port=3306,user='homeassistant',password=password,database='homeassistant',charset='utf8mb4',autocommit=False,connect_timeout=10,read_timeout=30)
    check=db()
    try:
        with check.cursor() as cur:
            cur.execute('SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=DATABASE()')
            if cur.fetchone()[0]:raise RuntimeError('MariaDB target is not empty')
    finally:check.close()
    source=job/'final-recorder.db';manifest=root/'schema.json';manifest_sha=hashlib.sha256(manifest.read_bytes()).hexdigest()
    if manifest_sha!='e8b04a5266688c97c98ee7744e65e15d4026a48a8ae41a6444955d4a1872f422':raise RuntimeError('Schema manifest changed')
    def migrate():
        live=sqlite3.connect('file:/config/home-assistant_v2.db?mode=ro',uri=True);copy=sqlite3.connect(source)
        try:live.backup(copy,pages=128,sleep=.02)
        finally:copy.close();live.close()
        source_sha=hashlib.sha256(source.read_bytes()).hexdigest()
        migration.run(SimpleNamespace(source=source,source_sha=source_sha,manifest=manifest,manifest_sha=manifest_sha,report=job/'migration.json',lib=root/'lib',host='core-mariadb',port=3306,database='homeassistant',user='homeassistant',credentials=credentials,pause=.1,verify_only=False))
        state['source_sha256']=source_sha
    def atomic(path,data):
        temp=path.with_name(path.name+'.ugso-migration-tmp')
        with temp.open('xb') as handle:handle.write(data)
        temp.chmod(path.stat().st_mode & 0o777);os.replace(temp,path)
    def write():
        if any(path.read_bytes()!=data for path,data in originals.items()):raise RuntimeError('Configuration changed during preparation')
        url='mysql://homeassistant:'+password+'@core-mariadb/homeassistant?charset=utf8mb4'
        atomic(secrets,originals[secrets]+b'\n'+key.encode()+b': '+json.dumps(url).encode()+b'\n')
        atomic(config,originals[config]+b'\n\n# UGSo: Recorder history migrated and verified on 2026-12-01\nrecorder:\n  db_url: !secret '+key.encode()+b'\n')
    def restore():
        for path,data in originals.items():atomic(path,data)
    def verify():
        deadline=time.monotonic()+180
        while time.monotonic()<deadline:
            try:
                if api('/core/api/').get('message')=='API running.':break
            except Exception:pass
            time.sleep(3)
        else:raise RuntimeError('HA API did not return')
        src=sqlite3.connect(source.resolve().as_uri()+'?mode=ro',uri=True)
        manifest_data=json.loads(manifest.read_bytes());target=db()
        try:
            with target.cursor() as cur:
                cur.execute('SET SESSION TRANSACTION READ ONLY')
                baseline=src.execute('SELECT MAX(state_id) FROM states').fetchone()[0]
                for _ in range(40):
                    cur.execute('SELECT MAX(state_id) FROM states');latest=cur.fetchone()[0]
                    if latest>baseline:break
                    target.rollback();time.sleep(3)
                else:raise RuntimeError('Recorder did not write to MariaDB')
            preserved={};normal_updates={}
            for table in manifest_data['tables']:
                rows=list(migration.iter_source(src,table))
                if not rows:preserved[table['name']]=0;continue
                pk=table['primary_key'][0];pk_index=table['columns'].index(pk)
                maximum=max(row[pk_index] for row in rows)
                query=migration.select_sql(table).replace(' ORDER BY ',' WHERE '+migration.ident(pk)+'<=%s ORDER BY ',1)
                with target.cursor() as cur:cur.execute(query,(maximum,));actual=cur.fetchall()
                if len(actual)!=len(rows):raise RuntimeError('Historical row count changed')
                changes=0
                for old,new in zip(rows,actual,strict=True):
                    for column,a,b in zip(table['columns'],old,new,strict=True):
                        if a==b:continue
                        allowed=(table['name']=='states' and column=='last_reported_ts' and b is not None and (a is None or b>=a)) or (table['name']=='recorder_runs' and column in ['end','closed_incorrect'])
                        if not allowed:raise RuntimeError('Historical value changed: '+table['name']+'.'+column)
                        changes+=1
                preserved[table['name']]=len(rows);normal_updates[table['name']]=changes
            row=src.execute('SELECT m.entity_id,MIN(s.last_updated_ts) FROM states s JOIN states_meta m ON m.metadata_id=s.metadata_id WHERE s.last_updated_ts IS NOT NULL GROUP BY m.entity_id ORDER BY COUNT(*) DESC LIMIT 1').fetchone()
            start=datetime.fromtimestamp(row[1],timezone.utc).isoformat();end=datetime.fromtimestamp(state['started'],timezone.utc).isoformat()
            path='/core/api/history/period/'+urllib.parse.quote(start,safe='')+'?'+urllib.parse.urlencode({'filter_entity_id':row[0],'end_time':end,'minimal_response':'true'})
            history=api(path)
            if not history or not history[0]:raise RuntimeError('Historical HA API response empty')
            state.update(historical_rows_preserved=preserved,normal_recorder_metadata_updates=normal_updates,recorder_writes_to_mariadb=True,new_state_id=latest,history_api_rows=len(history[0]),sqlite_original_retained=Path('/config/home-assistant_v2.db').exists())
        finally:target.close();src.close()
    try:
        progress('ready');switch(api,migrate,write,restore,verify,progress)
        state.update(status='verified',finished=time.time());progress('complete')
    except Exception as exc:
        state.update(status='rolled_back',error_type=type(exc).__name__,finished=time.time());progress('failed')
        raise


if __name__=='__main__':main()
