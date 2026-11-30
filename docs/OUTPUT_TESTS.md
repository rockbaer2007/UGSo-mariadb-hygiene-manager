# Fortsetzbarer Attribut-Abschluss 0.1.7

Stand 30.11.2026. Nur lokal implementiert und geprüft; auf .197 läuft unverändert
0.1.6 mit deaktivierten Analyse-/Löschfreigaben. Kein vollständiger HA-Erfolg behauptet.

## Anlass

Der überwachte Langtest auf .197 las alle Recorder-Blöcke und 4.440 Metadatensätze.
Beim lokalen Auswerten von 1.309.719 Gruppen stoppte der Lastwächter die App bei
25,23 Prozent eigener CPU. MariaDB lag über den Lauf höchstens bei 5,43 Prozent.
Der gesicherte Zwischenstand ist intakt und steht bereits in phase=output.

## Änderung

- Auswertung von höchstens 500 lokalen Gruppen je Paket, mit Pausen und dem
  vorhandenen kooperativen Drei-Minuten-Budget. Fortschritt auch in DE/EN/FR sichtbar.
- Recorder-Verbindung vor der rein lokalen Abschlussphase schließen.
- Teilsummen und Auswertungscursor gemeinsam in derselben SQLite-Transaktion sichern.
- Gemeinsame Attribute per indexgestützter Existenzprüfung erkennen, statt alle
  Referenzen für jede Gruppe erneut vollständig zu zählen.
- Auch den Aufbau der noch unveröffentlichten Datei in 500er-Paketen fortsetzen.
  Eingefügte Zeilen und Veröffentlichungscursor werden gemeinsam bestätigt.
- NULL-Schlüssel werden bei Wiederaufnahme nicht doppelt eingefügt. SQLite
  übernimmt die Wiederherstellung alter temporärer Journale nach Prozessabbruch.
- Fertigen Cache erst nach komplettem Abschluss atomar austauschen. Die bisherige
  Datenbank-Lesephase und frühere fertige Ergebnisse bleiben erhalten.

## Nachweise

- Sechs gezielte Tests: Übernahme alter Ausgabe, Abbruch nach fertigen Paketen,
  Fehler innerhalb eines Pakets, Wiederaufnahme der Veröffentlichung mit NULL-Werten,
  Drei-Minuten-Budget/Pausen sowie Prozessabbruch mit tatsächlich heißem Journal.
- Gesamtsuite: 85 Python-Tests einschließlich echter lokaler MariaDB; zehn UI-/DOM-Tests.
- Zusätzlicher Durchlauf auf einer **PC-Kopie** des echten .197-Zwischenstands,
  ohne jede Verbindung zum Recorder: 10,005 Sekunden pausierend, 0,188 Sekunden
  Prozess-CPU, 9.000 Gruppen bestätigt. Danach bewusst abgebrochen, bisheriger
  Testcache unverändert. Das ist eine PC-Messung, keine HA-CPU-Quote.
- Verbleibende Gruppen auf dem PC anschließend ohne künstliche Pausen verarbeitet,
  um das gesamte Ergebnis zu prüfen: 35,437 Sekunden; 1.309.719 Gruppen abgeschlossen,
  16.700 Ausgabezeilen, keine doppelten Schlüssel. Beide SQLite-Dateien sind intakt.
- Anzahl und Byte-Summen für erste/letzte Verwendung sowie freie Gruppen gegen
  die gespeicherten Quellgruppen abgeglichen; Übereinstimmung bestätigt.
- Messnachweis privat unter `M:/backups/UGSo-attribute-output-local-proof-20261130.json`.

Noch offen: Update und Prüfung dieses Abschlusses direkt auf .197. Nur die App
würde aktualisiert; Recorder-Daten, bestehende Einstellungen und die nicht
installierte Löschintegration bleiben davon unberührt. Keine Veröffentlichung.
