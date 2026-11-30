# Verbindungsfreigabe 0.1.8 – lokale Prüfung

Stand 30.11.2026. Nur lokale Änderungen und Tests. .197 bleibt unverändert auf
0.1.7, keine Installation, keine Löschintegration und keine Veröffentlichung.

## Sicherung und Ursache

- Sauberen Git-Stand ca9a4ad vor Änderung vollständig gesichert:
  `M:/backups/UGSo-mariadb-hygiene-before-0.1.8-20261130.bundle`, Bundle geprüft.
- Gespeicherte Einstellungen, Anmeldung und echte Analyse-/Checkpoint-Dateien
  nicht verändert. Testzugriffe nur auf 127.0.0.1:13316 mit künstlichen Daten.
- Warnung mit PyMySQL und echter lokaler MariaDB 11.4.5 reproduziert: nach dem
  erneuten Lesen von MAX(state_id) bleibt bei Wiederaufnahme der Ausgabe ein
  Streaming-Cursor offen. Sein Destruktor versucht nach Socket-Schließung weiterzulesen.

## Korrektur

- Nach abgeschlossener Lesephase Cursor regulär schließen, Lesetransaktion
  zurückrollen und Verbindung vor der lokalen Ausgabe freigeben.
- Bei Abbruch keine ungelesenen Zeilen nachladen. Socket schließen und dessen
  PyMySQL-Streaming-Ergebnisse/Cursor vom Transport lösen. So lesen auch spätere
  Destruktoren nicht vom geschlossenen Socket; keine Warnung bloß unterdrücken.
- Die gezielte Ergebnis-Invalidierung verwendet PyMySQL-1.x-interne Felder;
  bei einem Treiberwechsel müssen diese Regressionstests erneut laufen.
- Wiederholter Abschluss und bereits durch Lastschutz geschlossener Transport
  werden korrekt behandelt. Keine Änderung an SQL-Auswahl, Berechnungen,
  Checkpoint-Format, Anmeldeoptionen oder Löschfreigaben.

## Nachweise

- Neuer Regressionstest für gespeicherten Abschluss schlug vor Korrektur mit
  `NoneType ... settimeout` fehl. Danach erfolgreich; Recorder-Verbindung ist
  bereits geschlossen, bevor die lokale Ausgabe beginnt.
- Reguläres Schließen, Abbruch mit ungelesenen Zeilen und bereits geschlossener
  Socket mit echtem Treiber geprüft. Beim Abbruch ist Paketlesen im Test verboten.
- `sys.unraisablehook` erfasst Destruktorfehler; nach Freigabe und Garbage Collection
  keine solchen Fehler. Bestehende Tests prüfen weiter Zeitlimit, Abbruch,
  Wiederaufnahme sowie erhaltene fertige Ergebnisse.
- Gesamtsuite: 88 Python-Tests mit lokaler MariaDB einschließlich künstlicher
  Transaktions-/Wiederherstellungsprüfungen erfolgreich, kein Test übersprungen.
- UI: neun Tests erfolgreich, ein optionaler vollständiger Vorschautest ohne
  gestarteten Vorschauserver übersprungen. Keine UI-Funktionsänderung.
- Keine Recorder-Daten oder vorhandenen Nutzerdateien gelöscht. Nur isolierte
  künstliche Testdatenbanken werden durch den vorhandenen Testaufbau aufgeräumt.

Noch offen: gesondert freigegebene Live-Prüfung von 0.1.8 auf HA. Der erfolgreiche
0.1.7-Abschluss auf .197 bleibt im historischen Prüfbericht erhalten.
