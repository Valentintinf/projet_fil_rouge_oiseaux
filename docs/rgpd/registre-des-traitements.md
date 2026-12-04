# Registre des traitements de données personnelles

> Version 0.1 du 04/12/2026 (ticket DE-37). Ce registre suit le modèle de la CNIL (article 30 du RGPD). Il couvre tous les traitements de la base du projet et des outils qui l'entourent. La façon dont les données sont triées et supprimées est décrite dans la [procédure de tri](procedure-de-tri.md).

## Pourquoi un registre, alors que le projet ne stocke aucun nom ?

Le projet ne stocke ni nom d'observateur, ni pseudonyme, ni commentaire libre. Pourtant, les observations restent des **données personnelles indirectes** (données pseudonymisées) :

- chaque ligne garde l'**identifiant** et le **lien** vers l'observation ou l'enregistrement d'origine. Sur iNaturalist ou xeno-canto, cette page affiche le nom de son auteur ;
- un point à environ 100 m près, avec une date et une heure, peut désigner le jardin d'un particulier et dire quand il y était.

Le RGPD s'applique donc. On le traite comme tel plutôt que de considérer les données comme anonymes.

## Responsable du traitement et contacts

| Rôle | Qui (étude de cas fictive) |
| --- | --- |
| Responsable du traitement | Bordeaux Métropole, Direction Nature et biodiversité |
| Délégué à la protection des données (DPO) | DPO de Bordeaux Métropole |
| Mise en œuvre technique | Data engineer du projet |
| Sous-traitants | Aucun : la base et Airflow tournent en local, dans Docker. GitHub n'héberge que le code, sans aucune donnée. |

## Vue d'ensemble

| N° | Traitement | Données personnelles | Statut |
| --- | --- | --- | --- |
| T1 | Collecte et stockage des observations iNaturalist | Indirectes (identifiant, lien, lieu, date et heure) | ✅ En production |
| T2 | Collecte et stockage des enregistrements xeno-canto | Indirectes (identifiant, lien, lieu, date et heure) | ✅ En production |
| T3 | Comptes d'accès à la plateforme (Airflow, base, future API) | Identifiant, nom, adresse e-mail, journaux de connexion | ✅ En place (Airflow), 🛠️ API à venir |
| T4 | Entretiens métier (E1) | Rôle, propos recueillis, enregistrement audio temporaire | 🛠️ À venir |
| — | Référentiel des communes (geo.api.gouv.fr) | **Aucune** : contours administratifs | Hors registre, cité pour mémoire |
| — | Référentiels TAXREF et liste rouge (INPN, PatriNat) | **Aucune** : noms d'espèces et statuts de menace | Hors registre, cité pour mémoire |

Les sources prévues (GBIF, scraping, Biodiv'Sports, Movebank) seront ajoutées au registre **avant** leur mise en production, comme le prévoit la procédure de tri.

---

## T1 – Observations iNaturalist

| Rubrique | Contenu |
| --- | --- |
| **Finalité** | Suivre l'évolution des populations d'oiseaux par commune, pour orienter les actions de la métropole en faveur de la biodiversité |
| **Base légale** | Mission d'intérêt public (article 6.1.e du RGPD) : la protection de la biodiversité fait partie des compétences de la métropole |
| **Personnes concernées** | Les observateurs qui publient sur iNaturalist des observations d'oiseaux en Gironde |
| **Données collectées** | Identifiant et lien de l'observation, date et heure, espèce, coordonnées arrondies à 3 décimales (environ 100 m), précision, indicateur de floutage, qualité, licence |
| **Données écartées dès la collecte** | Nom, pseudonyme et identifiant de l'observateur, photos, commentaires, description, lieu-dit. Les observations dont la licence n'autorise pas la réutilisation sont aussi écartées. |
| **Données sensibles (article 9)** | Aucune |
| **Source** | API publique iNaturalist. Les données ne sont pas collectées directement auprès des personnes : l'information est assurée par une mention publique (voir plus bas). |
| **Destinataires** | Équipe projet (data engineer, data analyst). Le chargé de mission biodiversité et les élus ne voient que des **indicateurs agrégés par commune**, jamais les lignes. |
| **Transferts hors UE** | Aucun pour les données stockées. iNaturalist est une plateforme américaine, mais on ne fait que lire des données qu'elle publie déjà. |
| **Durée de conservation** | Tant que l'observation reste publiée à la source sous une licence compatible. Elle est supprimée lors du contrôle mensuel si elle a disparu de la source ou si sa licence a changé. Au plus tard à la fin du projet, sauf décision d'archivage. |
| **Mesures de sécurité** | Minimisation à la collecte ; coordonnées arrondies ; base accessible par mot de passe uniquement depuis la machine du projet ; secrets dans `.env`, hors Git, avec un contrôle detect-secrets à chaque commit |
| **Où dans le code** | `src/oiseaux/ingestion/inaturalist.py` (fonction `transformer`), table `brut.inaturalist_observations` |

## T2 – Enregistrements xeno-canto

| Rubrique | Contenu |
| --- | --- |
| **Finalité** | Compléter le suivi des espèces par des enregistrements de chants géolocalisés en Gironde |
| **Base légale** | Mission d'intérêt public (article 6.1.e) |
| **Personnes concernées** | Les personnes qui publient des enregistrements d'oiseaux de Gironde sur xeno-canto |
| **Données collectées** | Identifiant et lien de l'enregistrement, lien vers le son et le sonagramme, date, heure, durée, espèces entendues, qualité, coordonnées arrondies à 3 décimales, licence, date de mise en ligne |
| **Données écartées dès la collecte** | Nom de l'enregistreur, lieu-dit (qui peut être une adresse), remarques libres. Les licences « pas de modification » (ND) sont aussi écartées. Le son lui-même n'est jamais téléchargé. |
| **Données sensibles (article 9)** | Aucune. Les recherches par zone de l'API excluent déjà les espèces protégées dont la localisation est masquée. |
| **Source** | API v3 de xeno-canto, avec une clé personnelle du projet |
| **Destinataires** | Comme pour T1 |
| **Transferts hors UE** | Aucun pour les données stockées. On ne fait que lire des données déjà publiées par xeno-canto, une fondation néerlandaise. |
| **Durée de conservation** | Comme pour T1 |
| **Mesures de sécurité** | Comme pour T1 ; en plus, la clé d'API n'apparaît jamais dans les journaux ni dans les messages d'erreur (un test le vérifie) |
| **Où dans le code** | `src/oiseaux/ingestion/xeno_canto.py` (fonction `transformer`), table `brut.xeno_canto_enregistrements` |

## T3 – Comptes d'accès à la plateforme

| Rubrique | Contenu |
| --- | --- |
| **Finalité** | Contrôler qui peut lancer les collectes, consulter la base et, plus tard, interroger l'API ; garder une trace des actions |
| **Base légale** | Intérêt légitime (article 6.1.f) : sécuriser le système d'information |
| **Personnes concernées** | Les membres de l'équipe projet, puis les agents qui auront un accès à l'API |
| **Données collectées** | Identifiant, nom, adresse e-mail professionnelle, rôle, journaux de connexion et d'exécution |
| **Destinataires** | Administrateur de la plateforme |
| **Transferts hors UE** | Aucun |
| **Durée de conservation** | Le compte : tant que la personne a besoin de l'accès, puis suppression lors de la revue trimestrielle. Les journaux : 30 jours. |
| **Mesures de sécurité** | Authentification obligatoire (Airflow avec FAB, base avec mot de passe, API avec jeton) ; mots de passe et clés dans `.env`, hors Git ; un compte nominatif par personne, sans compte partagé |
| **Où dans le code** | `docker-compose.yml` (services Airflow), variables `AIRFLOW_ADMIN_*` |

## T4 – Entretiens métier (E1)

| Rubrique | Contenu |
| --- | --- |
| **Finalité** | Recueillir les besoins des producteurs et des exploitants de la donnée |
| **Base légale** | Consentement (article 6.1.a), demandé avant chaque entretien, en particulier pour l'enregistrement |
| **Personnes concernées** | Les personnes interrogées (LPO, bénévoles, agents de la métropole) |
| **Données collectées** | Rôle, structure, propos recueillis, enregistrement audio si la personne l'accepte |
| **Destinataires** | Data engineer. Les comptes rendus sont partagés avec l'équipe projet. |
| **Transferts hors UE** | Aucun |
| **Durée de conservation** | L'enregistrement est supprimé dès que le compte rendu est validé, au plus tard 7 jours après l'entretien. Les comptes rendus ne nomment personne (on écrit le rôle) et sont gardés jusqu'à la fin du projet. |
| **Mesures de sécurité** | Stockage local, hors du dépôt Git ; aucun nom dans les comptes rendus |

---

## Droits des personnes

- **Information.** Les données ne sont pas collectées auprès des personnes elles-mêmes. Contacter chaque observateur demanderait un effort disproportionné (exception de l'article 14.5.b). L'information passe donc par une **mention publique** : elle apparaîtra dans le README, sur la page d'accueil du tableau de bord et dans la documentation de l'API. Elle présente les sources, la finalité, les données gardées et la façon d'exercer ses droits.
- **Effacement et opposition.**
  - Supprimer son observation sur iNaturalist ou xeno-canto suffit : elle disparaît du projet au contrôle mensuel suivant.
  - Une demande directe au DPO est traitée en moins d'un mois. Les lignes sont supprimées, puis ajoutées à une **liste d'exclusion** pour qu'elles ne soient jamais recollectées.
  - Le détail est dans la [procédure de tri](procedure-de-tri.md).
- **Accès et rectification.** La personne est renvoyée à la plateforme d'origine, seule à faire le lien entre l'observation et son auteur. Le projet ne peut pas retrouver une personne sans ce lien.

## Historique

| Date | Version | Changement |
| --- | --- | --- |
| 04/12/2026 | 0.1 | Création : T1 à T4 |
