# Vorbereiteter kleiner Löschtest auf .197

Stand: 30.11.2026. **Entwurf, kein Löschauftrag und keine Installationsfreigabe.**
App 0.1.8 bleibt installiert, alle vier Freigaben bleiben aus. Keine Löschintegration
installieren, keine Regeln ändern, keinen Löschdienst aufrufen.

## Konkreter Umfang für eine spätere Freigabe

| Parameter | Grenze |
| --- | --- |
| Testziel | HA .197, Recorder MariaDB `core-mariadb:3306`, `homeassistant` |
| Kandidat | ausschließlich `sensor.fake_wecker`, künstlicher Template-Testsensor |
| Tabelle | ausschließlich `statistics_short_term` (5-Minuten-Statistik) |
| Zeitgrenze | strikt vor 29.11.2026 00:00:00 MEZ (`1795906800`) |
| Schreibumfang | maximal **eine** Statistikzeile, ein Aufruf, keine Wiederholung |
| Metadaten | erhalten, `mit_meta=false` |
| Gesamtauswahl | verboten, `alle=false`; keine Muster oder weiteren Namen |
| Vorschau | zunächst `nur_zaehlen=true`; noch kein Dienst verfügbar/installiert |

Es handelt sich um einen Kandidaten, nicht um bereits zum Löschen freigegebene
Nutzerdaten. Vor einer Umsetzung genaue Auswahl und Folgen nochmals bestätigen.
Keine `purge_states`-Anbindung für diesen ersten Versuch: deren nativer HA-Auftrag
hat keine entsprechende Ein-Zeilen-Grenze. Keine allgemeine App-Regel aktivieren.

## Vorhandene, ausdrücklich nicht frische Vorschau

Cache-Analyse vom 30.11.2026 um 09:22:09 MEZ; Entitätsansicht auf .197 bestätigt:
52 States, 592 Kurzzeit-Statistikzeilen, 49 Langzeit-Statistikzeilen.
Davon laut lokalem Tagescache 192 Kurzzeitzeilen vom 28.11.2026 vor der Grenze.
Diese Zahlen sind **keine aktuelle Recorder-Zählung**. Es wurde keine neue
Vollanalyse gestartet und keine Server-Abfrage als frische Löschvorschau ausgegeben.
Eine lesende SQL-Vorlage liegt in [DELETE_SMOKE_PREVIEW_197.sql](DELETE_SMOKE_PREVIEW_197.sql).
Sie wurde nicht auf .197 ausgeführt und enthält keinen Löschauftrag.

Der spätere Zählaufruf darf alle passenden alten Zeilen zählen, muss aber null
Zeilen ändern. `max_zeilen=1` begrenzt den späteren Schreibaufruf, nicht die angezeigte
Gesamtzahl der Kandidaten. Ziel wäre genau die zuerst nach Primärschlüssel gewählte
alte Zeile. ID, Zeitstempel und Werte vorher gesondert sichern; bei Änderung stoppen.

## Vor einer späteren Installation/Ausführung zwingend

1. Frische, abgeschlossene Sicherung von HA, MariaDB und eigener App nachweisen;
   keine laufenden Backup-/Purge-/Analysejobs. Vorhandene Sicherungen erhalten.
2. Echte Recorder-Zielkennung gegen App-Konfiguration prüfen: Host, Port,
   Datenbank, `@@server_id`, Recorder-Schema und HA-Version. Server-ID nicht raten.
3. Kandidaten-ID, Anzahl, Zeitstempel und Werte begrenzt und nur lesend erheben.
   Bei unbekannter Statistik-ID, null Kandidaten oder abweichendem Ziel abbrechen.
   Vorherige Cache-Zahlen ersetzen keine solche Prüfung.
4. Erst mit separater ausdrücklicher Freigabe passende Integration installieren;
   anschließend zuerst Zählmodus über echte Recorder-Warteschlange prüfen.
5. Zählmodus muss `geloescht=0` liefern. Alle Tabellen unverändert; identische
   Statistik-ID und Zeitgrenze im späteren Einzelaufruf. Kein Blindflug nach Timeout.
6. Erst mit konkreter Löschfreigabe einen einzigen Aufruf mit `max_zeilen=1` und
   `nur_zaehlen=false` ausführen. Kein allgemeiner Löschlauf, kein Nachtlauf.
7. Nachprüfen: genau eine vorgesehene Kurzzeitzeile fehlt; Langzeitstatistik,
   Metadaten, States, Attribute und andere Entitäten unverändert. Recorder schreibt
   weiter, Anzeigen/Cachepflege funktionieren, keine SQL-/Sperrfehler.
   Reguläre neue Recorder-Einträge oder automatische HA-Purges getrennt beachten;
   globale Zeilenzahlen im laufenden System sind kein eindeutiger Löschbeweis.
   Bei unklarer Zuordnung keine weiteren Aufträge ausführen.
8. Freigaben wieder aus; Ergebnis und Nachsicherung dokumentieren. Jede weitere
   Zeile benötigt einen neuen Auftrag. Restore bei Abweichung nur abgestimmt:
   vollständige DB-Wiederherstellung würde auch neue reguläre Daten zurücksetzen.

## Last- und Abbruchkriterien

- Ein Paket mit einer Zeile; MariaDB je SQL-Anweisung fünf Sekunden Laufzeit-
  und zwei Sekunden Sperrwarte-Limit. Kein VACUUM, OPTIMIZE oder Repack.
- CPU-Stichproben vor/während/nach späterem Auftrag. Bei App >25 % oder MariaDB
  >50 %, Fehler, Timeout oder widersprüchlichem Ergebnis keine weiteren Aufträge.
- Ein bereits in den Recorder eingereihter Auftrag kann trotz UI-Abbruch noch
  fertig werden. Deshalb vor Wiederholung zwingend Resultat und Zeile nachprüfen.
- App-Freigaben schützen App-Dispatch; direkte Integration-Dienste sind ein eigener
  Zugangspfad. Daher jetzt gar nicht installieren und später nur gezielt freigeben.

## Sicherungsnachweis und aktuelle Sperren

- Sicherung `99208f81`, „Vor UGSo Loeschtest-Vorbereitung - 2026-11-30“.
  Gezielt Home Assistant, MariaDB-App und Hygiene-App; andere Apps und Zusatzordner
  sind nicht Bestandteil dieser Teilsicherung. Größe 6.811.893.760 Bytes.
- Supervisor meldet Erfolg; App läuft danach auf 0.1.8, vollständige Options-
  Prüfsumme einschließlich Anmeldung unverändert. Alle Freigaben bleiben aus.
- Keine Integration installiert, keine Recorder-Zeile gelöscht, keine Regel geändert.
- PC-Kopie: `M:/backups/UGSo-before-delete-test-preparation-20261130.tar`.
  Archiv enthält HA, `core_mariadb` und eigene App. Physische MariaDB-Sicherung
  mit den erwarteten Recorder-Tabellen vorhanden, kein SQL-Dump. Eigener Cache und
  Abschlussdatei per SHA-256 unverändert. Nachweis privat in
  `M:/backups/UGSo-delete-preparation-archive-proof-20261130.json`.
- Oberfläche nach Sicherung: App 0.1.8, Verbindung erfolgreich, Schema 53,
  Lösch-/Automatik-Sperren aktiv. Keine Integration unter `custom_components`.
- Noch keine Wiederherstellung auf HA geprüft; kein Live-Löschen als qualifiziert
  darstellen. Bei späterer Ausführung Sicherungsalter erneut prüfen und frisch sichern.
