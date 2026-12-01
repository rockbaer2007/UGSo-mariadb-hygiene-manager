"""Offline schema extraction for the explicitly requested HA 2026.11.3 migration.

Uses reviewed, pinned Home Assistant SQLAlchemy declarations (Apache-2.0).
No HA runtime, database access, download or Recorder configuration change.
The upstream source and license must be supplied separately, never customer data.
"""
import ast
from datetime import datetime, timezone
from enum import IntEnum
import hashlib
import sys
from types import ModuleType, SimpleNamespace

SOURCE_SHA256='2ae9c803ec3fc575b04ee93997a30e746d33cbd5bf44e03d74e9d2c910cac668'
UPSTREAM='https://github.com/home-assistant/core/blob/2026.11.3/homeassistant/components/recorder/db_schema.py'


def load_metadata(source):
    raw=source.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SOURCE_SHA256:
        raise ValueError('Unreviewed Home Assistant schema source; refusing extraction')
    module=ModuleType('ugso_ha_recorder_schema_2026113')
    sys.modules[module.__name__]=module
    # Constants reviewed against the same HA release. Runtime-only helpers are
    # intentionally absent; defaults below are never used by the explicit copy.
    module.__dict__.update(
        MAX_LENGTH_EVENT_EVENT_TYPE=64,MAX_LENGTH_STATE_ENTITY_ID=255,MAX_LENGTH_STATE_STATE=255,
        SupportedDialect=SimpleNamespace(POSTGRESQL='postgresql'),
        StatisticMeanType=IntEnum('StatisticMeanType',{'NONE':0,'ARITHMETIC':1,'CIRCULAR':2}),
        dt_util=SimpleNamespace(utcnow=lambda:datetime.now(timezone.utc)),
    )
    selected=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0)]
    for node in ast.parse(raw).body:
        if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='EVENT_DATA_JSON' for t in node.targets):
            break
        if isinstance(node,ast.ImportFrom):
            if node.level or node.module.startswith(('homeassistant','fnv_hash_fast')):continue
        if isinstance(node,ast.Import):
            if any(a.name=='ciso8601' for a in node.names):continue
        if isinstance(node,ast.AnnAssign) and isinstance(node.target,ast.Name) and node.target.id=='_MATCH_ALL_KEEP':
            continue
        selected.append(node)
    exec(compile(ast.fix_missing_locations(ast.Module(body=selected,type_ignores=[])),str(source),'exec'),module.__dict__)
    if module.SCHEMA_VERSION!=53 or len(module.Base.metadata.tables)!=13:
        raise ValueError('Unexpected Recorder schema')
    return module.Base.metadata


def schema_manifest(source):
    from sqlalchemy import DateTime, Float
    from sqlalchemy.dialects import mysql
    from sqlalchemy.schema import CreateTable, CreateIndex
    metadata=load_metadata(source)
    dialect=mysql.dialect()
    return {'ha_version':'2026.11.3','schema':53,'upstream':UPSTREAM,'source_sha256':SOURCE_SHA256,
            'license':'Apache-2.0','tables':[
        {'name':table.name,'columns':[col.name for col in table.columns],
         'datetimes':[col.name for col in table.columns if isinstance(col.type,DateTime) and str(col.type.compile(dialect=dialect)).startswith('DATETIME')],
         'doubles':[col.name for col in table.columns if isinstance(col.type,Float)],
         'primary_key':[col.name for col in table.primary_key.columns],
         'ddl':str(CreateTable(table).compile(dialect=dialect)),
         'indexes':[str(CreateIndex(index).compile(dialect=dialect)) for index in sorted(table.indexes,key=lambda i:i.name)],
         'index_specs':[{'name':index.name,'unique':index.unique,'columns':[col.name for col in index.columns],
                         'prefix':index.dialect_options['mysql'].get('length')}
                        for index in sorted(table.indexes,key=lambda i:i.name)],
         'foreign_keys':[{'column':fk.parent.name,'table':fk.column.table.name,'target':fk.column.name} for fk in table.foreign_keys]}
        for table in metadata.sorted_tables]}


if __name__=='__main__':
    import argparse,json
    from pathlib import Path
    parser=argparse.ArgumentParser();parser.add_argument('source',type=Path);parser.add_argument('output',type=Path)
    args=parser.parse_args()
    if args.output.exists():raise RuntimeError('Output exists; refusing overwrite')
    args.output.write_text(json.dumps(schema_manifest(args.source),indent=2),encoding='utf-8')
    print('Pinned HA schema extracted: 13 tables; no database accessed.')
