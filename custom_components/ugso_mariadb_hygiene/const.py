"""Konstanten der Integration UGSo MariaDB Hygiene Manager."""
DOMAIN = "ugso_mariadb_hygiene"
KOPF = "X-DBH-Schluessel"
KOPF_VERSION = "X-DBH-Integration-Version"   # Punkt 272: die App zeigt die Version der Integration im Chip
KOPF_SCHEMA = "X-DBH-Integration-Schema"     # Punkt 302: Bereich freigegebener Recorder-Schemas, z. B. „53-53“
EVENT_LAUF_BEENDET = "ugso_mariadb_hygiene_lauf_beendet"
NAME = "UGSo MariaDB Hygiene Manager"      # Punkt 298 (0.5.6): Name der Integration, des Eintrags und des Geräts
ALTER_TITEL = "RS DB Hygiene"       # Titel bis 0.5.6b29 – wird beim Start einmal angeglichen
