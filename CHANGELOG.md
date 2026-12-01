# Changelog

## UGSo 0.1.15 — automatische Hauptanalyse und korrekter Abschluss

- Paketweise MariaDB-Hauptanalyse nach jeweils drei Minuten mit abbrechbarer 30-Sekunden-Entlastungspause automatisch fortsetzen. Derselbe Job bleibt aktiv; kein wiederholtes Starten. SQL-Zeitlimit und Abfragepausen erhalten, keine automatische Wiederholung bei SQL-Fehler oder Benutzerabbruch.
- Kein abschließender Zeitbudget-Fehlalarm nach erfolgreichem Speichern. Separate schwere Attributanalyse mit eigenem Drei-Minuten-Budget; ihre Unterbrechung wird ausdrücklich von der abgeschlossenen Hauptanalyse unterschieden.
- Pausenhinweis und Statusmeldungen DE/EN/FR. SQLite, Optionen, Anmeldung, Regeln und Löschfreigaben unverändert; keine Recorder-Löschung.

## 0.1.14 — Bounded, resumable MariaDB main analysis — 2026-12-01

- Replace full-table grouping of states, both statistics tables and events with indexed primary-key pages of at most 5,000 rows. Persist page aggregates and cursors together in an App-only checkpoint; retain the complete cache until successful publication.
- Preserve SQL timeout (five seconds), adaptive pauses and cooperative three-minute budget. Resume incomplete scans on the next explicit analysis start, reduce the next page size after error 1969, exclude later inserts by initial upper IDs, and reset completed/expired/different-source checkpoints.
- Reuse event counts in the structure view; page counts of large attribute/event payload tables, and limit column/attribute-length samples to 500 rows. Mark attribute-length samples and bytes explicitly in DE/EN/FR. SQLite grouping is retained.
- No changes to App settings, credential storage, rules or deletion permissions. This release has not been installed or run on HA; qualification uses isolated local data.
- Fresh verification: 119 Python and 17 UI tests passed, including real local MariaDB and synthetic SQLite preview. The bounded main analysis plus structure view completed 280,000 additional synthetic rows in 75.55 seconds with the five-second SQL timeout active; independent daily counts match.

## 0.1.13 – Translation fix and first collection release – 2026-12-01

- Protect inserted translations from later fragment replacements, correcting English “Attributess” in composed dialogs while retaining original text for language switches. Regression coverage in actual rendered dialogs and both backend prompts.
- All 112 Python tests passed with isolated real MariaDB; all 16 UI tests passed, including full synthetic SQLite HTTP preview. Version 0.1.13 is locally tested; HA database analysis was verified with 0.1.11 and updated notices with 0.1.12.
- Prominently credit Andreas Felsch / Raketenschnecke with fundamental design and original development. UGSo provides extensions and adaptations of RS DB Hygiene Manager under the original MIT attribution.
- Publish via the UGSo HA Apps collection, with ZIP and DE/EN/FR documentation. Explicitly document that local-to-repository App replacement requires deliberate settings/rule/data transfer; ordinary same-App updates retain data.

## 0.1.12 – Backend-specific notices – 2026-12-01

- Render the notice from the configured database type in the existing status response; neutral text until the type is known. No new request or credential exposure.
- SQLite analysis confirmation no longer claims MariaDB's SQL timeouts/pauses, and the attribute dialog no longer promises resumable MariaDB pages. MariaDB retains its documented limits. DE/EN/FR, including backend/locale changes.
- All 112 Python tests passed with isolated real MariaDB, including dump restoration; all 15 UI tests passed with the synthetic SQLite HTTP preview. Existing settings, database operations and cache formats unchanged.
- Local update and collection package prepared only. HA .193 still has the verified 0.1.11; publication and upstream message remain on hold.

## 0.1.11 – Distinguish login from missing Recorder schema – 2026-12-01

- Release preparation remains local at the user's request; publish through the UGSo HA Apps collection only after the pending SQLite live check and renewed approval. Upstream message drafted, not sent.
- Fresh local verification: all 112 Python tests passed with real MariaDB, including dump restoration; all 14 UI tests passed with the synthetic SQLite HTTP preview. App 0.1.11 also verified on .197: settings and boot preserved, connection/schema 53 successful, DE/EN/FR checked, deletion integration disabled at test completion.

- Pi 5 .177: qualified history-preserving Recorder migration to MariaDB 11.8.9, all 13 tables and historical values verified before/after restart, original SQLite retained. Read-only App analysis completed in 29.8 seconds; DE/EN/FR checked, test integration disabled afterwards, three full backups retained. Administrative one-shot workflow, not an automatic App migration feature.

- Successful connections to a fresh or incomplete database now report a missing Recorder schema instead of suggesting a wrong password. Missing schema-version rows are handled separately from authentication/transport failures.
- Read-only metadata queries; no initialization, data migration, permission changes or Recorder reconfiguration. Preserve generic redaction for driver errors. DE/EN/FR messages.
- 106 Python tests passed with real local MariaDB, including empty-database preservation, partial schema, missing version marker and credential redaction; 13 UI tests passed, optional preview skipped.

## 0.1.10 – Count preview interface – 2026-12-01

- Add a compact, independent count-only form with analysis suggestions, explicit statistic ID and local cutoff. Clear stale results when inputs change.
- Display fresh Recorder counts and zero deletions; block duplicate requests, reject inconsistent replies and never retry automatically. DE/EN/FR labels and locale-aware dates/numbers.
- All 101 Python tests with real local MariaDB and all 14 UI tests passed. Settings and checkpoint formats unchanged; live tests documented separately.
- Verified on .197: settings preserved, 191 matching old short-term rows counted, zero deleted, integration disabled again. MariaDB installed on .177; Recorder migration pending to preserve history.

## 0.1.9 – Read-only App-to-Recorder count preview – 2026-12-01

- Add an Ingress-only backend endpoint for one explicit short-term statistic and past cutoff. Fixed `nur_zaehlen=true`, no metadata cleanup, no broad selection and no deletion worker.
- Reject write options, wildcard names, invalid cutoffs, running jobs, inactive services and inconsistent count responses. Do not retry failed responses or expose transport credentials.
- Exercise App dispatch through the actual Recorder task and SQLAlchemy adapter against synthetic local MariaDB. No source rows or Recorder caches changed by the preview.
- 101 Python tests passed, including HTTP access/payload guards. Backend only, no new UI control yet. Local build; .197 left untouched on 0.1.8, no further deletion, installation or publication.

## 0.1.8 – Clean read-connection shutdown – 2026-11-30

- Separately authorized live deletion test on .197: fresh HA/MariaDB/App backup, integration installed, Recorder preview 192/0, exactly one old short-term test row removed, 191 remain. Protected snapshots unchanged; integration disabled and purge services absent afterwards, settings preserved. No general purge authorization.
- Close the fully read Recorder connection normally before local attribute output.
- When cancelling, discard the closed connection's streaming result without draining unread rows. Prevent PyMySQL cursor/result destructors from reading the closed socket; repeated cleanup is safe.
- Reproduce the 0.1.7 warning with a real local MariaDB and verify saved-output resume, normal close, abort and an already closed transport without unraisable exceptions.
- 88 Python tests passed with local MariaDB; nine UI tests passed, optional preview test skipped. Updated on .197: five successful connection checks, no new cleanup warning since App start. Settings, cache and checkpoint preserved; no long scan repeated, no deletion integration installed and no publication.

## 0.1.7 – Local deletion qualification – 2026-11-30

- Resume local attribute aggregation and cache publication in paused 500-row pages; retain the completed Recorder-read checkpoint when the final phase stops.
- Replace repeated full reference counts with an indexed existence check. Recover interrupted legacy output journals and avoid duplicate NULL-key rows after resume.
- 0.1.6 live long test completed all database reads; external guard stopped local output at 25.23 percent App CPU. Corrected output completed on the PC and .197: 1,309,719 groups, 16,700 identical rows, intact files and no duplicate keys. Settings preserved; all permissions off again.
- Eight supervised live segments took 28 minutes 20 seconds. Across 112 samples per App, CPU peaked at 8.92 percent (App) and 5.71 percent (MariaDB). Nonfatal PyMySQL cursor-cleanup warning remains open before publication.
- Commit each selected row batch together with its unreferenced payload cleanup; evict Recorder caches after every committed batch, even if a later batch fails.
- Protect shared payloads, newest states and missing-timestamp references. Validate finite cutoffs and integer row limits.
- Clear statistic metadata only after both long- and short-term tables are empty; preserve the explicit table and row limit.
- Bound MariaDB purge calls to 500 rows, pause outside the Recorder thread and scope five-second SQL / two-second lock limits to each statement.
- Cover the actual SQLAlchemy adapter, timeouts, partial failures, limits, preview and complete synthetic dump restoration locally. Deletion integration not installed on HA; no production deletion approval implied.

## 0.1.6 – Reliable elapsed time and cancellation status – 2026-11-30

- Return monotonic server elapsed time so browser clock differences cannot inflate job duration.
- Replace the blocking cancellation alert with pending-button and neutral paused status.
- Refresh after cancellation, serialize status requests and rearm polling even after errors.
- Correct English Auto label. Preserve credentials, analysis permissions and resumable checkpoints.
- Local verification: 41 Python tests including MariaDB and ten UI/DOM tests; no HA update yet.

## 0.1.5 – Resumable attribute pages – 2026-11-30

- Replace MariaDB attribute grouping per entity with primary-key pages of at most 500 states.
- Persist page groups and cursor atomically in an App-only SQLite checkpoint; manually resume after interruption.
- Page latest-attribute checks and publish the final cache only after completion. Preserve existing views and caches.
- Add a separate permission-gated Start / resume attributes button in DE/EN/FR.
- Reset completed, changed-target/schema or day-old checkpoints; bound the scan to its initial upper state ID.
- Scan-period observations, not a live transaction snapshot. Load protection from 0.1.4 remains active.

## 0.1.4 – Analysis load protection – 2026-11-30

- Disable startup/night scans and heavy attributes by default; preserve existing options and caches.
- Analysis-only MariaDB sessions: five-second SQL limit, adaptive pauses and cooperative three-minute run budget.
- Cancel analysis button; release connections and keep completed results on cancellation.
- Preserve all views, DE/EN/FR controls and deletion guards. No CPU quota or resumable full scan promised.
- 0.1.3 live main analysis succeeded; full attributes stopped due to reported host load. 0.1.4 remains local.

## 0.1.3 – Bounded attribute queries – 2026-11-30

- Group MariaDB attributes per entity instead of one whole-Recorder GROUP BY. Retain read-only sessions and the existing statement timeout.
- Read all entity IDs before checking their newest states, avoiding nested streaming cursors skipping later entities.
- Compare attribute grouping against SQLite, including latest-state protection, shared attributes, orphaned IDs and NULL IDs.
- Live 0.1.2: preserved connection and schema 53; DATETIME structure snapshots verified. Full attribute analysis still requires the 0.1.3 live check.

## 0.1.2 – MariaDB structure snapshots – 2026-11-29

- Convert native MariaDB DATETIME results to SQLite-compatible text before JSON snapshots.
- Reproduce the real Recorder schema_changes DATETIME column in local integration tests.
- Live 0.1.1 on HA 2026.11.3: corrected a stored password placeholder without changing other options; connection and schema 53 verified, 4,462 entities analysed. No Recorder deletion or deletion integration.

## 0.1.1 – Linux package preparation – 2026-11-29

- Enforce LF line endings for shell scripts and Dockerfile, including Windows checkouts.
- Fix detected CRLF in the App startup script before the first HA installation.
- No changes to database operations or deletion permissions.

## 0.1.0 – Local test build – 2026-11-29

- Separate UGSo App/integration identity; upstream MIT attribution retained.
- Read-only MariaDB adapter, streamed analysis, schema checks and estimated sizes.
- MariaDB-compatible values, event drilldown and bounded deletion SQL.
- Recorder target checks, stale-source guards and password redaction.
- Preserved cockpit/charts/tables/rules/previews/logs/forecasts with UGSo shell.
- Local DE/EN/FR bundles and HA metadata; saved theme/language buttons.
- Synthetic local MariaDB, SQLite, HTTP, DOM and preview regression tests.
- No Home Assistant installation, production database access or public release.
