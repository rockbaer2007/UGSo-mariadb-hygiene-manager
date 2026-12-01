"""Local-only synthetic scale check. Never accepts a HA address or real data."""
from contextlib import closing
import json
import os
from pathlib import Path
import secrets
import sqlite3
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'ugso_mariadb_hygiene/app'), str(ROOT/'tests')]
import pymysql
import analyse
import datenbank
import lastschutz
from fixtures import seed


def run():
    port = int(os.environ.get('UGSO_TEST_MARIADB_PORT', '13316'))
    if port not in (13316, 3306):
        raise ValueError('Only the isolated local test-server ports are supported')
    name = 'ugso_main_scale_' + str(os.getpid())
    user = 'ugso_scale_' + str(os.getpid())
    password = secrets.token_urlsafe(30)
    admin = pymysql.connect(host='127.0.0.1', port=port, user='root', autocommit=True)
    try:
        with admin.cursor() as cur:
            cur.execute(f'CREATE DATABASE `{name}` CHARACTER SET utf8mb4')
            cur.execute(f"CREATE USER '{user}'@'%%' IDENTIFIED BY %s", (password,))
            cur.execute(f"GRANT SELECT ON `{name}`.* TO '{user}'@'%'")
        admin.select_db(name)
        seed(admin, True)
        now = time.time()
        counts = {'states': 200000, 'statistics': 40000,
                  'statistics_short_term': 20000, 'events': 20000}
        with admin.cursor() as cur:
            for table, count in counts.items():
                pk, ts = ('state_id','last_updated_ts') if table == 'states' else (
                    ('event_id','time_fired_ts') if table == 'events' else ('id','start_ts'))
                mid = 'event_type_id' if table == 'events' else 'metadata_id'
                for start in range(10, count+10, 1000):
                    rows = [(i, 1 if table == 'events' else 1+i%2,
                             now - (i%400)*86400 + (i%300)) for i in range(start, min(start+1000, count+10))]
                    cur.executemany(f'INSERT INTO {table}({pk},{mid},{ts}) VALUES (%s,%s,%s)', rows)
                cur.execute(f'CREATE INDEX time_idx ON {table}({ts})')
        with tempfile.TemporaryDirectory(prefix='ugso-main-scale-') as tmp:
            path = str(Path(tmp)/'cache.db')
            opts = dict(db_host='127.0.0.1', db_port=port, db_name=name,
                        db_benutzer=user, db_passwort=password)
            begin = time.monotonic()
            with datenbank.feste_optionen(opts), lastschutz.begrenzt():
                result = analyse.analyse('mariadb', path, [], set(), set(), 10,
                                         struktur_pfad=str(Path(tmp)/'structure.db'))
            elapsed = time.monotonic()-begin
            abschnitte = analyse.versatz_abschnitte(now-401*86400, now)
            with closing(sqlite3.connect(path)) as cache, admin.cursor() as cur:
                for table, cache_table in [('states','st_tage'), ('statistics','lts_tage'),
                                           ('statistics_short_term','kurz_tage')]:
                    ts = 'last_updated_ts' if table == 'states' else 'start_ts'
                    sql = f'SELECT metadata_id,{analyse.tag_sql(ts,abschnitte)},COUNT(*) FROM {table} GROUP BY 1,2'
                    cur.execute(datenbank.sql_mariadb(sql))
                    expected = {(mid, int(day)): n for mid, day, n in cur.fetchall()}
                    actual = {(mid, day): n for mid, day, n in cache.execute('SELECT * FROM '+cache_table)}
                    assert actual == expected, table
                cur.execute('SELECT COUNT(*) FROM events')
                assert cache.execute('SELECT SUM(n) FROM ev_tage').fetchone()[0] == cur.fetchone()[0]
            print(json.dumps({'synthetic_rows_added': sum(counts.values()), 'main_seconds': round(elapsed, 2),
                              'sql_timeout_seconds': 5, 'budget_seconds': 180,
                              'structure_present': Path(tmp, 'structure.db').is_file(),
                              'all_day_counts_match_independent_group_by': True,
                              'version': '0.1.14', 'result': result}, ensure_ascii=False))
    finally:
        with admin.cursor() as cur:
            cur.execute(f'DROP DATABASE IF EXISTS `{name}`')
            cur.execute(f"DROP USER IF EXISTS '{user}'@'%%'")
        admin.close()


if __name__ == '__main__':
    run()
