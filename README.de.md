# UGSo MariaDB Hygiene Manager

Eigenständiger Fork von [RS DB Hygiene Manager](https://github.com/Raketenschnecke/rs-db-hygiene-manager)
von Andreas Felsch. [MIT-Lizenz und Urheberrecht](LICENSE) bleiben erhalten.

**Lokaler Stand 0.1.10:** eigener Zählvorschau-Dialog im Reiter Löschen mit
Statistik-ID, lokaler Zeitgrenze, frischem Ergebnis und DE/EN/FR-Beschriftung.
Keine Änderung von Freigaben, Regeln oder Recorder-Zeilen. Alle 101 Python-Tests
mit lokaler MariaDB und 14 UI-Tests bestanden. Auf .197 mit erhaltenen Einstellungen
geprüft: 191 passende alte Kurzzeitzeilen gezählt, 0 gelöscht, Integration wieder
deaktiviert. Auf .177 ist MariaDB installiert; Migration zum Erhalt der Historie
noch offen. [Aktueller Prüfbericht](docs/COUNT_UI_LIVE_TESTS.md).

**0.1.11:** Verbindungsprüfung unterscheidet erfolgreiche Anmeldung von leerem
oder unvollständigem Recorder-Schema. Sie legt keine Tabellen an und stellt den
Recorder nicht um. Meldungen DE/EN/FR; 106 Python-Tests mit echter lokaler MariaDB
und 13 UI-Tests bestanden (optionale Gesamtvorschau übersprungen). Die SQLite-Historie
auf dem Raspberry wurde vor der Umstellung geprüft übernommen; die ursprüngliche
SQLite-Datei bleibt als Stand vor der Umstellung erhalten.
Nach Vollsicherung 0088fbdc auf .177 geprüft: Einstellungen erhalten, korrekte
Meldung DE/EN/FR. Der Recorder auf .177 verwendet nun MariaDB: alle 13 Tabellen,
30.358 historische Zustände und 5.764 Ereignisse erhalten, Verlaufs-API geprüft.
Leseanalyse in 29,8 Sekunden abgeschlossen, Integration nach Prüfung wieder
deaktiviert. [Migrationsnachweis](docs/RECORDER_MIGRATION_177.md).

**Lokaler Stand 0.1.9:** reine App-Recorder-Zählvorschau für eine Kurzzeitstatistik
und vergangene Zeitgrenze als Ingress-Backend-API umgesetzt. Schreiboptionen werden
abgewiesen, kein Lösch-Worker gestartet. 101 Python-Tests einschließlich tatsächlichem
Recorder-Aufgabencode und SQLAlchemy-Adapter mit künstlicher lokaler MariaDB bestanden.
Noch kein neuer Oberflächenknopf, kein Update auf .197 und keine weitere Löschung.
[Prüfbericht](docs/APP_COUNT_PREVIEW_TESTS.md).

**0.1.8:** PyMySQL-Warnung beim Schließen behoben und mit echter
lokaler MariaDB abgesichert. 88 Python- und neun UI-Tests bestanden; optionaler
Vorschautest übersprungen. Einstellungen und Checkpoint-Format unverändert.
Auf .197 installiert: fünf erfolgreiche Verbindungsprüfungen, keine neue PyMySQL-
Warnung seit App-Start. Einstellungen, Cache und Checkpoint erhalten, alle Freigaben
aus. Kein langer Scan wiederholt. [Prüfbericht](docs/CONNECTION_CLEANUP_TESTS.md).

**Freigegebener Ein-Zeilen-Test:** Integration 0.1.8 auf .197 installiert,
Recorder-Vorschau mit 192 Kandidaten und null Änderungen. Genau eine alte
Kurzzeitzeile von `sensor.fake_wecker` entfernt; Rest 191, Vergleichswerte erhalten.
Integration danach deaktiviert, Löschdienste nicht mehr verfügbar, App-Freigaben
aus und Einstellungen erhalten. [Live-Prüfbericht](docs/DELETE_SMOKE_RESULT_197.md).

**Lokaler Teststand 0.1.7:** Löschpakete, Recorder-Cachepflege, MariaDB-Zeitlimits
und Metadaten-Schutz sind überarbeitet. 85 Python-Tests einschließlich echter
lokaler MariaDB-Transaktionen und vollständiger Wiederherstellung künstlicher
Daten bestanden. Siehe [Löschprüfbericht](docs/DELETE_TESTS.md).
Dieser 0.1.7-Stand enthielt keine reale Löschfreigabe. Der spätere Einzeltest mit
0.1.8 ist oben getrennt dokumentiert und erlaubt keine weitere Löschung.
Auch lokale Attributauswertung und Cache-Aufbau erfolgen jetzt in fortsetzbaren,
pausierenden Paketen. Die gesicherte Kopie mit 1.309.719 Gruppen wurde auf dem PC
vollständig verarbeitet; der korrigierte Abschluss ist auch auf .197 erfolgreich geprüft.
[Prüfbericht zum Abschluss](docs/OUTPUT_TESTS.md).

**0.1.6:** Laufzeit serverseitig mit monotoner Uhr statt aus der
Browseruhr berechnen; Abbruch ohne blockierenden Dialog und mit neutralem Status.
Statusabfragen werden serialisiert und nach Fehlern erneut eingeplant. EN „Auto“
korrigiert. Auf .197 geprüft; gespeicherte Checkpoints bleiben kompatibel.

**Vorheriger Test mit 0.1.7 auf .197: gespeicherter Attribut-Abschluss erfolgreich geprüft.**
Acht überwachte Abschnitte in 28 Minuten 20 Sekunden: 1.309.719 Gruppen,
16.700 Ausgabezeilen, exakt wie die lokale Referenz, ohne doppelte Schlüssel und
mit intakten SQLite-Dateien. Je 112 Stichproben: höchstens 8,92 Prozent Hygiene-App-
und 5,71 Prozent MariaDB-CPU; App-Metriken, keine gesamte Hostlast oder Spitzengarantie.
Alle Optionen einschließlich Anmeldung stimmen mit der Prüfsumme vor dem Update
überein. Sämtliche Analyse- und Löschfreigaben sind wieder aus. Eine nicht fatale
PyMySQL-Warnung beim Schließen der Verbindung hat den Abschluss nicht verhindert;
der korrigierte Verbindungsabschluss von 0.1.8 ist inzwischen auf .197 geprüft.
Kurze Attributläufe mit Abbruch und Fortsetzung sind auch über das Update hinweg geprüft.
Verbindung, Recorder-Schema 53, Struktur und Hauptanalyse wurden dort geprüft;
der frühere Laststopp von 0.1.6 wurde ohne erneutes Lesen fertiger Quellblöcke fortgesetzt.
Alle Cockpit-, Diagramm- und Tabellenansichten bleiben erhalten.

### Lastschutz ab 0.1.4

- Start- und Nachtanalysen sind standardmäßig aus (`analyse_automatisch`).
- Attribute werden nur mit separater Freigabe gelesen (`attribut_analyse_freigegeben`).
- Analyse-Jobs begrenzen MariaDB-Abfragen auf fünf Sekunden und pausieren dazwischen:
  mindestens 0,5 Sekunden, abhängig von der Abfragedauer bis zu 30 Sekunden.
- Drei Minuten kooperatives Laufbudget und ein Knopf „Analyse abbrechen“ stoppen
  weitere Abfragen. Bereits laufende SQL-Arbeit kann bis zum Zeitlimit weiterlaufen.
- Das ist keine CPU-Quote. Auch einzelne Abfragen können Lastspitzen verursachen.
  Große Datenbanken können mit diesen Grenzen unvollständig bleiben; es gibt keine
  automatische Wiederaufnahme oder Behauptung eines vollständigen Ergebnisses.
- Anmeldedaten und abgeschlossene lokale Ergebnisse sind nach dem Update erhalten.
  Abbruch und Fortsetzung sind auf .197 in zwei Kurzläufen geprüft. Den späteren
  Abschlusstest mit 0.1.7 und seine Lastmessung beschreibt der aktuelle Stand oben.

### Fortsetzbare Attribute ab 0.1.5

MariaDB liest höchstens 500 States je Abfrage über den Primärschlüssel und prüft
neueste Attribute in Blöcken von 100 Entitäten. Nach jedem vollständigen Block werden
Gruppen und Cursor gemeinsam in der eigenen Datei `attribute.db.scan` gespeichert.
Nach Abbruch oder Zeitlimit setzt „Attribute starten / fortsetzen“ manuell beim
letzten gespeicherten Block fort, ohne erneut die Hauptanalyse auszuführen.
Der Knopf erscheint nur bei separat freigegebener Attributanalyse.

Der endgültige Attributcache wird erst nach vollständigem Abschluss ersetzt.
Ein fremdes Ziel, ein geändertes Schema, ein abgeschlossener oder über 24 Stunden
alter Zwischenstand beginnen neu. Neue States oberhalb der anfänglichen ID-Grenze
gehören zum nächsten Scan. Live-Änderungen und Recorder-Purges werden nicht eingefroren:
Das Ergebnis ist eine Beobachtung über den Scanzeitraum, kein Transaktions-Snapshot.
Zwischenstände enthalten IDs, Zeitstempel und Längen, keine Attribut-JSON-Inhalte oder Passwörter.
Beide Löschfreigaben bleiben aus; die später installierte Integration ist nach dem Einzeltest deaktiviert.
Details stehen im [Live-Prüfbericht](docs/LIVE_TEST_197.md).
Lokal geprüft: 41 Python-Tests einschließlich MariaDB 11.4.5 und zehn UI-/DOM-Tests.
Auf .197: ca. 10,5 und 12,5 Sekunden Laufzeit laut Serverlog. An den sechs Messpunkten
0 bis 1,16 Prozent App-CPU und 0,08 bis 0,26 Prozent MariaDB-CPU. Das sind App-Statistiken,
keine Messung der gesamten Hostlast und keine Obergrenze für einen langen Scan.
Zusätzlich mit 0.1.6: rund 8,6 Sekunden; Anzeige 0 bis 8 Sekunden, Abbruch ohne
Dialog oder Neuladen sofort neutral sichtbar. App-CPU an drei Messpunkten maximal
0,97 Prozent, MariaDB maximal 0,17 Prozent. Alle Freigaben danach wieder aus.
Der Drei-Minuten-Abschnitt ist ebenfalls live geprüft: automatisches Anhalten nach
180 Sekunden, gespeicherter Cursor weitergelaufen. Bei 23 Messpunkten je App während
des Laufs maximal 1,51 Prozent Hygiene-App-CPU und 0,86 Prozent MariaDB-CPU.
Danach alle Freigaben wieder aus. Ein vollständiger Scan einschließlich Abschlussphase bleibt offen.

## Oberfläche und Anzeigen

Cockpit, Kennzahlen, Tabellenbeziehungen, Ringdiagramme, Entitäten, Events,
Empfehlungen, Regelwerk-Check, Löschvorschau, Protokolle und Prognosen bleiben erhalten.
Neu sind der UGSo-Kopfbereich, Türkis-Akzente, volle Arbeitsbreite und die Buttons
Auto / Hell / Dunkel sowie DE / EN / FR. Sprache und Darstellung werden gespeichert.

Die Sprachdateien liegen lokal bei. EN/FR sind maschinell unterstützt übersetzt;
Hauptbedienelemente und technische Platzhalter sind geprüft. Die vollständige
menschliche Sprachprüfung aller übernommenen Hilfetexte steht noch aus.
Im Betrieb wird kein Übersetzungsdienst kontaktiert.

## MariaDB

In den App-Optionen Datenbanktyp, Host, Port, Datenbankname, eigenen Lesebenutzer
und dessen Passwort eintragen. Die offizielle MariaDB-App ist normalerweise unter
`core-mariadb:3306` erreichbar. Der Benutzer benötigt ausschließlich SELECT auf
der Recorder-Datenbank. Eine optionale CA-Datei aktiviert TLS mit Zertifikats-
und Hostnamenprüfung. Die vorhandene Recorder-URL bleibt erhalten.

Die Analyse arbeitet lesend. Passwörter werden nicht an die Weboberfläche oder in
Datenbank-Fehlermeldungen ausgegeben. Tabellen- und Indexgrößen sind MariaDB-
Schätzwerte; freier InnoDB-Speicher ist nicht automatisch freier Dateispeicher.
Es gibt kein automatisches OPTIMIZE TABLE und kein MariaDB-VACUUM.

## Bereinigung und Trennung vom Original

App und Integration verwenden die eigene Kennung `ugso_mariadb_hygiene`.
Vorhandene RS-Einstellungen und Daten werden nicht überschrieben oder importiert.
Löschaufträge laufen über den HA-Recorder. Datenbankname und Server-ID werden mit
der Analysequelle abgeglichen; nach einer Verbindungsänderung ist eine neue Analyse
nötig. Schemafreigabe, Mengenbegrenzung, Schutzregeln und Vorschau bleiben wirksam.
Die anfängliche Schemafreigabe umfasst weiterhin nur Recorder-Schema 53.

Die bestehende HA-Bereinigung erst nach geprüfter Datenbanksicherung, Vorschau und
zuverlässiger Einrichtung des Ersatzes deaktivieren. Bereits gelöschte Verläufe
werden durch längere Regeln nicht wiederhergestellt.

Lokale Prüfungen und die Vorschau sind in [README EN](README.md) und
[LOCAL_TESTS.md](docs/LOCAL_TESTS.md) beschrieben. Die Vorschau auf
`http://127.0.0.1:4189/` verwendet nur künstliche Daten und verbindet sich nicht mit HA.
