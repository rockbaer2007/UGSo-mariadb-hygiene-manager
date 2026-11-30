# UGSo MariaDB Hygiene Manager

Fork indépendant de [RS DB Hygiene Manager](https://github.com/Raketenschnecke/rs-db-hygiene-manager)
d’Andreas Felsch. La [licence MIT et les droits d’auteur](../../LICENSE) sont conservés.

**La version de test locale 0.1.2 fonctionne sur .197 : connexion, schéma Recorder 53 et instantanés de structure vérifiés.**
Le cockpit, les diagrammes et les vues de structure affichent des données réelles.
L’analyse complète des attributs a atteint la limite de 120 secondes. La version locale
0.1.3 regroupe les attributs par entité et vérifie le dernier état de chaque entité ;
31 tests Python et 5 tests d’interface réussissent. Sa vérification réelle reste à faire.
Les deux autorisations de suppression restent désactivées et l’intégration de suppression n’est pas installée.
Voir le [rapport de test réel](../LIVE_TEST_197.md).

## Affichage

Le cockpit, les indicateurs, les relations entre tables, les diagrammes circulaires,
les entités, les événements, les recommandations, les règles, les aperçus des
suppressions, les journaux et les prévisions sont conservés. L’en-tête UGSo ajoute
des accents turquoise, une interface en pleine largeur et les boutons Auto /
Clair / Sombre et DE / EN / FR. Les préférences sont enregistrées.

Les fichiers de langue sont fournis localement. EN/FR ont été traduits avec une
assistance automatique ; les commandes principales et les paramètres techniques
ont été vérifiés. Une relecture humaine exhaustive des textes d’aide reste à faire.
Aucun service de traduction n’est contacté pendant le fonctionnement de l’application.

## MariaDB et nettoyage

Configurer le type, l’hôte, le port, le nom de la base et un utilisateur distinct
disposant uniquement du droit SELECT. L’application MariaDB officielle utilise
généralement `core-mariadb:3306`. Une autorité de certification facultative active
TLS avec vérification du certificat et du nom d’hôte. Conserver l’URL Recorder existante.

Les analyses sont en lecture seule. Le mot de passe n’est pas transmis à l’interface
web ni inclus dans les erreurs de base de données. Les tailles des tables/index sont
des estimations. Aucun OPTIMIZE TABLE automatique ni VACUUM MariaDB n’est exécuté.

L’application et l’intégration utilisent le domaine distinct `ugso_mariadb_hygiene`.
Les données et réglages RS existants ne sont pas remplacés ni importés. Les suppressions
passent par la file du Recorder HA et vérifient le nom de la base et l’identifiant
du serveur. Une nouvelle analyse est nécessaire après un changement de connexion.
Les protections, limites, aperçus et contrôles de schéma sont conservés ; le schéma
Recorder initialement autorisé reste le 53.

Ne désactiver la purge HA qu’après validation de la sauvegarde et du remplacement.
Les règles ne restaurent pas les données déjà supprimées. Voir les instructions de
[test local](../LOCAL_TESTS.md) et le [README anglais](../../README.md).
