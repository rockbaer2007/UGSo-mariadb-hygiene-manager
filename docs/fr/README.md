# UGSo MariaDB Hygiene Manager

**Version locale 0.1.10 :** formulaire de comptage dans l’onglet Supprimer,
avec ID de statistique, date limite locale, résultat actuel et libellés DE/EN/FR.
Aucune autorisation, règle ou ligne Recorder n’est modifiée. Les 101 tests Python
avec MariaDB locale et les 14 tests d’interface ont réussi. Vérification réelle
documentée séparément : sur .197, 191 anciennes lignes correspondantes comptées,
aucune suppression, paramètres conservés et intégration à nouveau désactivée.
MariaDB est installée sur .177 ; migration en attente pour préserver l’historique.
[Rapport actuel](../COUNT_UI_LIVE_TESTS.md).

**0.1.11 :** le contrôle distingue une connexion réussie d’un schéma Recorder
absent ou incomplet. Aucune table créée, aucun changement de Recorder. Messages
DE/EN/FR ; 106 tests Python avec MariaDB locale et 13 tests d’interface réussis
(aperçu global facultatif ignoré). L’historique SQLite reste conservé sur le Raspberry
jusqu’à la vérification de la migration, désormais terminée. Le fichier SQLite
d’origine reste conservé comme copie antérieure au basculement.
Vérifié sur .177 après sauvegarde complète 0088fbdc : paramètres conservés et
message correct en DE/EN/FR. Recorder utilise désormais MariaDB sur .177 : les
13 tables, 30 358 états historiques et 5 764 événements conservés, API d’historique
vérifiée. Analyse en lecture seule terminée en 29,8 secondes, intégration à nouveau
désactivée après les tests. [Rapport de migration](../RECORDER_MIGRATION_177.md).

Fork indépendant de [RS DB Hygiene Manager](https://github.com/Raketenschnecke/rs-db-hygiene-manager)
d’Andreas Felsch. La [licence MIT et les droits d’auteur](../../LICENSE) sont conservés.

**Version locale 0.1.9 :** prévisualisation App-Recorder en lecture seule pour une
statistique courte et une limite passée, via API backend Ingress. Options d’écriture
refusées, aucun traitement de suppression lancé. 101 tests Python réussis, avec le
véritable code de tâche Recorder et l’adaptateur SQLAlchemy sur MariaDB locale
artificielle. Aucun nouveau bouton, aucune mise à jour sur .197 ni suppression
supplémentaire. [Rapport](../APP_COUNT_PREVIEW_TESTS.md).

**0.1.8 :** avertissement PyMySQL à la fermeture corrigé et testé
avec MariaDB locale réelle. 88 tests Python et neuf tests d’interface réussis ;
test de prévisualisation facultatif ignoré. Options et format des points de reprise
inchangés. Installée sur .197 : cinq contrôles de connexion réussis, aucun nouvel
avertissement PyMySQL depuis le démarrage. Options, cache et reprise conservés,
autorisations désactivées. Aucun nouveau scan prolongé. [Rapport](../CONNECTION_CLEANUP_TESTS.md).

**Test réel autorisé sur une seule ligne :** intégration 0.1.8 installée sur .197,
prévisualisation Recorder : 192 candidates, zéro modification. Une seule ancienne
ligne de statistique courte de `sensor.fake_wecker` supprimée ; 191 restantes,
instantanés protégés inchangés. Intégration ensuite désactivée, services de suppression
absents, autorisations désactivées et options conservées. [Rapport](../DELETE_SMOKE_RESULT_197.md).

**Version locale de test 0.1.7 :** lots de suppression, caches Recorder,
limites MariaDB et protection des métadonnées renforcés. 85 tests Python réussis,
dont des transactions MariaDB locales et une restauration complète de données
artificielles. Voir le [rapport de tests](../DELETE_TESTS.md) en allemand.
Cette version 0.1.7 n’autorisait aucune suppression réelle. Le test ultérieur d’une
seule ligne avec 0.1.8 est documenté séparément et n’autorise aucune suppression supplémentaire.
Agrégation locale et création du cache sont désormais découpées en lots avec
pauses et reprise. Les 1 309 719 groupes sauvegardés ont été traités entièrement
sur le PC ; la phase finale corrigée est également vérifiée sur .197.
[Rapport de la phase finale](../OUTPUT_TESTS.md) en allemand.

**0.1.6 :** durée calculée par l’horloge monotone du serveur,
indépendante de l’heure du navigateur. Arrêt sans alerte bloquante, statut neutre.
Requêtes de statut sérialisées et reprogrammées après erreur. « Auto » corrigé en
anglais. Vérifiée sur .197 ; points de reprise toujours compatibles.

**Test précédent avec 0.1.7 sur .197 : phase finale sauvegardée terminée et vérifiée.**
Huit segments surveillés en 28 minutes 20 secondes : 1 309 719 groupes,
16 700 lignes identiques à la référence locale, sans doublons, fichiers SQLite intacts.
Sur 112 mesures par application : CPU maximale de 8,92 % pour l’application et
5,71 % pour MariaDB ; ce ne sont ni la charge totale de l’hôte ni une garantie sur les pics.
Toutes les options, identifiants compris, correspondent à l’empreinte avant mise à jour.
Toutes les autorisations d’analyse et de suppression sont à nouveau désactivées.
Un avertissement non fatal de nettoyage de connexion PyMySQL n’a pas empêché la fin
de l’analyse ; la fermeture corrigée de 0.1.8 est désormais vérifiée sur .197.
De courts essais avec arrêt et reprise sont également vérifiés après la mise à jour.
Connexion, schéma Recorder 53, structure et analyse principale vérifiés.
L’arrêt pour charge de 0.1.6 a été repris sans relire les pages source déjà terminées.
Les vues du cockpit, diagrammes et tableaux sont conservées.

### Protection contre la charge dans 0.1.4

- Analyses au démarrage et la nuit désactivées par défaut (`analyse_automatisch`).
- Autorisation séparée pour les attributs (`attribut_analyse_freigegeben`).
- Limite MariaDB de cinq secondes par requête pendant les analyses ; pauses
  de 0,5 à 30 secondes selon leur durée.
- Budget coopératif de trois minutes et bouton d’arrêt. Une requête déjà lancée
  peut continuer jusqu’à sa limite SQL.
- Aucune limite CPU fixe : des pointes restent possibles. Une grande base peut
  dépasser ces limites ; aucune reprise automatique ni faux résultat complet.
- Identifiants et résultats locaux terminés conservés après la mise à jour.
  Arrêt et reprise vérifiés sur .197 lors de deux courts essais. Le test final
  ultérieur avec 0.1.7 et sa charge mesurée sont décrits dans le bilan ci-dessus.

### Reprise des attributs dans 0.1.5

MariaDB lit au plus 500 états par bloc de clé primaire et vérifie les derniers
attributs par blocs de 100 entités. Chaque bloc terminé enregistre groupes et curseur
ensemble dans `attribute.db.scan`, fichier propre à l’application. Après arrêt ou
limite de temps, « Démarrer / reprendre les attributs » reprend manuellement au dernier
bloc enregistré sans relancer l’analyse principale. Autorisation séparée requise.

Le cache final est remplacé uniquement à la fin. Une cible ou un schéma différent,
un scan terminé ou un point de reprise de plus de 24 heures imposent un nouveau scan.
Les nouveaux états dépassant la limite initiale appartiennent au scan suivant.
Modifications et purges du Recorder restent possibles : c’est une observation sur
la durée du scan, pas un instantané transactionnel. Seuls IDs, dates et tailles sont
stockés dans le point de reprise, aucun contenu JSON des attributs ni mot de passe.
Les deux autorisations restent désactivées ; l’intégration installée ultérieurement est désactivée après le test d’une ligne.
Voir le [rapport de test réel](../LIVE_TEST_197.md).
Vérification locale : 41 tests Python, dont MariaDB 11.4.5, et dix tests d’interface/DOM réussis.
Sur .197 : environ 10,5 et 12,5 secondes selon le journal serveur. Sur six mesures,
CPU de l’application entre 0 et 1,16 pour cent, MariaDB entre 0,08 et 0,26 pour cent.
Il s’agit de statistiques par application, pas de la charge totale de l’hôte ni
d’une garantie pour un scan long.
Essai supplémentaire avec 0.1.6 : environ 8,6 secondes, affichage de 0 à 8 secondes,
statut neutre immédiat après arrêt sans dialogue ni rechargement. Sur trois mesures,
CPU de l’application au maximum 0,97 pour cent, MariaDB 0,17 pour cent. Toutes les autorisations remises sur arrêt.
La tranche de trois minutes est également vérifiée : arrêt automatique après 180 secondes,
curseur enregistré avancé. Sur 23 mesures par application pendant le scan, CPU maximale
de 1,51 pour cent pour Hygiene et 0,86 pour cent pour MariaDB. Autorisations désactivées
après le test. Un scan complet avec sa phase finale reste à qualifier.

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
