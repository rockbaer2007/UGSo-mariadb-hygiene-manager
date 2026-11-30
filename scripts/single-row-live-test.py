"""One explicitly authorized Recorder test on .197, never a general purge tool.

Run only in the existing SSH App. Credentials remain in memory. All direct SQL
is read-only; the sole write is a fixed one-row HA Recorder service request.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
import urllib.request

SLUG = 'local_ugso_mariadb_hygiene'
DOMAIN = 'ugso_mariadb_hygiene'
NAME = 'sensor.fake_wecker'
CUTOFF = 1795906800
ROW = 48063804
ROOT = Path('/share/ugso-single-row-live-20261130')
FLAGS = ('analyse_automatisch', 'attribut_analyse_freigegeben',
         'loeschen_freigegeben', 'automatik_freigegeben')


def request(path, body=None):
    allowed = {
        '/addons/'+SLUG+'/info', '/addons/'+SLUG+'/stats',
        '/addons/core_mariadb/stats', '/jobs/info',
        '/core/api/services/'+DOMAIN+'/purge?return_response',
    }
    if path not in allowed:
        raise ValueError('Endpoint outside fixed test scope')
    req = urllib.request.Request('http://supervisor'+path,
        headers={'Authorization':'Bearer '+os.environ['SUPERVISOR_TOKEN'],
                 'Content-Type':'application/json'},
        data=json.dumps(body).encode() if body is not None else None,
        method='POST' if body is not None else 'GET')
    with urllib.request.urlopen(req,timeout=45) as response:
        result = json.load(response)
    if not path.startswith('/core/'):
        if result.get('result') != 'ok':
            raise RuntimeError('Supervisor request failed')
        return result.get('data', {})
    return result


def settings():
    data = request('/addons/'+SLUG+'/info')
    opts = data['options']
    assert data['version'] == '0.1.8' and data['state'] == 'started'
    assert not any(opts.get(k) for k in FLAGS)
    assert opts.get('db_host','core-mariadb') == 'core-mariadb'
    assert int(opts.get('db_port',3306)) == 3306
    assert opts.get('db_name','homeassistant') == 'homeassistant'
    saved = json.loads(Path('/share/ugso-single-row-before-20261130.json').read_text())
    digest = hashlib.sha256(json.dumps(opts,sort_keys=True).encode()).hexdigest()
    assert digest == saved['options_sha256'] and saved.get('backup')
    assert 0 <= time.time()-saved['ended'] < 3600
    def active_backup(items):
        for item in items:
            if item.get('done'):
                continue
            if 'backup' in str(item.get('name','')).lower():
                return True
            if active_backup(item.get('child_jobs') or []):
                return True
        return False
    assert not active_backup(request('/jobs/info').get('jobs') or [])
    for slug,limit in ((SLUG,25),('core_mariadb',50)):
        assert float(request('/addons/'+slug+'/stats').get('cpu_percent') or 0) <= limit
    return opts


def sql(opts, query):
    assert query.startswith('SELECT ') and ';' not in query
    args = ['/usr/bin/mariadb','--no-defaults','--batch','--connect-timeout=5',
            '--host=core-mariadb','--port=3306','--database=homeassistant',
            '--user='+opts['db_benutzer']]
    if opts.get('db_tls_ca'):
        args += ['--ssl-ca='+opts['db_tls_ca'],'--ssl-verify-server-cert']
    env = os.environ.copy()
    env['MYSQL_PWD'] = opts['db_passwort']
    statement = ('SET SESSION TRANSACTION READ ONLY; START TRANSACTION READ ONLY; '
                 'SET STATEMENT max_statement_time=5, innodb_lock_wait_timeout=2 FOR '
                 +query+'; ROLLBACK;')
    run = subprocess.run(args,input=statement.encode('utf-8'),capture_output=True,env=env,timeout=20)
    if run.returncode:
        raise RuntimeError('Read-only SQL failed; no write retry')
    return decode_rows(run.stdout)


def decode_rows(data):
    # Recorder states contain binary context IDs. Preserve every byte instead
    # of losing data or failing UTF-8 decoding; JSON escapes surrogates safely.
    return [line.decode('utf-8',errors='surrogateescape').split('\t')
            for line in data.split(b'\n') if line]


def snapshot(opts):
    assert sql(opts,'SELECT DATABASE(),@@server_id,(SELECT MAX(schema_version) FROM schema_changes),'
               'CAST(@@tx_read_only AS UNSIGNED)')[1] == ['homeassistant','1','53','1']
    meta = sql(opts,"SELECT * FROM statistics_meta WHERE statistic_id='sensor.fake_wecker'")
    assert len(meta) == 2 and meta[1][meta[0].index('id')] == '2425'
    result = {'metadata':meta}
    for table,field,key,where in (
        ('statistics_short_term','metadata_id','short_term_old','start_ts'),
        ('statistics','metadata_id','long_term_old','start_ts'),
        ('states','metadata_id','states_old','last_updated_ts'),
    ):
        ident = '2425' if table != 'states' else "(SELECT metadata_id FROM states_meta WHERE entity_id='sensor.fake_wecker')"
        pk = 'state_id' if table == 'states' else 'id'
        result[key] = sql(opts,f'SELECT * FROM {table} WHERE {field}={ident} AND {where}<{CUTOFF} ORDER BY {pk}')
    result['neighbours'] = sql(opts,'SELECT * FROM statistics_short_term WHERE id BETWEEN 48063800 AND 48063830 AND metadata_id<>2425 ORDER BY id')
    rows = result['short_term_old']
    assert len(rows) == 193
    assert rows[1][rows[0].index('id')] == str(ROW)
    assert float(rows[1][rows[0].index('start_ts')]) == 1795849200
    return result


def payload(preview):
    return dict(tabelle='statistics_short_term',namen=[NAME],vor_ts=CUTOFF,
                max_zeilen=1,nur_zaehlen=preview,alle=False,mit_meta=False,
                erwarteter_host='core-mariadb',erwarteter_port=3306,
                erwartete_db='homeassistant',erwarteter_server=1)


def verify_delta(before, after):
    for key in ('metadata','long_term_old','states_old','neighbours'):
        assert after[key] == before[key], 'Protected rows changed: '+key
    rows = before['short_term_old']
    index = rows[0].index('id')
    expected = [rows[0]] + [r for r in rows[1:] if r[index] != str(ROW)]
    assert len(expected) == len(rows)-1 and after['short_term_old'] == expected


def save(name, value):
    (ROOT/name).write_text(json.dumps(value,indent=2))


def main(mode):
    ROOT.mkdir(exist_ok=True)
    opts = settings()
    if mode == 'count':
        assert not (ROOT/'delete-attempt.json').exists()
        before = snapshot(opts)
        save('before.json',before)
        result = request('/core/api/services/'+DOMAIN+'/purge?return_response',payload(True))
        save('count-response.json',result)
        response = result['service_response']
        assert response['geloescht'] == 0 and response['vorher'] == response['rest'] == 192
        assert not response['unbekannt'] and snapshot(settings()) == before
        save('count-ok.json',{'time':time.time(),'eligible':192,'deleted':0})
        print('COUNT_OK: 192 eligible; 0 deleted; protected snapshot unchanged',flush=True)
    elif mode == 'delete-once':
        assert (ROOT/'count-ok.json').exists()
        before = json.loads((ROOT/'before.json').read_text())
        assert snapshot(opts) == before
        # Exclusive marker BEFORE the request. Never retry a timeout or unknown result.
        with (ROOT/'delete-attempt.json').open('x') as out:
            json.dump({'time':time.time(),'payload':payload(False)},out)
        result = request('/core/api/services/'+DOMAIN+'/purge?return_response',payload(False))
        save('delete-response.json',result)
        response = result['service_response']
        assert response['geloescht'] == 1 and response['vorher'] == 192 and response['rest'] == 191
        print('DELETE_RESPONSE_OK: 1 deleted; run verify, never repeat deletion',flush=True)
    else:
        before = json.loads((ROOT/'before.json').read_text())
        # The snapshot reader expects the original 192 rows. Read the changed
        # short-term series separately; keep every other check identical.
        after = {}
        for key,rows in before.items():
            if key == 'metadata':q = "SELECT * FROM statistics_meta WHERE statistic_id='sensor.fake_wecker'"
            elif key == 'neighbours':q = 'SELECT * FROM statistics_short_term WHERE id BETWEEN 48063800 AND 48063830 AND metadata_id<>2425 ORDER BY id'
            elif key == 'states_old':q = f"SELECT * FROM states WHERE metadata_id=(SELECT metadata_id FROM states_meta WHERE entity_id='sensor.fake_wecker') AND last_updated_ts<{CUTOFF} ORDER BY state_id"
            else:
                table = 'statistics_short_term' if key == 'short_term_old' else 'statistics'
                q = f'SELECT * FROM {table} WHERE metadata_id=2425 AND start_ts<{CUTOFF} ORDER BY id'
            after[key] = sql(opts,q)
        save('after.json',after)
        verify_delta(before,after)
        save('verified.json',{'time':time.time(),'deleted_id':ROW,'deleted':1,'remaining_eligible':191,
                              'protected_snapshots_unchanged':True,'settings_preserved':True,'permissions_off':True})
        print('VERIFIED: exactly row 48063804 removed; protected snapshots unchanged',flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode',choices=('count','delete-once','verify'))
    main(parser.parse_args().mode)
