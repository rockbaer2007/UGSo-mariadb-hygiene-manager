"""Temporary read-only test controller, run in the existing SSH App on .197.

Uses the existing App key only in memory for the App's own analysis endpoints.
Never installs an integration, calls deletion endpoints or enables deletion.
The production App and its three-minute SQL/analysis limits are unchanged.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import tarfile
import time
import urllib.request

SLUG = 'local_ugso_mariadb_hygiene'
BASE = 'http://local-ugso-mariadb-hygiene:8099'
APP_ALLOWED = {('GET', '/api/auto/status'), ('POST', '/api/auto/attribut_analyse')}
SUP_ALLOWED = {('GET', f'/addons/{SLUG}/info'), ('GET', f'/addons/{SLUG}/logs'),
               ('GET', f'/addons/{SLUG}/stats'), ('GET', '/addons/core_mariadb/stats'),
               ('POST', '/backups/new/partial'), ('POST', f'/addons/{SLUG}/options'),
               ('POST', f'/addons/{SLUG}/restart'), ('POST', f'/addons/{SLUG}/stop')}
BUDGET_MESSAGE = 'Analyse nach drei Minuten beendet; keine automatische Wiederholung.'


def backup_key(path):
    with tarfile.open(path) as outer:
        with tarfile.open(fileobj=outer.extractfile(SLUG + '.tar.gz'), mode='r:gz') as inner:
            key = inner.extractfile('data/schluessel.txt').read().decode().strip()
    if len(key) < 32:
        raise ValueError('Invalid existing App key')
    return key


def verdict(status, previous):
    if status.get('laeuft'):
        if status.get('job') != 'attribute':
            raise RuntimeError('Unexpected job; full test stopped')
        return 'running'
    if status.get('fehler') == BUDGET_MESSAGE:
        return 'pause'
    if status.get('fehler'):
        raise RuntimeError('Analysis error; no automatic retry')
    stamp = status.get('attribut_analyse_zeit')
    if stamp is not None and float(stamp) > float(previous or 0):
        return 'complete'
    raise RuntimeError('Analysis ended without a new complete result')


def options_digest(options):
    return hashlib.sha256(json.dumps({k:v for k,v in options.items()
        if k != 'attribut_analyse_freigegeben'}, sort_keys=True).encode()).hexdigest()


class Controller:
    def __init__(self, folder, max_hours=6, expected_version='0.1.6'):
        self.folder = Path(folder)
        self.max_hours = max_hours
        self.expected_version = expected_version
        self.key = None
        self.original = None
        self.changed = False
        self.own_stop = False
        self.running = False
        self.record = {'result': 'preparing', 'version':expected_version, 'segments': 0, 'events': [], 'samples': []}

    def request(self, base, path, body=None, app=False, raw=False):
        method = 'POST' if body is not None else 'GET'
        if (method,path) not in (APP_ALLOWED if app else SUP_ALLOWED):
            raise ValueError('Endpoint outside read-only test scope')
        if app and base != BASE or not app and base != 'http://supervisor':
            raise ValueError('Unexpected credential destination')
        headers = {'Content-Type':'application/json'}
        if app:
            headers['X-DBH-Schluessel'] = self.key
        else:
            headers['Authorization'] = 'Bearer ' + os.environ['SUPERVISOR_TOKEN']
        req = urllib.request.Request(base+path, data=json.dumps(body).encode() if body is not None else None,
                                     headers=headers, method=method)
        with urllib.request.urlopen(req, timeout=60) as response:
            if raw:
                return response.read().decode(errors='replace')
            return json.load(response)

    def supervisor(self, path, body=None, raw=False):
        result = self.request('http://supervisor', path, body, raw=raw)
        if raw:
            return result
        if result.get('result') != 'ok':
            raise RuntimeError('Supervisor request failed')
        return result.get('data', {})

    def app(self, path, body=None):
        return self.request(BASE, path, body, app=True)

    def save(self, event=None):
        if event:
            self.record['events'].append({'at':time.time(), **event})
            print(json.dumps(event), flush=True)
        target = self.folder/'progress.json'
        temp = target.with_suffix('.new')
        temp.write_text(json.dumps(self.record, ensure_ascii=False, indent=2))
        temp.replace(target)

    def backup(self, name):
        data = self.supervisor('/backups/new/partial', {'name':name,'addons':[SLUG],
            'homeassistant':False,'folders':[],'location':None})
        slug = data['slug']
        self.save({'backup':slug, 'name':name})
        return slug

    def set_permission(self, enabled):
        data = self.supervisor(f'/addons/{SLUG}/info')
        options = data['options']
        if enabled and any(options.get(k) for k in ('loeschen_freigegeben','automatik_freigegeben','analyse_automatisch')):
            raise RuntimeError('Unexpected enabled permission')
        options['attribut_analyse_freigegeben'] = enabled
        self.supervisor(f'/addons/{SLUG}/options', {'options':options})
        return data, options

    def wait_ready(self):
        for _ in range(12):
            try:
                return self.app('/api/auto/status')
            except Exception:
                time.sleep(5)
        raise RuntimeError('Analysis App unavailable')

    def monitor(self, begin):
        for slug, limit in ((SLUG,25),('core_mariadb',50)):
            stats = self.supervisor(f'/addons/{slug}/stats')
            cpu = float(stats.get('cpu_percent') or 0)
            self.record['samples'].append({'seconds':round(time.monotonic()-begin,1),
                'app':slug,'cpu':cpu,'memory':stats.get('memory_usage')})
            if cpu > limit:
                self.supervisor(f'/addons/{SLUG}/stop', {})
                self.own_stop = True
                self.running = False
                raise RuntimeError('Load guard stopped analysis App')

    def run(self):
        self.folder.mkdir(parents=True, exist_ok=False)
        begin = time.monotonic()
        self.record['started'] = time.time()
        try:
            data = self.supervisor(f'/addons/{SLUG}/info')
            self.original = data['options']
            if data['version'] != self.expected_version or data['state'] != 'started':
                raise RuntimeError('Expected running App ' + self.expected_version)
            if any(self.original.get(k) for k in ('loeschen_freigegeben','automatik_freigegeben',
                                                  'analyse_automatisch','attribut_analyse_freigegeben')):
                raise RuntimeError('Expected disabled permissions')
            slug = self.backup('Vor UGSo Attributtest ' + self.expected_version + ' - 2026-11-30')
            self.key = backup_key('/backup/'+slug+'.tar')
            initial = self.app('/api/auto/status')
            if initial.get('laeuft'):
                raise RuntimeError('Existing job; refusing to interfere')
            previous = initial.get('attribut_analyse_zeit')
            self.changed = True
            self.set_permission(True)
            self.supervisor(f'/addons/{SLUG}/restart', {})
            self.wait_ready()
            while time.monotonic()-begin < self.max_hours*3600:
                current = self.supervisor(f'/addons/{SLUG}/info')
                if options_digest(current['options']) != options_digest(self.original):
                    raise RuntimeError('Options changed externally; test stopped')
                if not self.app('/api/auto/attribut_analyse', {}).get('gestartet'):
                    raise RuntimeError('Analysis did not start')
                self.running = True
                self.record['segments'] += 1
                self.record['result'] = 'running'
                self.save({'segment_started':self.record['segments']})
                while True:
                    time.sleep(10)
                    if (self.folder/'STOP').exists() or time.monotonic()-begin >= self.max_hours*3600:
                        raise RuntimeError('Test stopped by request or time limit')
                    self.monitor(begin)
                    status = self.app('/api/auto/status')
                    state = verdict(status, previous)
                    if len(self.record['samples']) % 6 == 0:
                        logs = self.supervisor(f'/addons/{SLUG}/logs', raw=True)
                        matches = re.findall(r'States blockweise lesen \(ID (\d+)/(\d+)\)', logs)
                        if matches:
                            self.record['cursor'], self.record['upper'] = map(int, matches[-1])
                    self.save()
                    if state == 'running':
                        continue
                    self.running = False
                    self.save({'segment_ended':self.record['segments'], 'state':state})
                    if state == 'complete':
                        self.record['result'] = 'complete'
                        self.record['attribute_analysis_time'] = status['attribut_analyse_zeit']
                        return
                    time.sleep(30)
                    break
            raise RuntimeError('Overall test time limit')
        except BaseException as error:
            self.record['result'] = 'stopped'
            # Exception type only: never log credentials, headers or API bodies.
            self.save({'stopped':type(error).__name__, 'reason':str(error) if isinstance(error,RuntimeError) else 'request failed'})
        finally:
            if self.changed:
                current = self.supervisor(f'/addons/{SLUG}/info')
                if self.running and current['state'] == 'started':
                    self.supervisor(f'/addons/{SLUG}/stop', {})
                    self.own_stop = True
                data, options = self.set_permission(False)
                self.record['other_options_preserved'] = options_digest(options) == options_digest(self.original)
                if data['state'] == 'started' or self.own_stop:
                    self.supervisor(f'/addons/{SLUG}/restart', {})
                self.record['attribute_permission'] = False
                self.backup('Nach UGSo Attributtest ' + self.expected_version + ' - Fortschritt')
            self.record['ended'] = time.time()
            self.save({'finished':self.record['result']})


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--folder', required=True)
    parser.add_argument('--max-hours', type=float, default=6)
    parser.add_argument('--expected-version',choices=('0.1.6','0.1.7'),default='0.1.6')
    args = parser.parse_args()
    if not 0 < args.max_hours <= 6:
        parser.error('max-hours must be greater than zero and at most six')
    Controller(args.folder, args.max_hours,args.expected_version).run()
