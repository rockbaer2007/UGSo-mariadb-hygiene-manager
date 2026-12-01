"""Loopback-only qualification: full synthetic HA schema and a private copy.

Creates uniquely named temporary databases; never touches a live HA database.
All artifacts stay in the explicitly supplied private evidence directory.
"""
import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import time
from types import SimpleNamespace

import pymysql
from sqlalchemy import create_engine,select

import recorder_migrate as migration
from recorder_migration_schema import load_metadata


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def synthetic(metadata,path):
    engine=create_engine('sqlite:///'+path.as_posix());metadata.create_all(engine);engine.dispose()
    con=sqlite3.connect(path)
    def row(table,**values):
        con.execute('INSERT INTO '+migration.ident(table)+' ('+','.join(map(migration.ident,values))+') VALUES ('+','.join('?' for _ in values)+')',tuple(values.values()))
    row('schema_changes',change_id=1,schema_version=53,changed='2026-11-29 12:34:56.123456')
    row('migration_changes',migration_id='ugso_synthetic',version=1)
    row('recorder_runs',run_id=1,start='2026-11-29 12:34:56.123456',end=None,created='2026-11-29 12:34:56.654321',closed_incorrect=0)
    row('statistics_runs',run_id=1,start='2026-11-29 12:35:00.123456')
    row('event_data',data_id=1,hash=4294967295,shared_data=json.dumps({'message':"Lüfter's 💡"},ensure_ascii=False))
    row('event_types',event_type_id=1,event_type='ugso_test')
    row('state_attributes',attributes_id=1,hash=4294967295,shared_attrs=json.dumps({'name':'Lüfter 💡','unit_of_measurement':'W'},ensure_ascii=False))
    row('states_meta',metadata_id=1,entity_id='sensor.ugso_synthetic')
    row('statistics_meta',id=1,statistic_id='sensor.ugso_synthetic',source='recorder',unit_of_measurement='kWh',unit_class='energy',has_mean=1,has_sum=1,name='Öl 💡',mean_type=1)
    for table in ['statistics','statistics_short_term']:
        row(table,id=1,metadata_id=1,created_ts=1796000000.123456,start_ts=1796000000.123456,mean=.1+.2,mean_weight=.5,min=.5,max=33.25,state=33.25,sum=1e20,last_reset_ts=None)
    row('events',event_id=1,event_type_id=1,data_id=1,time_fired_ts=1796000000.123456,origin_idx=0,context_id_bin=bytes(range(16)),context_user_id_bin=bytes(reversed(range(16))))
    row('states',state_id=1,metadata_id=1,attributes_id=1,state="Lüfter's \x00 \\ 💡",last_updated_ts=1796000000.123456,last_changed_ts=1796000000.654321,last_reported_ts=1796000000.123456,context_id_bin=bytes(range(16)))
    con.commit();con.close()


def main(args):
    args.evidence.mkdir(exist_ok=False,parents=True)
    metadata=load_metadata(args.ha_source)
    manifest=json.loads(args.manifest.read_bytes())
    admin=pymysql.connect(host='127.0.0.1',port=13316,user='root',autocommit=True)
    stamp=str(int(time.time()))
    result={'status':'running','ha_version':'2026.11.3','databases':[]}
    def create(suffix):
        name='ugso_migration_test_'+stamp+'_'+suffix
        with admin.cursor() as cur:cur.execute('CREATE DATABASE '+migration.ident(name)+' CHARACTER SET utf8mb4 COLLATE utf8mb4_bin')
        result['databases'].append(name);return name
    def config(source,name,report,verify=False):
        return SimpleNamespace(source=source,source_sha=sha(source),manifest=args.manifest,manifest_sha=sha(args.manifest),report=args.evidence/report,lib=None,host='127.0.0.1',port=13316,database=name,user='root',credentials=None,pause=.01,verify_only=verify)
    try:
        source=args.evidence/'synthetic.db';synthetic(metadata,source)
        synth=create('synthetic');migration.run(config(source,synth,'synthetic.json'))
        copied=create('snapshot');migration.run(config(args.snapshot,copied,'snapshot.json'))
        refused=False
        try:migration.run(config(args.snapshot,copied,'nonempty-refusal.json'))
        except ValueError as exc:
            if str(exc)!='Target is not empty; refusing any changes':raise
            refused=True
        if not refused:raise AssertionError('Nonempty target was not protected')
        migration.run(config(args.snapshot,copied,'after-refusal.json',True))
        engine=create_engine('mysql+pymysql://root@127.0.0.1:13316/'+copied)
        with engine.connect() as con:
            transaction=con.begin()
            states=metadata.tables['states'];meta=metadata.tables['states_meta'];attrs=metadata.tables['state_attributes']
            previous=con.execute(select(states.c.state_id).order_by(states.c.state_id.desc()).limit(1)).scalar_one()
            inserted=con.execute(states.insert().values(metadata_id=con.execute(select(meta.c.metadata_id).limit(1)).scalar_one(),attributes_id=con.execute(select(attrs.c.attributes_id).limit(1)).scalar_one(),state='33.25',last_updated_ts=time.time(),context_id_bin=bytes(range(16))))
            new_id=inserted.inserted_primary_key[0]
            if new_id<=previous:raise AssertionError('Auto increment did not advance')
            if con.execute(select(states.c.state).where(states.c.state_id==new_id)).scalar_one()!='33.25':raise AssertionError('New Recorder-style state not readable')
            transaction.rollback()
        engine.dispose()
        migration.run(config(args.snapshot,copied,'after-write-rollback.json',True))
        dump=args.evidence/'snapshot.sql'
        common=['--no-defaults','--host=127.0.0.1','--port=13316','--user=root']
        with dump.open('wb') as out:
            subprocess.run([str(args.bin/'mariadb-dump.exe'),*common,'--single-transaction','--skip-lock-tables','--skip-add-drop-table','--hex-blob',copied],stdout=out,stderr=subprocess.PIPE,check=True)
        restored=create('restored')
        with dump.open('rb') as data:
            subprocess.run([str(args.bin/'mariadb.exe'),*common,restored],stdin=data,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,check=True)
        migration.run(config(args.snapshot,restored,'restored.json',True))
        result.update(status='verified',nonempty_target_preserved=True,auto_increment_write_and_rollback=True,dump_restore_verified=True,source_sha256=sha(args.snapshot),finished=time.time())
    finally:
        admin.close();(args.evidence/'qualification.json').write_text(json.dumps(result,indent=2))
    print('QUALIFIED: synthetic values, complete snapshot, refusal guard, write rollback and full dump restoration.',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('ha_source',type=Path);p.add_argument('manifest',type=Path);p.add_argument('snapshot',type=Path);p.add_argument('evidence',type=Path);p.add_argument('--bin',type=Path,required=True)
    main(p.parse_args())
