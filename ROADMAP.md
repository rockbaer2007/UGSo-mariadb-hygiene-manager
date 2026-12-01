# UGSo MariaDB Hygiene Manager – Roadmap

## Update 0.1.14 — 01.12.2026

- Repo-App 0.1.13 auf .197 lesend geprüft: Verbindung/Schema korrekt, Regelimport
  mit 11 Regeln erfolgreich. Hauptanalyse-GROUP-BY überschritt SQL-Limit 1969.
- Korrektur 0.1.14: begrenzte ID-Pakete und lokale atomare Prüfpunkte der Hauptanalyse,
  Struktur-Folgeabfragen begrenzt, Abbruch/Wiederaufnahme und Cache-Erhalt geprüft.
- 119 Python- und 17 UI-Tests erfolgreich; 280.000 zusätzliche künstliche Zeilen
  mit echter lokaler MariaDB in 75,55 Sekunden, identische Tageszahlen.
- [Prüfbericht](docs/RELEASE_0.1.14.md). HA bleibt unverändert; echte HA-Prüfung
  des neuen Hauptanalysepfads noch offen. Kein Recorder gelöscht.

## Veröffentlichung 0.1.13 – am 01.12.2026 veröffentlicht

- Nutzer hat Korrektur des Übersetzungsfehlers, Veröffentlichung, Doku und Nachricht
  an Raketenschnecke ausdrücklich freigegeben. Grundlegende Entwicklung im Original
  verorten; UGSo hat erweitert und angepasst. Keine HA-Installation daraus ableiten.
- Verbindliches Veröffentlichungsziel: UGSo-Sammelrepo `ugso-ha-mqtt-addons`.
  Das eigene Fork-Repo bleibt Quell-/Entwicklungsrepo; keinen zusätzlichen
  App-Repository-Eintrag als primären Installationsweg bewerben.
- README DE/EN/FR trennt MariaDB-Live-Prüfung von SQLite-Lesepfad und nennt
  Lastmaßnahmen, Messgrenzen, Attribution und getrennte App-Installationen.
- Frisch lokal: 112 Python-Tests mit echter MariaDB und alle 14 UI-/DOM-Tests
  einschließlich künstlicher SQLite-HTTP-Vorschau erfolgreich.
- .193: SQLite-Verbindung, Hauptanalyse (0,4 s; 97.208 Zustände, 507 Entitäten),
  Diagramme, Tabellen und Sprachwechsel erfolgreich geprüft. Vollsicherung
  1ce26637, Recorder-Konfiguration erhalten, keine Löschung oder Löschintegration.
- Lokal 0.1.12: backendabhängiger Hinweisstreifen und Analyse-/Attributdialog
  DE/EN/FR umgesetzt; 112 Python- und 15 UI-Tests erfolgreich, ZIP vorbereitet.
- 0.1.12 vom Benutzer auf .193 installiert; SQLite-Verbindung und neue Hinweise/
  Hauptanalyse-Dialoge DE/EN/FR erfolgreich geprüft, ohne neuen Job. Freigaben aus.
- In 0.1.13 geschützt übersetzte Fragmente nicht erneut ersetzen; englischer Fehler
  „Attributess“ lokal korrigiert, alle 112 Python- und 16 UI-Tests erfolgreich.
- Veröffentlichung mit ZIPs im Sammelrepo und Quellrepo abgeschlossen; Release-CI
  einschließlich Docker amd64/aarch64 erfolgreich. Doku DE/EN/FR gebaut und geprüft.
- Nachricht an Raketenschnecke gesendet: https://github.com/Raketenschnecke/rs-db-hygiene-manager/issues/1
- Weiter offen: SQLite-Attribut-/Löschprüfung auf HA und geprüfte vollständige
  App-Datenmigration von lokaler zur Repo-Installation. 0.1.13 noch nicht auf HA.
- [Freigabe-/Prüfstand](docs/RELEASE_0.1.11.md) und
  [gesendete Nachricht](docs/UPSTREAM_MESSAGE_DRAFT.de.md).
- Historische Sitzungsnotizen unten sind keine offenen aktuellen Aufträge.

## Wiederaufnahme – 01.12.2026

- **Abgeschlossen: .177 Recorder mit erhaltener Historie an MariaDB angebunden.**
  Download nach Nutzerhinweis vollständig, SHA und SQLite-Integrität korrekt.
  Lokale Qualifizierung aller 13 Tabellen, künstlicher Grenzwerte, Nichtleer-
  Schutz, Auto-ID-Schreiben mit Rollback und Dump-Wiederherstellung bestanden.
- Nach frischer Vollsicherung 6565f53b Core angehalten, Schlusskopie mit 30.358
  States und 5.764 Events importiert, alle Zeilen/Werte/Indizes/Referenzen geprüft,
  db_url als !secret ergänzt und Core gestartet. Historie per HA-API verfügbar,
  neue Recorder-Zeilen in MariaDB nachgewiesen; Original-SQLite unverändert behalten.
- App 0.1.11 auf .177 erfolgreich verbunden und Leseanalyse in 29,8 Sekunden
  abgeschlossen, DE/EN/FR geprüft. Hygiene-Integration loaded und Dienste geprüft,
  danach deaktiviert; sämtliche App-Freigaben aus. Keine Recorder-Löschung.
- Vollsicherung nach Umstellung 4d85969e. Drei vollständige Backups erhalten:
  0088fbdc, 6565f53b, 4d85969e; Teilbackups nicht angefasst. 106 bestehende Python-
  Tests sowie sechs neue Rückfalltests bestanden. Keine Veröffentlichung/kein Push.
- Auch nach abschließender Sicherung Recorder-Schreiben per genau einem eigenen
  Probeereignis in MariaDB und App-Verbindung Schema 53 bestätigt. Kein Geräte-
  service aufgerufen. App bleibt für den Nutzer als geprüftes Cockpit geöffnet.
- [Migrationsnachweis](docs/RECORDER_MIGRATION_177.md). .197 unverändert auf
  geprüftem Stand 0.1.10. Offen bleiben allgemeine Produktfreigabe bzw. zusätzliche
  Löschumfänge; aus diesem Auftrag keine weitere Löschfreigabe ableiten.
- Frühere Hinweise unten zum .crdownload und offenen Recorder-Wechsel sind jetzt
  historische Zwischenschritte, keine aktuellen Blockaden.

- Neuester Stand **0.1.11**, lokales ZIP vorbereitet und auf .177 nach echter
  Vollsicherung **0088fbdc** eingespielt. MariaDB und App laufen; eigener SELECT-
  Benutzer, erfolgreicher lesender SQL-Zugang. Alle Freigaben aus, Einstellungen-
  und Konfigurations-Hashes unverändert. Recorder bleibt auf SQLite.
- Leeres MariaDB-Ziel hatte eine irreführende Passwort-/Verbindungsfehlermeldung
  ausgelöst. Korrigiert: Anmeldung von fehlendem Recorder-Schema unterscheiden,
  keine Tabellen erzeugen oder Recorder umstellen. Live-Meldung DE/EN/FR geprüft.
- 106 Python-Tests mit echter lokaler MariaDB und 13 UI-Tests bestanden; optionale
  Gesamtvorschau übersprungen. Git-Bundle vor 0.1.11 geprüft.
- SQLite-Kopie auf HA unverändert und quick_check=ok: 7.385.088 Bytes, 30.257 States,
  5.723 Events, Schema 53; keine Statistiken. 141189 war eine höchste ID, keine
  Zeilenanzahl. Anmeldungen nur privat auf HA gespeichert, nicht ausgegeben.
- Drei Backups insgesamt vorhanden: e07c5643 und 479c7d67 sind laut Supervisor
  partial, 0088fbdc ist full. Die frühere Bezeichnung Vollsicherung für 479c7d67
  wird im aktuellen Prüfbericht korrigiert. Keine Bereinigung erforderlich.
- **Offen:** Historiedownload weiterhin nur .crdownload. Nutzer hat „behalten“
  geantwortet; Rückfrage nach tatsächlichem Abschluss bzw. anderem Speicherpfad
  gestellt. Nicht umbenannt oder als fertige Migrationsquelle gelesen. Danach
  zuerst isolierte Migration prüfen; noch kein HA-Neustart oder Aktivieren der
  bereitgestellten Integration 0.1.11 auf .177. .197 unverändert geprüft auf 0.1.10.
- Keine Recorder-Löschung und keine Veröffentlichung/kein Push. Aktuelle Details:
  [Prüfbericht](docs/COUNT_UI_LIVE_TESTS.md). Ältere Angaben unten sind historisch.

- Aktueller Folgestand 0.1.10: Zählvorschau-Oberfläche DE/EN/FR fertig, alle
  101 Python-Tests mit echter lokaler MariaDB und 14 UI-Tests bestanden.
- Auf .197 nach App-Backup 50d809dd aktualisiert. Einstellungen-Hash erhalten,
  alle Freigaben aus. Über die Oberfläche 191 passende alte Kurzzeitzeilen von
  sensor.fake_wecker vor 29.11.2026 00:00 CET gezählt, 0 gelöscht. DE/EN/FR geprüft;
  Integration nach explizit erlaubter Aktivierung wieder deaktiviert.
- .177: aktuelle Vollsicherung 195.38 MB vom 01.12. 09:43 geprüft, MariaDB 4.0.0
  installiert, noch gestoppt. Vorhandene SQLite-Historie 7.385.088 Bytes, Schema 53,
  konsistente Kopien auf HA erstellt. Recorder unverändert, Migration zuerst prüfen.
  Eigene App/Integration auf .177 noch nicht installiert. Direkter Transfer zum PC
  nicht erreichbar; Code-Server-Download nur .crdownload, Browser an Nutzer übergeben.
- Nächster Schritt: Download in Chrome prüfen und Steuerung zurückgeben; Kopie
  verifizieren, Migration zunächst isoliert qualifizieren. Kein Umschalten auf eine
  leere Datenbank. Keine weitere Löschung oder Veröffentlichung freigegeben.
- [Aktueller Prüfbericht](docs/COUNT_UI_LIVE_TESTS.md), ZIP 0.1.10 lokal unter
  M:/backups. Ältere Einträge unten sind der historische Stand vor dieser Prüfung.

- Nutzerauftrag zum Fortsetzen; gespeicherten Stand geprüft. Keine neue Freigabe
  für zusätzliche Recorder-Löschungen oder Veröffentlichung daraus ableiten.
- 0.1.9 ausschließlich lokal vorbereitet: App-Recorder-Zählvorschau für genau eine
  Kurzzeitstatistik und vergangene Grenze, ohne Schreiboptionen oder Lösch-Worker.
- 101 Python-Tests einschließlich tatsächlichem Aufgabencode und SQLAlchemy-Adapter
  mit künstlicher lokaler MariaDB bestanden. App-API, Ingress-Zugang, Fehler und
  Daten-/Cache-Erhalt geprüft. [Prüfbericht](docs/APP_COUNT_PREVIEW_TESTS.md).
- Vor Änderung verifiziertes Git-Bundle; Einstellungen und Checkpoint-Format unverändert.
  Heute kein Zugriff oder Update auf HA, keine weitere Recorder-Zeile gelöscht.
  Letzter dokumentierter .197-Stand bleibt 0.1.8 mit deaktivierter Integration.
- Offen: Oberfläche für die neue Backend-Zählvorschau und gesondert abgestimmte
  reine Live-Prüfung der App-Anbindung. Noch keine allgemeine Löschqualifizierung.

## Gesicherter Feierabendstand – 30.11.2026

- Nutzer beendet die Arbeit für heute. Keine weiteren HA-Zugriffe, Installationen,
  Löschtests oder Veröffentlichungen ohne neuen Auftrag beginnen.
- Auf .197 läuft App 0.1.8. PyMySQL-Korrektur lokal und Verbindungsabschluss live geprüft.
- Integration 0.1.8 installiert, nach erfolgreichem Einzeltest durch Benutzer deaktiviert;
  purge/purge_states nicht mehr registriert. Alle vier App-Freigaben false.
- Frische Vorhersicherung 298705aa enthält HA, MariaDB und eigene App. Ältere
  Sicherungen und PC-Kopie der Vorbereitungssicherung 99208f81 erhalten.
- Echte Recorder-Vorschau: 192 Kandidaten, 0 Änderungen. Danach genau eine alte
  Kurzzeitzeile von sensor.fake_wecker gelöscht: ID 48063804, Rest 191.
  Geschützte Vergleichswerte unverändert, Recorder schreibt weiter.
- Einstellungen einschließlich Anmeldung und configuration.yaml unverändert.
  Temporären Testhelfer auf HA entfernt, Prüfdateien erhalten.
- Ergebnis/README DE/EN/FR dokumentiert; lokaler Arbeitscommit feece1b.
  ZIP: M:/backups/UGSo-mariadb-hygiene-manager-0.1.8-local-test.zip.
  Keine Veröffentlichung, kein Push und keine Nachricht an RS versendet.
- Später offen: weitere Testumfänge bzw. App-Anbindung separat festlegen;
  Einzeltest ist keine Freigabe für weitere Zeilen oder allgemeine Löschläufe.
  Vor späterer Veröffentlichung Sammelrepo, Würdigung von RS und Nachricht mit
  konkreten Anpassungen sowie deren Gründen berücksichtigen (siehe unten).
- Nachweise: [Einzeltest](docs/DELETE_SMOKE_RESULT_197.md),
  [Verbindungsabschluss](docs/CONNECTION_CLEANUP_TESTS.md),
  [Live-Verlauf](docs/LIVE_TEST_197.md).

## Zur späteren Veröffentlichung vorgemerkt – Nutzerwunsch 30.11.2026

- Nach abgeschlossener Prüfung ins UGSo-Sammelrepo aufnehmen. Noch keine Veröffentlichung auslösen.
- Den Originalautor Andreas Felsch / Raketenschnecke persönlich und wertschätzend
  informieren; erst beim späteren Veröffentlichungsschritt versenden.
- README und Doku DE/EN/FR sollen die hervorragende Vorarbeit von RS ausdrücklich
  würdigen und Originalprojekt, Autor und erhaltene MIT-Lizenz deutlich verlinken.
- Sinngemäßer Nachrichtenentwurf:
  „Hallo Andreas, ich habe mir erlaubt, auf Basis deines RS DB Hygiene Managers
  eine Variante für MariaDB zu erstellen. Dank deiner hervorragenden Vorarbeit
  und der übersichtlichen Anzeigen war es vergleichsweise einfach, die Variante
  darauf aufzubauen. Vielen Dank für deine Arbeit! Auf den Ursprung und deine
  Urheberschaft weise ich selbstverständlich deutlich in der Dokumentation hin.“
- Repository-/Installationslink und den tatsächlichen Funktions-/Prüfstand vor
  dem Versenden ergänzen; keine noch ungeprüften Funktionen als fertig darstellen.
- Ergänzung des Nutzers: Die Nachricht erklärt auch die konkreten Anpassungen
  **und warum sie nötig waren**, nicht nur den Fork und den Dank:
  - MariaDB-Schnittstelle und angepasste SQL-Abfragen, weil der eigene HA-Recorder
    MariaDB verwendet und die ursprüngliche App auf SQLite ausgerichtet ist.
  - Kleine fortsetzbare Analyseblöcke, Abfrage-/Laufzeitlimits, Pausen und Abbruch,
    um die Last auf dem gemeinsam genutzten HA-System zu reduzieren.
  - UGSo-Aufbau und DE/EN/FR-Sprachauswahl für konsistente eigene Apps;
    übersichtliche Cockpits, Tabellen, Diagramme und Prognosen von RS erhalten.
  - Datenbank-/Schema-Abgleich und begrenzte Recorder-Löschaufträge sowie
    Cache-/Metadaten-Schutz, damit die MariaDB-Variante gezielt und sicher arbeitet.
    Den tatsächlichen lokalen bzw. HA-Prüfstand hierzu ausdrücklich nennen.
  - Eigene Paketkennung, ursprüngliche MIT-Lizenz und Quellenverweise erhalten,
    um Variante und Original sauber zu unterscheiden und die Vorarbeit zu würdigen.
  Erklärung freundlich als Anpassung an die eigene Umgebung formulieren;
  keine pauschale Kritik am Original. Erst nach gesondertem Veröffentlichungsschritt versenden.

## Lokaler Stand 0.1.7 – Löschprüfung 30.11.2026

- 85 Python-Tests einschließlich echter lokaler MariaDB-Transaktionen bestanden.
- Kleine bestätigte Löschpakete, sofortige Recorder-Cachepflege, Metadaten-Schutz,
  SQL-/Sperrwarte-Limits und vollständige Wiederherstellung künstlicher Daten geprüft.
- Nur lokaler Teststand; Bericht: [DELETE_TESTS.md](docs/DELETE_TESTS.md).
- 0.1.7 auf .197 installiert, ohne Löschintegration und ohne Löschfreigaben.
  Gespeicherter Abschluss in acht Abschnitten erfolgreich: 1.309.719 Gruppen,
  16.700 Zeilen exakt wie lokale Referenz. Optionen erhalten; alle Freigaben wieder aus.
  Details: [OUTPUT_TESTS.md](docs/OUTPUT_TESTS.md).
- PyMySQL-Cursor-Warnung in 0.1.8 lokal behoben: 88 Python-Tests mit echter MariaDB
  und neun UI-Tests bestanden. Auf .197 aktualisiert: fünf erfolgreiche
  Verbindungsprüfungen ohne neue Warnung, Einstellungen und Cache unverändert.
  Kein langer Scan wiederholt. [Prüfbericht](docs/CONNECTION_CLEANUP_TESTS.md).
- Zunächst Ein-Zeilen-Test auf .197 vorbereitet, ohne Installation oder Löschung;
  [historischer Testplan](docs/DELETE_SMOKE_PLAN_197.md). Sicherung von HA, MariaDB
  und eigener App `99208f81` erfolgreich angelegt, PC-Kopie/Archivinhalt geprüft.
- Frische schreibgeschützte SQL-Vorschau auf .197 am 30.11.2026 20:50 MEZ:
  192 passende alte Kurzzeitzeilen; erster Kandidat ID 48063804 gesichert.
  Damals keine Integration installiert und keine Zeile gelöscht. Kandidat und
  Identität wurden für den nachfolgenden gesondert freigegebenen Einzeltest erneut geprüft.
- Danach gesondert freigegebener Live-Test erfolgreich: Sicherung 298705aa,
  Integration 0.1.8 installiert, Zählmodus 192/0, genau ID 48063804 gelöscht,
  Rest 191 und Vergleichswerte unverändert. Integration anschließend deaktiviert,
  Dienste entfernt, alle App-Freigaben aus. [Prüfbericht](docs/DELETE_SMOKE_RESULT_197.md).
  Kein Auftrag für weitere Zeilen oder allgemeine Löschläufe.

## Stand 0.1.6 auf .197 – 30.11.2026

Die Bereiche 1 bis 4 sind lokal umgesetzt: eigene Paketidentität, MariaDB-
Analyse, UGSo-Oberfläche mit DE/EN/FR sowie angepasste Recorder-Löschaufträge.
Die vorhandenen Cockpit-, Diagramm-, Tabellen- und Prognoseansichten bleiben erhalten.
41 Python-Tests und 10 UI-/DOM-Tests bestanden; ein vollständiger lokaler DOM/API-Test
war bereits mit dem vorherigen Stand erfolgreich.
Ein Datenbank-Dump wurde in eine zweite künstliche MariaDB-Datenbank zurückgespielt.

0.1.1 wurde auf .197 nativ gebaut, installiert und lesend geprüft: Verbindung,
Schema 53, 4.462 Entitäten sowie Cockpit mit Kennzahlen und Ringdiagrammen.
0.1.2 und die DATETIME-Strukturkorrektur wurden auf .197 erfolgreich geprüft.
0.1.3 korrigiert lokal das Attribut-Zeitlimit durch Abfragen je Entität und die
Prüfung neuester Zustände bei verschachtelten Streaming-Cursorn.
0.1.3 wurde auf .197 geprüft: Hauptanalyse erfolgreich, Attributanalyse wegen
hoher Last gestoppt. 0.1.4 begrenzt lokal Analyseabfragen und Laufbudget, ergänzt
Pausen und Abbruch und sperrt automatische sowie schwere Analysen standardmäßig.
0.1.5 ergänzt lokal fortsetzbare Attributblöcke mit 500 States und 100 Metadaten je
Abfrage sowie einen separaten Start-/Fortsetzen-Knopf. Keine feste CPU-Quote;
die Hauptanalyse ist weiterhin nicht fortsetzbar. Ein Scan ist kein Live-Snapshot.
0.1.5 nach konkreter Freigabe auf .197 installiert und gestartet. Bestehende Optionen
einschließlich Anmeldung per Prüfsumme erhalten; Verbindung mit Schema 53 erfolgreich.
Vorhandene Kennzahlen/Diagramme und Sprachumschaltung geprüft. Keine Analyse gestartet.
EN-Darstellungsmodus zeigte in 0.1.5 „Car“ statt „Auto“; mit 0.1.6 korrigiert und live geprüft.
Zwei freigegebene Kurzläufe auf .197 (10,5/12,5 Sekunden) mit Laststichproben,
Abbruch und fortgesetztem Cursor geprüft. Attributfreigabe danach wieder aus.
Offen bleiben Langzeit-Lastmessung und die vollständige Attributauswertung,
EN/FR-Sprachkorrekturen, Kontrast im hellen Design und jede Löschqualifizierung.
0.1.6 korrigiert die Laufzeit über die monotone Serveruhr, entfernt den
blockierenden Abbruchdialog und serialisiert Statusabfragen mit Timer-Wiederaufnahme.
Abbruch neutral darstellen und EN „Auto“ korrigiert. Live-Prüfung auf .197 mit
8,6 Sekunden Kurzlauf erfolgreich: korrekte Anzeige und Abbruch ohne Neuladen.
Fortsetzung des vorhandenen Checkpoints über das Update hinweg bestätigt.
Alle Freigaben danach wieder aus. Vollständiger Durchlauf weiter offen.
Der Drei-Minuten-Abschnitt ist live erfolgreich geprüft: automatischer Stopp nach
180 Sekunden mit erhaltenem, weitergelaufenem Checkpoint und niedrigen CPU-Stichproben.
Metadaten-/Abschlussphase und vollständige Attributauswertung weiterhin offen.
Die Löschintegration wurde nicht installiert. Siehe [Live-Prüfbericht](docs/LIVE_TEST_197.md).

## Ausgangspunkt und Status

- Eigenständiger Fork von RS DB Hygiene Manager, Ausgangsstand 0.7.0,
  Commit `f2571f60e2a443aad4d026040517a3470d873ff7`.
- Original: https://github.com/Raketenschnecke/rs-db-hygiene-manager
- MIT-Lizenz und Copyright von Andreas Felsch erhalten; eigene Änderungen klar kennzeichnen.
- MariaDB-Unterstützung ist lokal implementiert; noch keine Freigabe für reale Löschläufe.
- Auf .197 ist ausschließlich die eigene App installiert und deren Anmeldung korrigiert;
  bestehende Recorder-Daten und HA-Einstellungen wurden nicht geändert.

## Verbindlich erhaltene Übersichten

- Cockpit mit Bestand, Löschpotenzial und Prognose je Tabelle.
- Aufschlüsselung nach Integration, Gerät und Entität einschließlich Ringdiagrammen.
- Entitäten-, Event- und Statistiktabellen mit Suche, Filtern und Sortierung.
- Empfehlungen, Regeln und Regelwerk-Check.
- Löschvorschau, begrenzte Löschläufe und Löschprotokolle.
- Prognosen je Regel und zeitlicher Verlauf des Datenbankwachstums.
- Vorhandene Schutzregeln und Hinweise für Energie- und Langzeitstatistiken.
- Kennzeichnung von geschätzten MariaDB-Speichergrößen; SQLite-Dateigrößen nicht als MariaDB-Messwerte ausgeben.

## 1. Eigene Paketidentität

- Eigene App-Kennung, Integrationsdomain, Dienste, Discovery und Datenspeicher.
- Keine Übernahme fremder gespeicherter Einstellungen ohne ausdrücklichen Import.
- Getrennte Versionsführung, README, Änderungsprotokoll und Pakete.
- Originalverweis in README und unter „Über / Lizenzen“.
- Installationshinweise erst auf UGSo umstellen, wenn beide Pakete tatsächlich verfügbar sind.

## 2. MariaDB zunächst nur lesend

- Datenbankzugriffe hinter einer Schnittstelle bündeln; interne Cache- und
  Protokolldatenbanken dürfen weiterhin SQLite nutzen.
- Host, Port, Datenbank und eigener Benutzer mit Leserechten; Passwort geschützt
  konfigurieren und niemals in Statusantworten, URLs der Oberfläche oder Logs ausgeben.
- Verbindungstest, Zeitlimits, Abbruch und verständliche Fehlermeldungen.
- Tabellen- und Schema-Prüfung vor der Analyse; keine stille Auswertung einer alten SQLite-Datei.
- Parameterbindung, Tagesgrenzen, Sommer-/Winterzeit und Zahlenumwandlung für MariaDB prüfen.
- Tabelleninformationen aus information_schema; Daten und Indizes getrennt darstellen,
  soweit verfügbar, Schätzungen und fehlende Messwerte kennzeichnen.
- Analyseumfang und Laufzeit begrenzen; Recorder-Schreibbetrieb berücksichtigen.

## 3. UGSo-Oberfläche

- Alle oben genannten Anzeigen und Funktionen erhalten.
- Abgetrennter Kopfbereich mit Name, Version und Betriebsstatus.
- Volle Arbeitsbreite, kompakte Felder und konsistente Aktionsgruppen.
- UGSo-Türkis als Akzent; Warnungen gelb, Fehler/Löschaktionen rot, Erfolg grün.
- Auto / Hell / Dunkel sowie Sprachbuttons DE / EN / FR statt Sprach-Dropdown.
- Vollständige Übersetzung einschließlich Dialogen, Diagrammtexten und Fehlermeldungen.
- Tablet- und Smartphone-Darstellung; bestehende Diagrammfarben sinnvoll beibehalten.
- Gespeicherte Sprache und Darstellungspräferenzen bei Updates erhalten.

## 4. MariaDB-Bereinigung

- Löschaufträge weiterhin über die HA-Recorder-Warteschlange ausführen.
- SQLite-Dialektsperre erst nach geprüfter MariaDB-Implementierung erweitern.
- MariaDB-taugliche paketweise Löschabfragen; keine bloße Freigabe vorhandenen SQLs.
- Recorder-Caches, gemeinsam verwendete Attribute/Eventdaten und jüngste Zustände beachten.
- Vorschau, Mengenbegrenzung, Abbruch und Protokollierung beibehalten.
- Wartung nach Backend trennen: SQLite-VACUUM nicht auf MariaDB übertragen;
  kein automatisches OPTIMIZE TABLE ohne gesonderte Untersuchung.
- Aufbewahrungsregeln mit HA-Purge abstimmen. Automatische HA-Bereinigung nicht
  deaktivieren, solange der Ersatz nicht zuverlässig eingerichtet und geprüft ist.

## 5. Tests und Veröffentlichung

- Automatisierte MariaDB-Tests mit künstlichen Recorder-Daten und unterstützten HA-Schemata.
- Gleichheit von Analyse und Löschvorschau gegen bekannte Testdaten prüfen.
- Löschgrenzen, Vorschau ohne Änderungen, gemeinsame Referenzen und Wiederholung testen.
- Gleichzeitiges Schreiben, Verbindungsabbruch, Transaktionen und Sperrzeiten prüfen.
- Bestehende SQLite-Funktionen bei gemeinsamen Änderungen auf Regressionen prüfen.
- Sicherung und Wiederherstellung der Recorder-Datenbank nachweisen.
- Live-Testziel .197 ist vorgemerkt; keine Installation ohne gesonderten Auftrag.
- DE/EN/FR-Dokumentation und geprüfte Pakete vor einer ersten nutzbaren Veröffentlichung.

## Erledigt

- GitHub-Fork und lokale Arbeitskopie angelegt bzw. geprüft.
- Vollständige Upstream-Historie und MIT-Lizenz erhalten.
- Unveränderten Ausgangsstand als Git-Bundle gesichert und verifiziert.
- Erhalt der Übersichten und UGSo-Gestaltung als Anforderungen festgehalten.
