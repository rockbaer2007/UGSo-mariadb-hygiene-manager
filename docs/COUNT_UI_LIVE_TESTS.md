# Zählvorschau 0.1.10 und Raspberry-Vorbereitung – 01.12.2026

## Lokale Prüfung

Vor Änderungen vollständiges Git-Bundle unter
`M:/backups/UGSo-mariadb-hygiene-before-0.1.10-20261201.bundle` geprüft.
101 Python-Tests mit echter lokaler MariaDB 11.4.5 und 14 UI-Tests bestanden,
einschließlich synthetischer Gesamtvorschau. Neue DOM-Tests prüfen ausschließlich
Zählpayload, doppelte Anfragen, ungültige Antworten, deaktivierte Integration,
Vorschläge, Sprachwechsel und das Verwerfen veralteter Ergebnisse.

## Sicherungen und Testgrenzen

.197: App-Sicherung `50d809dd`, ursprüngliche Version 0.1.8, Einstellungen-Hash
privat gesichert, alle vier Freigaben aus. Frühere HA/MariaDB-Sicherungen erhalten.

.177: manuelle Vollsicherung vom 01.12.2026 09:43, 195.38 MB, einschließlich
Einstellungen und Verlauf, aller sechs bestehenden Apps, Medien, Share und
lokaler Apps. Im Frontend als `Custom backup 2026.11.3` gespeichert.
Offizielle MariaDB-App 4.0.0 installiert, Recorder noch nicht umgestellt.

Nutzerauftrag: Historie erhalten; Migration zuerst prüfen. Home Assistant weist
ausdrücklich darauf hin, dass Datenbankwechsel die Historie verlieren können und
Migration nicht unterstützt wird:
https://www.home-assistant.io/integrations/recorder/

Keine weitere Recorder-Löschung freigegeben. Keine automatische Übernahme einer
leeren Datenbank. Live-Ergebnisse erst nach tatsächlicher Prüfung ergänzen.

## .197 – erfolgreich

App 0.1.10 gestartet; ursprünglicher Einstellungen-Hash unverändert, alle vier
Freigaben aus. Integration 0.1.8 unverändert vorhanden. Bei deaktivierter Integration
verweigert die App die Vorschau mit verständlichem Hinweis.

Nach ausdrücklicher Nutzerbestätigung kurz aktiviert. Die neue Oberfläche zählte
für `sensor.fake_wecker` strikt vor dem 29.11.2026 00:00 CET **191 passende alte
Zeilen, 0 gelöscht**. Ergebnis und Zeitgrenze in DE/EN/FR geprüft; deutsche
Oberflächensprache wiederhergestellt. Integration anschließend wieder deaktiviert;
Frontend bestätigt „Durch Benutzer deaktiviert“. Kein allgemeiner Löschlauf,
keine erneute Vollanalyse und kein HA-Neustart auf .197.

## .177 – Migration noch offen

Vorhandener Recorder verwendet SQLite ohne explizite recorder/db_url-Konfiguration.
Präzisierte Dateigröße: **7.385.088 Bytes, rund 7,4 MB** (nicht 73,9 MB).
Schema 53, letzter state_id bei Prüfung 141189, keine Langzeitstatistikzeile.
Rund 167 GB frei. Konsistente Kopie mit SQLite-Backup-API erstellt, Original
nur lesend geöffnet. Kopien auf HA:

- `/share/ugso-177-before-migration-20261201.db`
- `/config/atlas_backups/ugso-177-migration-copy.bin`

Die Erweiterung `.bin` macht die Kopie im vorhandenen Code-Server-Dateibaum
sichtbar; Inhalt bleibt SQLite. Keine Änderung der laufenden Recorder-Konfiguration.
MariaDB 4.0.0 installiert, noch gestoppt und nicht eingebunden. Eigene App und
Integration auf .177 noch nicht installiert: Pakettransfer zum PC-Port 4192
lief in einen Verbindungs-Timeout; deshalb keine Dateien daraus bereitgestellt.
Der anschließend über Code Server gestartete Download der Historiekopie liegt
auf dem PC bislang nur als `.crdownload` vor und wird nicht als geprüfte Sicherung
oder Migrationsquelle verwendet. Browsersteuerung danach unterbrochen; zur Prüfung
des Downloads an den Nutzer übergeben. Vollsicherung auf HA bleibt erhalten.

Der Nutzer hat ausdrücklich dem eigenen `/config`-Ordner im vorhandenen Studio
Code Server vertraut, damit das Terminal genutzt werden kann. Keine weitere
Sicherheitsfunktion geändert, kein neuer SSH-Dienst oder Netzwerkport auf HA geöffnet.
Zwei HA-Backups sichtbar, daher derzeit keine Bereinigung erforderlich.
