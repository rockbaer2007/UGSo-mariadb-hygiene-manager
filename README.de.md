# UGSo MariaDB Hygiene Manager

Eigenständiger Fork von [RS DB Hygiene Manager](https://github.com/Raketenschnecke/rs-db-hygiene-manager)
von Andreas Felsch. [MIT-Lizenz und Urheberrecht](LICENSE) bleiben erhalten.

**0.1.2 läuft als lokaler Teststand auf .197: Verbindung, Recorder-Schema 53 und Strukturstände sind geprüft.**
Cockpit, Ringdiagramme und Strukturansichten zeigen echte Daten. Die vollständige
Attributanalyse erreichte das 120-Sekunden-Zeitlimit. 0.1.3 gruppiert Attribute lokal
je Entität und prüft den neuesten Zustand jeder Entität; 31 Python- und 5 UI-Tests bestanden.
Der Live-Test dieser Attributkorrektur steht noch aus.
Beide Löschfreigaben bleiben aus; die Löschintegration ist nicht installiert.
Details stehen im [Live-Prüfbericht](docs/LIVE_TEST_197.md).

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
