"""Read bounded Recorder ID pages; checkpoint only in the App's own SQLite file.

This is an observation over time, not a transaction snapshot of the live Recorder.
New states above the initial upper ID belong to the next scan.
"""
import json
import os
import sqlite3
import time

import datenbank
import lastschutz

BLOCK = 500
META_BLOCK = 100


def pruefen():
    if lastschutz.AKTIV.get():
        lastschutz.AKTIV.get().pruefen()


def analyse(ha, pfad, schema, tag, ersetzen, fortschritt):
    start = time.time()
    checkpoint = pfad + '.scan'
    local = sqlite3.connect(checkpoint)
    try:
        local.executescript('''
            CREATE TABLE IF NOT EXISTS scan (key TEXT PRIMARY KEY, value TEXT);
            CREATE TABLE IF NOT EXISTS gruppen (
                mid TEXT, aid INTEGER, first_ts REAL, last_ts REAL, bytes INTEGER,
                PRIMARY KEY (mid, aid));
            CREATE INDEX IF NOT EXISTS gruppen_aid ON gruppen(aid);
            CREATE TABLE IF NOT EXISTS neueste (mid TEXT PRIMARY KEY, aid INTEGER);
        ''')
        fingerprint = json.dumps(['scan-v1', datenbank.identitaet('mariadb'),
            ha.execute('SELECT @@server_id').fetchone()[0],
            ha.execute('SELECT MAX(schema_version) FROM schema_changes').fetchone()[0],
            list(time.tzname)], sort_keys=True)
        info = dict(local.execute('SELECT key,value FROM scan'))
        maximum = ha.execute('SELECT MAX(state_id) FROM states').fetchone()[0] or 0
        # A completed scan starts afresh. Never mix different targets or versions.
        if (info.get('fingerprint') != fingerprint or info.get('complete') == '1'
                or int(info.get('upper', '0')) > maximum
                or time.time() - float(info.get('started', '0')) > 86400):
            with local:
                for table in ('scan', 'gruppen', 'neueste'):
                    local.execute('DELETE FROM ' + table)
                info = dict(fingerprint=fingerprint, upper=str(maximum), cursor='0',
                            meta_cursor='-1', phase='states', started=str(time.time()), complete='0')
                local.executemany('INSERT INTO scan VALUES (?,?)', info.items())
        upper = int(info['upper'])
        resumed = int(info['cursor']) > 0 or info['phase'] != 'states'

        def speichern(**values):
            local.executemany('INSERT OR REPLACE INTO scan VALUES (?,?)',
                              ((key, str(value)) for key, value in values.items()))

        while info['phase'] == 'states':
            pruefen()
            cursor = int(info['cursor'])
            fortschritt.update(art='attribute', schritt=f'States blockweise lesen (ID {cursor}/{upper})')
            # PRIMARY key range limits the states before joining attribute JSON.
            rows = ha.execute('''SELECT s.state_id,s.metadata_id,s.attributes_id,
                    s.last_updated_ts,LENGTH(a.shared_attrs),a.attributes_id
                FROM (SELECT state_id,metadata_id,attributes_id,last_updated_ts FROM states
                      WHERE state_id > ? AND state_id <= ? ORDER BY state_id LIMIT ?) s
                LEFT JOIN state_attributes a ON a.attributes_id=s.attributes_id
                ORDER BY s.state_id''', (cursor, upper, BLOCK)).fetchall()
            pruefen()
            if not rows:
                with local:
                    speichern(phase='latest')
                info['phase'] = 'latest'
                break
            # Persist page and cursor together. An interrupted SQL page is retried.
            with local:
                for sid, mid, aid, ts, size, found in rows:
                    if found is not None:
                        local.execute('''INSERT INTO gruppen VALUES (?,?,?,?,?)
                            ON CONFLICT(mid,aid) DO UPDATE SET
                            first_ts=CASE WHEN first_ts IS NULL THEN excluded.first_ts
                                WHEN excluded.first_ts IS NULL THEN first_ts ELSE MIN(first_ts,excluded.first_ts) END,
                            last_ts=CASE WHEN last_ts IS NULL THEN excluded.last_ts
                                WHEN excluded.last_ts IS NULL THEN last_ts ELSE MAX(last_ts,excluded.last_ts) END,
                            bytes=MAX(bytes,excluded.bytes)''', (json.dumps(mid), aid, ts, ts, size or 0))
                speichern(cursor=rows[-1][0])
            info['cursor'] = str(rows[-1][0])

        while info['phase'] == 'latest':
            pruefen()
            fortschritt.update(schritt='Neueste Attribute blockweise prüfen')
            rows = ha.execute('''SELECT m.metadata_id,
                    (SELECT attributes_id FROM states s WHERE s.metadata_id=m.metadata_id
                     ORDER BY last_updated_ts DESC,state_id DESC LIMIT 1)
                FROM states_meta m WHERE m.metadata_id > ?
                ORDER BY m.metadata_id LIMIT ?''', (int(info['meta_cursor']), META_BLOCK)).fetchall()
            pruefen()
            with local:
                if not rows:
                    speichern(phase='output')
                    info['phase'] = 'output'
                    break
                local.executemany('INSERT OR REPLACE INTO neueste VALUES (?,?)',
                                  ((json.dumps(mid), aid) for mid, aid in rows))
                speichern(meta_cursor=rows[-1][0])
            info['meta_cursor'] = str(rows[-1][0])

        pruefen()
        fortschritt.update(schritt='Lokale Attributgruppen auswerten')
        neu = pfad + '.neu'
        if os.path.exists(neu):
            os.remove(neu)
        output = sqlite3.connect(neu)
        try:
            output.executescript(schema)
            # JSON keys distinguish NULL from real metadata IDs. SQLite's normal
            # composite UNIQUE constraint does not merge rows containing NULL.
            output.execute('''CREATE TABLE summen (mid TEXT,day TEXT,art TEXT,n INTEGER,bytes INTEGER,
                              PRIMARY KEY(mid,day,art))''')
            count = 0
            for mid, first, last, size, aid, uses, latest in local.execute('''
                    SELECT g.mid,g.first_ts,g.last_ts,g.bytes,g.aid,
                        (SELECT COUNT(*) FROM gruppen h WHERE h.aid=g.aid),n.aid
                    FROM gruppen g LEFT JOIN neueste n ON n.mid=g.mid'''):
                if count % 500 == 0:
                    pruefen()
                count += 1
                for art, ts in (('erst', first), ('letzt', last), ('frei', last)):
                    if art == 'frei' and (uses != 1 or latest == aid):
                        continue
                    output.execute('''INSERT INTO summen VALUES (?,?,?,?,?)
                        ON CONFLICT(mid,day,art) DO UPDATE SET
                        n=n+1,bytes=bytes+excluded.bytes''',
                        (mid, json.dumps(tag(ts) if ts is not None else None), art, 1, size))
            for mid, day, art, n, size in output.execute('SELECT mid,day,art,n,bytes FROM summen'):
                output.execute('INSERT INTO attr_tage VALUES (?,?,?,?,?)',
                               (json.loads(mid), json.loads(day), art, n, size))
            output.execute('DROP TABLE summen')
            pruefen()
            result = {'analyse_zeit': time.time(), 'analyse_dauer_s': round(time.time()-start, 1),
                      'zuordnungen': count, 'mit_frei': 1, 'scan_beginn': info['started'],
                      'scan_bis_state_id': upper, 'scan_fortgesetzt': int(resumed)}
            output.executemany('INSERT INTO info VALUES (?,?)', ((k, str(v)) for k,v in result.items()))
            output.commit()
        finally:
            output.close()
        pruefen()
        ersetzen(neu, pfad)
        with local:
            speichern(complete=1)
        return {'dauer_s': result['analyse_dauer_s'], 'zuordnungen': count, 'fortgesetzt': resumed}
    finally:
        local.close()
        ha.abort()
