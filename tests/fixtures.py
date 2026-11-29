"""Synthetic Recorder schema subset, never customer's data."""
import time

TABLES = {
 'states_meta': 'metadata_id INTEGER PRIMARY KEY, entity_id VARCHAR(255)',
 'states': 'state_id INTEGER PRIMARY KEY, metadata_id INTEGER, attributes_id INTEGER, old_state_id INTEGER, state VARCHAR(255), last_updated_ts DOUBLE, last_changed_ts DOUBLE, last_reported_ts DOUBLE, context_id_bin BLOB',
 'state_attributes': 'attributes_id INTEGER PRIMARY KEY, hash BIGINT, shared_attrs TEXT',
 'event_types': 'event_type_id INTEGER PRIMARY KEY, event_type VARCHAR(255)',
 'events': 'event_id INTEGER PRIMARY KEY, event_type_id INTEGER, data_id INTEGER, time_fired_ts DOUBLE, origin_idx INTEGER, context_id_bin BLOB, context_user_id_bin BLOB, context_parent_id_bin BLOB',
 'event_data': 'data_id INTEGER PRIMARY KEY, hash BIGINT, shared_data TEXT',
 'statistics_meta': 'id INTEGER PRIMARY KEY, statistic_id VARCHAR(255), source VARCHAR(255), unit_of_measurement VARCHAR(255), mean_type INTEGER, has_sum INTEGER, name VARCHAR(255), unit_class VARCHAR(255)',
 'statistics': 'id INTEGER PRIMARY KEY, metadata_id INTEGER, start_ts DOUBLE, mean DOUBLE, mean_weight DOUBLE, min DOUBLE, max DOUBLE, state DOUBLE, sum DOUBLE, last_reset_ts DOUBLE',
 'statistics_short_term': 'id INTEGER PRIMARY KEY, metadata_id INTEGER, start_ts DOUBLE, mean DOUBLE, mean_weight DOUBLE, min DOUBLE, max DOUBLE, state DOUBLE, sum DOUBLE, last_reset_ts DOUBLE',
 'recorder_runs': 'run_id INTEGER PRIMARY KEY, closed_incorrect INTEGER',
 'statistics_runs': 'run_id INTEGER PRIMARY KEY',
 'schema_changes': 'change_id INTEGER PRIMARY KEY, schema_version INTEGER, changed DATETIME',
 'migration_changes': 'migration_id INTEGER PRIMARY KEY',
}


def seed(con, maria=False):
    def run(sql, values=()):
        if maria:
            with con.cursor() as cur:
                cur.execute(sql.replace('?', '%s'), values)
        else:
            con.execute(sql, values)
    for table, columns in TABLES.items():
        run(f'CREATE TABLE {table} ({columns})')
    run("INSERT INTO schema_changes VALUES (1,53,'2026-11-29 12:34:56')")
    run("INSERT INTO states_meta VALUES (1,'sensor.ugso_test'),(2,'sensor.shared_test')")
    run('INSERT INTO state_attributes VALUES (1,1,?),(2,2,?)', ('{"unit_of_measurement":"W","name":"Lüfter"}', '{"unit_of_measurement":"W"}'))
    run("INSERT INTO event_types VALUES (1,'call_service')")
    run('INSERT INTO event_data VALUES (1,1,?)', ('{"domain":"light","service":"turn_on","service_data":{"entity_id":"light.test"}}',))
    run("INSERT INTO statistics_meta VALUES (1,'sensor.ugso_test','recorder','W',1,0,'Test','power')")
    now = time.time()
    for ident, days, value, attr in [(1,20,'0.5',1),(2,10,'33.25',1),(3,1,'10',2),(4,0,'unknown',2)]:
        ts = now - days * 86400
        run('INSERT INTO states (state_id,metadata_id,attributes_id,state,last_updated_ts) VALUES (?,1,?,?,?)', (ident,attr,value,ts))
        run('INSERT INTO events (event_id,event_type_id,data_id,time_fired_ts) VALUES (?,1,1,?)', (ident,ts))
        for tab in ['statistics','statistics_short_term']:
            run(f'INSERT INTO {tab} (id,metadata_id,start_ts,mean,min,max) VALUES (?,1,?,10,5,20)', (ident,ts))
    run('INSERT INTO states (state_id,metadata_id,attributes_id,state,last_updated_ts) VALUES (5,2,1,?,?)', ('2',now))
    con.commit()
