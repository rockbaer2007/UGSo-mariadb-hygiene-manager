"""Bounded, offline Recorder 53 copy into an EMPTY MariaDB target.

This is an administrative migration helper, not an App endpoint. It never deletes,
changes the source, stops HA, edits HA configuration, or retries a failed import.
DDL comes from the separately reviewed/pinned HA schema manifest. Failed targets
are retained for inspection. Target credentials are supplied in a private file.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import sqlite3
import sys
import time

TABLES={'states','states_meta','state_attributes','events','event_data','event_types',
        'statistics','statistics_meta','statistics_short_term','statistics_runs',
        'recorder_runs','schema_changes','migration_changes'}
SCHEMA_SOURCE_SHA='2ae9c803ec3fc575b04ee93997a30e746d33cbd5bf44e03d74e9d2c910cac668'


def ident(value):
    if not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',value):raise ValueError('Unsafe identifier')
    return '`'+value+'`'


def normalize(value, date=False):
    if value is None:return None
    if date:
        result=datetime.fromisoformat(value) if isinstance(value,str) else value
        if result.tzinfo:result=result.astimezone(timezone.utc).replace(tzinfo=None)
        return result
    if isinstance(value,float) and not math.isfinite(value):raise ValueError('Nonfinite source number')
    return value


def digest_row(row):
    values=[]
    for value in row:
        if value is None:values.append(['null'])
        elif isinstance(value,datetime):values.append(['date',value.isoformat(timespec='microseconds')])
        elif isinstance(value,(bool,int)):values.append(['int',str(int(value))])
        elif isinstance(value,float):values.append(['float',value.hex()])
        elif isinstance(value,(bytes,bytearray,memoryview)):values.append(['bytes',bytes(value).hex()])
        elif isinstance(value,str):values.append(['str',value])
        else:raise TypeError('Unexpected database value type')
    return json.dumps(values,ensure_ascii=True,separators=(',',':')).encode()+b'\n'


def select_sql(table):
    return 'SELECT '+','.join(map(ident,table['columns']))+' FROM '+ident(table['name'])+' ORDER BY '+','.join(map(ident,table['primary_key']))


def iter_source(con,table):
    dates=set(table['datetimes'])
    for row in con.execute(select_sql(table)):
        yield tuple(normalize(v,c in dates) for c,v in zip(table['columns'],row,strict=True))


def snapshot(iterator):
    digest=hashlib.sha256();count=0
    for row in iterator:digest.update(digest_row(row));count+=1
    return {'rows':count,'sha256':digest.hexdigest()}


def preflight(source,manifest):
    if {t['name'] for t in manifest['tables']}!=TABLES or manifest['schema']!=53 or manifest['source_sha256']!=SCHEMA_SOURCE_SHA:
        raise ValueError('Unreviewed schema manifest')
    if source.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('SQLite integrity failure')
    if source.execute('PRAGMA foreign_key_check').fetchone():raise ValueError('Source foreign keys invalid')
    actual={r[0] for r in source.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
    if actual!=TABLES:raise ValueError('Unexpected source tables')
    if source.execute('SELECT schema_version FROM schema_changes ORDER BY change_id DESC LIMIT 1').fetchone()!=(53,):
        raise ValueError('Unsupported source schema')
    result={}
    for table in manifest['tables']:
        columns={r[1] for r in source.execute('PRAGMA table_info('+ident(table['name'])+')')}
        if columns!=set(table['columns']):raise ValueError('Source column mismatch: '+table['name'])
        result[table['name']]=snapshot(iter_source(source,table))
    return result


def verify(target,manifest,expected):
    import pymysql
    result={}
    with target.cursor() as cur:
        cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema=DATABASE() AND table_type='BASE TABLE'")
        if {r[0] for r in cur.fetchall()}!=TABLES:raise ValueError('Target table mismatch')
    for table in manifest['tables']:
        with target.cursor(pymysql.cursors.SSCursor) as cur:
            cur.execute(select_sql(table));result[table['name']]=snapshot(iter(cur.fetchone,None))
        if result[table['name']]!=expected[table['name']]:raise ValueError('Data mismatch: '+table['name'])
        with target.cursor() as cur:
            cur.execute('SELECT column_name,data_type,datetime_precision FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name=%s',(table['name'],))
            columns={r[0]:r[1:] for r in cur.fetchall()}
            if set(columns)!=set(table['columns']):raise ValueError('Target column mismatch')
            if any(columns[c][0]!='double' for c in table['doubles']):raise ValueError('Float precision mismatch')
            if any(columns[c]!=('datetime',6) for c in table['datetimes']):raise ValueError('Datetime precision mismatch')
            cur.execute('SELECT index_name,non_unique,column_name,sub_part FROM information_schema.statistics WHERE table_schema=DATABASE() AND table_name=%s ORDER BY index_name,seq_in_index',(table['name'],))
            indexes={}
            for name,non_unique,column,prefix in cur.fetchall():indexes.setdefault(name,[]).append((column,prefix,not bool(non_unique)))
            specs={'PRIMARY':[(c,None,True) for c in table['primary_key']]}
            for index in table['index_specs']:
                specs[index['name']]=[(c,index['prefix'].get(c) if isinstance(index['prefix'],dict) else index['prefix'],index['unique']) for c in index['columns']]
            # InnoDB may add an index for an FK not already covered by a declared
            # index. All HA-declared indexes must match exactly.
            if any(indexes.get(k)!=v for k,v in specs.items()):raise ValueError('Target index mismatch: '+table['name'])
            for fk in table['foreign_keys']:
                q='SELECT 1 FROM '+ident(table['name'])+' a LEFT JOIN '+ident(fk['table'])+' b ON a.'+ident(fk['column'])+'=b.'+ident(fk['target'])+' WHERE a.'+ident(fk['column'])+' IS NOT NULL AND b.'+ident(fk['target'])+' IS NULL LIMIT 1'
                cur.execute(q)
                if cur.fetchone():raise ValueError('Target FK mismatch: '+table['name'])
    return result


def migrate(source,target,manifest,expected,pause):
    with target.cursor() as cur:
        cur.execute('SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=DATABASE()')
        if cur.fetchone()[0]:raise ValueError('Target is not empty; refusing any changes')
        for table in manifest['tables']:
            if not table['ddl'].lstrip().startswith('CREATE TABLE '+table['name']+' ') and not table['ddl'].lstrip().startswith('CREATE TABLE '+ident(table['name'])+' '):
                raise ValueError('Unexpected DDL')
            cur.execute(table['ddl'])
            for statement in table['indexes']:cur.execute(statement)
        cur.execute('SET SESSION FOREIGN_KEY_CHECKS=0')
        try:
            for table in manifest['tables']:
                sql='INSERT INTO '+ident(table['name'])+' ('+','.join(map(ident,table['columns']))+') VALUES ('+','.join(['%s']*len(table['columns']))+')'
                batch=[]
                for row in iter_source(source,table):
                    batch.append(row)
                    if len(batch)==200:
                        cur.executemany(sql,batch);target.commit();batch=[];time.sleep(pause)
                if batch:cur.executemany(sql,batch);target.commit();time.sleep(pause)
                print('Copied '+table['name']+': '+str(expected[table['name']]['rows']),flush=True)
        finally:
            cur.execute('SET SESSION FOREIGN_KEY_CHECKS=1')
    return verify(target,manifest,expected)


def run(args):
    if args.lib:sys.path.insert(0,str(args.lib))
    import pymysql
    if (args.host,args.port)!=('127.0.0.1',13316) and (args.host,args.port,args.database)!=('core-mariadb',3306,'homeassistant'):
        raise ValueError('Target outside the authorized migration locations')
    if args.host=='127.0.0.1' and not args.database.startswith('ugso_migration_test_'):raise ValueError('Unsafe local database name')
    if args.report.exists():raise ValueError('Report exists; no automatic retry')
    raw=args.source.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=args.source_sha:raise ValueError('Source checksum mismatch')
    raw_manifest=args.manifest.read_bytes()
    if hashlib.sha256(raw_manifest).hexdigest()!=args.manifest_sha:raise ValueError('Manifest checksum mismatch')
    manifest=json.loads(raw_manifest)
    source=sqlite3.connect(args.source.resolve().as_uri()+'?mode=ro',uri=True)
    source.execute('PRAGMA query_only=ON')
    target=None
    result={'status':'preflight','source_sha256':args.source_sha,'manifest_sha256':args.manifest_sha,'started':time.time()}
    args.report.write_text(json.dumps(result,indent=2))
    try:
        expected=preflight(source,manifest)
        password=json.loads(args.credentials.read_text())['recorder'] if args.credentials else ''
        target=pymysql.connect(host=args.host,port=args.port,user=args.user,password=password,database=args.database,charset='utf8mb4',autocommit=False,connect_timeout=10,read_timeout=30,write_timeout=30)
        with target.cursor() as cur:
            cur.execute("SET SESSION sql_mode='STRICT_ALL_TABLES,NO_ENGINE_SUBSTITUTION'")
            cur.execute('SET SESSION max_statement_time=5')
            cur.execute('SET SESSION innodb_lock_wait_timeout=2')
            if args.verify_only:cur.execute('SET SESSION TRANSACTION READ ONLY')
        if args.verify_only:actual=verify(target,manifest,expected)
        else:actual=migrate(source,target,manifest,expected,args.pause)
        if hashlib.sha256(args.source.read_bytes()).hexdigest()!=args.source_sha:raise ValueError('Source changed')
        result.update(status='verified',source_unchanged=True,tables=actual,finished=time.time())
    except Exception as exc:
        result.update(status='failed',error_type=type(exc).__name__,finished=time.time())
        raise
    finally:
        args.report.write_text(json.dumps(result,indent=2))
        source.close()
        if target:target.close()
    print('VERIFIED: all 13 tables, values, precision, indexes and references; source unchanged.',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('manifest',type=Path);p.add_argument('report',type=Path)
    p.add_argument('--source-sha',required=True);p.add_argument('--manifest-sha',required=True)
    p.add_argument('--host',default='127.0.0.1');p.add_argument('--port',type=int,default=13316)
    p.add_argument('--database',required=True);p.add_argument('--user',default='root');p.add_argument('--credentials',type=Path)
    p.add_argument('--lib',type=Path);p.add_argument('--pause',type=float,default=.05);p.add_argument('--verify-only',action='store_true')
    args=p.parse_args()
    if not .01<=args.pause<=2:raise ValueError('Pause must be 0.01 to 2 seconds')
    run(args)
