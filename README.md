# UGSo MariaDB Hygiene Manager

MariaDB support and a multilingual UGSo interface for the Home Assistant Recorder.
Fork of [RS DB Hygiene Manager](https://github.com/Raketenschnecke/rs-db-hygiene-manager)
by Andreas Felsch. The original [MIT license and copyright](LICENSE) are retained.

**Local build 0.1.10:** the Deletion tab now offers an explicit count-only form,
with a statistic ID, local cutoff, fresh result and DE/EN/FR labels. No permissions,
rules or Recorder rows are changed. All 101 Python tests with local MariaDB and
14 UI tests passed. Updated on .197 with settings preserved: 191 matching old
short-term rows counted, zero deleted; integration disabled again. On .177,
MariaDB is installed; Recorder migration remains pending to preserve history.
[Live test and migration status](docs/COUNT_UI_LIVE_TESTS.md).

**0.1.11:** connection checks distinguish a successful login from an empty or
incomplete Recorder schema. They never create tables or switch Recorder. DE/EN/FR
messages; 106 Python tests with real local MariaDB and 13 UI tests passed (optional
preview skipped). The Raspberry Pi history was migrated and verified before switching
Recorder to MariaDB; the original SQLite file is retained as a pre-cutover copy.
Verified on .177 after full backup 0088fbdc: settings preserved and the corrected
message works in DE/EN/FR. Recorder now uses MariaDB on .177: all 13 tables preserved,
30,358 historical states and 5,764 events retained, history API verified. Read-only
analysis completed in 29.8 seconds; integration disabled again after testing.
[Migration evidence](docs/RECORDER_MIGRATION_177.md).

**Local build 0.1.9:** a read-only App-to-Recorder count preview for one short-term
statistic and past cutoff is implemented as an Ingress backend API. Write options
are rejected; no deletion worker starts. 101 Python tests passed, including the
actual task and SQLAlchemy adapter on synthetic local MariaDB. No UI button yet,
no update on .197 and no further deletion. [Test report](docs/APP_COUNT_PREVIEW_TESTS.md).

**0.1.8:** the PyMySQL cleanup warning is fixed and covered by real local
MariaDB regression tests. 88 Python tests and nine UI tests passed; the optional
preview test was skipped. Installed on .197: five successful connection checks,
no new PyMySQL warning since startup. Settings, cache and checkpoint unchanged;
all permissions off. No long scan repeated. [Cleanup test report](docs/CONNECTION_CLEANUP_TESTS.md).

**Authorized one-row live test:** integration 0.1.8 installed on .197, Recorder
preview returned 192 candidates and zero changes. Exactly one old short-term row
of `sensor.fake_wecker` was removed; 191 remain, protected snapshots unchanged.
Integration disabled afterwards, purge services absent, App permissions off and
settings preserved. [Live deletion report](docs/DELETE_SMOKE_RESULT_197.md).

**Local test build 0.1.7:** deletion batches, Recorder cache updates, MariaDB
timeouts and metadata protection have been strengthened. 85 Python tests passed,
including real local MariaDB transactions and full synthetic dump restoration.
See the [deletion test report](docs/DELETE_TESTS.md). The App is installed on .197;
the 0.1.7 work did not authorize production deletion. The later one-row 0.1.8 test
is documented separately above; it grants no permission for further deletion.
Local attribute aggregation and cache publication now also use resumable,
paused pages. The saved 1,309,719-group checkpoint completed on the PC;
the corrected final phase also completed on .197. [Output test report](docs/OUTPUT_TESTS.md).

**0.1.6:** elapsed time comes from the server's monotonic clock,
independent of browser time. Cancellation no longer blocks with an alert and has
a neutral status. Polls are serialized and rearmed after errors. Corrected English
“Auto”. Verified on .197; saved checkpoints remain compatible.

**Earlier 0.1.7 test on .197: saved attribute output completed and verified.**
Eight supervised segments completed in 28 minutes 20 seconds: 1,309,719 groups,
16,700 output rows, identical to the local reference, no duplicate keys and intact
SQLite files. Across 112 samples per App, CPU peaked at 8.92 percent for the hygiene
App and 5.71 percent for MariaDB; these are sampled App metrics, not total host load.
All options, including credentials, match the pre-update checksum. All analysis
and deletion permissions are off again. A nonfatal PyMySQL connection-cleanup
warning did not prevent completion; the 0.1.8 connection-close fix is now verified on .197.
Short attribute runs with cancellation and resume have also been verified across the update.
Connection, Recorder schema 53, structure and main analysis were verified there.
The earlier 0.1.6 load stop was resumed without rereading completed source pages.
All cockpit, chart and table views remain available.

### Load protection in 0.1.4

- Startup and nightly scans default to off (`analyse_automatisch`).
- Attributes require separate permission (`attribut_analyse_freigegeben`).
- Analysis jobs limit MariaDB statements to five seconds and pause between queries:
  at least 0.5 seconds, increasing with query duration up to 30 seconds.
- A cooperative three-minute run budget and a Cancel analysis button prevent further
  queries. An in-flight SQL statement may continue until its time limit.
- This is not a CPU quota. Individual queries may still cause load spikes. Large
  databases may exceed these limits; there is no automatic resume or false full result.
- Credentials and completed local results were preserved during the update.
  Cancellation and resume were verified in two short runs on .197. The later
  0.1.7 completion test and its measured load are documented above.

### Resumable attributes in 0.1.5

MariaDB reads at most 500 states per primary-key page and checks latest attributes
in pages of 100 entities. Each completed page commits its groups and cursor together
to the App's own `attribute.db.scan`. After cancellation or timeout, the separate
Start / resume attributes button manually continues at the last saved page without
repeating main analysis. The button requires explicit attribute permission.

The final attribute cache is replaced only after completion. Changed targets or schemas,
completed scans and checkpoints older than 24 hours start afresh. New states above the
initial upper ID belong to the next scan. Live edits and Recorder purges are not frozen:
results are observations over the scan period, not a transaction snapshot.
Checkpoints store IDs, timestamps and sizes, not attribute JSON contents or passwords.
Both deletion switches remain off. The subsequently installed integration is disabled after the one-row test.
See the [live test report](docs/LIVE_TEST_197.md).
Local verification: 41 Python tests including MariaDB 11.4.5 and ten UI/DOM tests passed.
On .197: approximately 10.5 and 12.5 seconds according to server logs. Across six
samples, App CPU was 0–1.16 percent and MariaDB CPU 0.08–0.26 percent. These are
per-App statistics, not total host load or a guarantee for a long scan.
Additional 0.1.6 run: about 8.6 seconds, displaying 0–8 seconds and immediately
showing a neutral cancelled status without a dialog or reload. Across three samples,
App CPU peaked at 0.97 percent and MariaDB at 0.17 percent. All permissions were reset to off.
The three-minute section was also verified live: automatic pause after 180 seconds
and an advanced saved cursor. Across 23 samples per App during the run, peak CPU
was 1.51 percent for Hygiene and 0.86 percent for MariaDB. Permissions were reset to off.
A complete scan including the final phase has not yet been qualified.

[Deutsch](README.de.md) · [Français](docs/fr/README.md) · [Upstream documentation (historical SQLite version)](docs/UPSTREAM_README.md)

## What is retained

The cockpit, summary tiles, table relationships, ring charts, entity/event tables,
recommendations, rule checks, deletion previews, logs and forecasts are retained.
The UGSo header provides Auto / Light / Dark and DE / EN / FR buttons, with saved
preferences, compact controls and a full-width workspace.

The DE/EN/FR bundles are shipped locally, including help fragments and HA metadata.
EN/FR were machine-assisted, with reviewed primary controls and placeholder/key
checks; a full human linguistic review of every inherited help paragraph is pending.
No translation service is contacted by the installed application.

## Database access

- Choose `mariadb` (default) or the compatible SQLite read path.
- Configure `db_host`, `db_port`, `db_name`, `db_benutzer` and `db_passwort` in App options.
- The official MariaDB App normally uses `core-mariadb:3306`.
- Use a separate account with **SELECT only** on the Recorder database.
- `db_tls_ca` optionally enables TLS with CA and hostname verification.
- The App uses read-only MariaDB sessions, bounded query time and streaming reads.
- Passwords are excluded from browser status responses and database error messages.
- Internal application caches, rules and logs remain in the App's own data directory.

Recorder credentials are not copied automatically. Keep the existing Recorder
`db_url`; this App does not migrate or replace the Recorder database.

Table/index sizes are **estimates** from `information_schema`, not filesystem
measurements. Deleted InnoDB rows may leave reusable space without reducing the
server's files. No automatic `OPTIMIZE TABLE` is performed. SQLite VACUUM/repack
instructions in the historical documentation apply only to SQLite.

## Controlled deletion

The separate integration domain and App slug are `ugso_mariadb_hygiene`.
The upstream `rs_db_hygiene` installation and data are not overwritten or imported.
MariaDB deletion requires the UGSo integration, an enabled deletion switch, an
up-to-date analysis, a supported Recorder schema and a reviewed preview.

Writes run through Home Assistant's Recorder queue and its connection. The target
database name and MariaDB server ID are checked against the analysis target.
Changing the connection invalidates the previous analysis for deletion. Shared
event/attribute data and Recorder cache eviction retain the upstream protections.
The initial schema allowlist remains **53**; other schemas fail closed for deletion.

Keep HA's existing automatic purge enabled until the replacement policy and
scheduled cleanup are qualified. Retention rules cannot restore data HA already purged.

## Local development and checks

```sh
python -m venv .venv
# Activate the virtual environment for your operating system.
python -m pip install -r requirements-dev.txt
npm ci
python -m unittest discover -s tests -v
npm run test:ui
```

For real MariaDB tests, use an **isolated local test server** with an empty root
password and set `UGSO_TEST_MARIADB_PORT` to its loopback port. Tests create and
remove only their synthetic database/account. Never point this suite at a customer's server.
Without that variable the MariaDB tests are explicitly skipped.

`python scripts/preview.py` starts a synthetic UI/API preview on
`http://127.0.0.1:4189/` without Supervisor discovery or HA connections. While it
is running, set `UGSO_PREVIEW_TEST=1` and run `node --test tests/preview.test.mjs`.
DOM tests do not replace visual verification in a real HA browser.

See [local verification](docs/LOCAL_TESTS.md), [roadmap](ROADMAP.md) and
[changelog](CHANGELOG.md). No HA installation or GitHub release is performed by these commands.
