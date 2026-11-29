# Testauftrag .197 – ausschließlich lesende Prüfung

Auftrag vom 29.11.2026: Vorher Home Assistant und MariaDB sichern, den lokalen
Teststand installieren und Verbindung, Analyse und Oberfläche prüfen.
Keine Recorder-Daten löschen und bestehende Einstellungen erhalten.

## Vorbereiteter Stand

- Lokaler Quellstand: `3efb598af36a3dbaedcad1c5e106ad18eb269347` (0.1.0).
- Git-Bundle vor der Installation erstellt und verifiziert.
- Z: zeigt auf `\\Homeassistant2\addons`; Homeassistant2 wurde als .197 aufgelöst.
- Neue App kommt in einen eigenen Ordner; vorhandene Apps werden nicht überschrieben.
- Die HA-Integration mit Löschdiensten wird für diese erste Analyseprüfung nicht installiert.
- `loeschen_freigegeben` und `automatik_freigegeben` bleiben auf `false`.
- Recorder-Konfiguration, vorhandene MariaDB-Benutzer und Rechte bleiben unverändert.

## Sicherung

- Native manuelle Sicherung gestartet:
  „Vor UGSo MariaDB Hygiene 0.1.0 – HA und MariaDB – 2026-11-29“.
- Home Assistant, alle Apps einschließlich MariaDB 4.0.0, Medien und Share ausgewählt.
- Ziel: ausschließlich „Dieses System“, keine zusätzlichen Cloud-/SFTP-Übertragungen.
- Supervisor-Aufgabe `a2feeed2`: HA-Konfiguration abgeschlossen; MariaDB-Teilbackup
  um 21:25:30 Serverzeit erfolgreich abgeschlossen. Das laufende Gesamtarchiv
  enthält `core_mariadb.tar.gz` mit 1.747.910.605 Bytes.
- Gesamtsicherung erfolgreich abgeschlossen: `a2feeed2`, 7,46 GB. Native HA-
  Detailansicht bestätigt Einstellungen und Verlauf 2026.11.3 sowie MariaDB 4.0.0.
  Alle Apps, SSL, Medien und Share sind enthalten; verschlüsselt auf diesem System.
- Die offizielle MariaDB-App verwendet für ihre Sicherung Lock-/Unlock-Hooks.
  Es wird kein zusätzlicher Wartungs- oder Löschlauf ausgeführt.

## Noch auszuführen

- Erfolgreichen Backup-Abschluss und enthaltene MariaDB-App dokumentieren.
- App-Dateien bereitstellen, native Installation/Build und lesende Verbindung konfigurieren.
- Verbindung und Schema prüfen; danach Analyse, erhaltene Übersichten und DE/EN/FR.
- Keine Bereinigungsfunktion, keine Änderungen an Aufbewahrung oder Recorder-Purge.

## Linux-Paketvorbereitung 0.1.1

Vor dem Kopieren wurde CRLF im Windows-Arbeitsverzeichnis erkannt. Die Paketierer
normalisieren jetzt ausschließlich generierte Shell-/Docker-Dateien auf LF.
42 App-Dateien wurden in den neuen Ordner Z:/ugso_mariadb_hygiene kopiert und
gegen die erwarteten Bytes geprüft. Der native App-Store erkennt 0.1.1.
Nach konkreter Nutzerbestätigung nativ installiert und gestartet (siehe unten).
Keine Integration mit Löschdiensten bereitgestellt. Beide Freigaben sind false.

## Lesender Konfigurationsbefund

Der Recorder-Hauptblock in configuration.yaml verwendet mysql / core-mariadb /
homeassistant. Zusätzlich ist ein Recorder-Eintrag unter bluetooth vorhanden;
dieser verursacht einen bereits bestehenden HA-Protokollhinweis. Die Datei wurde
nicht verändert. Zugangsdaten werden nicht in diesem Bericht gespeichert.

## Installation und erster Start 0.1.1

- Native lokale App erfolgreich als `local_ugso_mariadb_hygiene` gebaut,
  installiert und gestartet; HA bestätigt Version 0.1.1 und „Wird ausgeführt“.
- Vorhandene MariaDB-Konfiguration nur gelesen; Benutzer, Passwort und Rechte
  der MariaDB-App wurden nicht geändert.
- Ingress-Oberfläche mit UGSo-Kopfbereich, Sprach-/Designbuttons und allen
  bisherigen Übersichtsreitern geladen. Beide Löschfreigaben sind aus.
- Verbindung und Analyse noch nicht erfolgreich: Der Browser liefert beim
  Auslesen des vorhandenen Passwortfelds einen maskierten Platzhalter. Dieser
  wurde zunächst versehentlich als App-Passwort gespeichert. MariaDB meldet
  entsprechend „Access denied“. Es wurden keine Recorder-Daten verändert.
- Der anschließende Versuch einer direkten Übernahme per Zwischenablage wurde
  durch ein geöffnetes Chrome-Erweiterungsfenster unterbrochen. Die tatsächliche
  Anmeldung muss noch in die neue App übernommen und gespeichert werden; danach
  Verbindung, vollständige Analyse und DE/EN/FR auf echten Daten prüfen.
- Keine Löschintegration installiert, keine Löschfunktion verwendet und keine
  Recorder-/Aufbewahrungseinstellungen geändert. HA wurde nicht neu gestartet.

## Nach manueller Passwortspeicherung erneut geprüft

Der Nutzer meldete die Passwortspeicherung und bestätigte beide Löschsperren.
Nur die neue App wurde neu gestartet, damit Supervisor die gespeicherten Optionen
in den Container übernimmt. Home Assistant und MariaDB wurden nicht neu gestartet.

### Verbindung und Analyse

- Ziel im nativen Optionsformular: `core-mariadb:3306`, Datenbank und Benutzer
  jeweils `homeassistant`. Beide Löschfreigaben weiterhin nachweislich aus.
- Verbindungsprüfung nach App-Neustart erneut fehlgeschlagen. Das MariaDB-
  Serverprotokoll meldet weiterhin `Access denied` für `homeassistant` vom
  App-Container. Netzwerk/Server sind erreichbar; Passwort oder hostbezogene
  Kontoberechtigung werden vom Server zurückgewiesen. Welche dieser Ursachen
  zutrifft, ist mit diesem Befund allein nicht entschieden.
- Analyse samt Attribut-Analyse ausdrücklich über die Oberfläche gestartet;
  scheitert bereits am Verbindungsaufbau. Keine auswertbaren Echtdaten vorhanden.
- Keine weiteren Passwortübernahmen, Benutzer-/Rechteänderungen oder Löschläufe.

### Oberfläche

- Cockpit, Analyse, Entitäten, Events, Statistik ohne Entität, Empfehlungen,
  Regeln und Prognose lassen sich öffnen. Tabellen und lokale Standardregeln
  erscheinen; echte Kennzahlen/Diagramme bleiben mangels Analyse ungeprüft.
- Sprachwechsel DE/EN/FR und Hell/Dunkel/Auto funktionieren. Anschließend wieder
  DE und Auto eingestellt. Keine fachlichen Regeln oder Optionen geändert.
- Offene Mängel: EN übersetzt Auto fälschlich mit „Car“; dynamische Hinweise und
  mehrere Hilfetexte bleiben gemischtsprachig; FR übersetzt den Produktnamen
  uneinheitlich. Im hellen Design ist die Beschriftung von „Analyse starten“
  kontrastarm. Deshalb keine vollständige Oberflächenfreigabe.
- Der Browser meldet außerdem Fehler aus einer Chrome-Erweiterung und der
  HA-Frontend-IndexedDB; diese sind kein belegter Fehler im App-JavaScript.

Offen bleiben ein vom Server akzeptierter Zugang und danach die vollständige
Analyse-/Diagrammprüfung sowie die genannten Übersetzungs-/Kontrastkorrekturen.
