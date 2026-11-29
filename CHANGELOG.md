# Changelog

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
