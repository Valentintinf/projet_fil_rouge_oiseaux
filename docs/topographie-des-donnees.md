# Topographie des données

> Version 0.2 du 04/12/2026. Cette topographie recense les données **nécessaires** et **disponibles** au projet. Elle suit les quatre parties demandées pour une topographie complète :
> 1. la sémantique : les objets métier et les métadonnées ;
> 2. les modèles de données : comment les données sont structurées et stockées ;
> 3. les traitements et les flux ;
> 4. la mise à disposition, les accès et les conditions d'utilisation.
>
> C'est une des sept parties du rapport de pilotage E2. Elle sert aussi de base au choix des sources d'E4 et au modèle de l'entrepôt d'E5. Volumes mesurés en base le 04/12/2026. Les points marqués 🔎 sont à vérifier.

## Sommaire

- [Introduction : les données nécessaires, en partant des usages](#introduction--les-données-nécessaires-en-partant-des-usages)
- [Partie 1 · Sémantique : le glossaire métier et les métadonnées](#partie-1--sémantique--le-glossaire-métier-et-les-métadonnées)
- [Partie 2 · Modèles de données : structure et stockage](#partie-2--modèles-de-données--structure-et-stockage)
- [Partie 3 · Traitements et flux](#partie-3--traitements-et-flux)
- [Partie 4 · Mise à disposition, accès et conditions d'utilisation](#partie-4--mise-à-disposition-accès-et-conditions-dutilisation)
- [Les écarts, les anomalies et les risques](#les-écarts-les-anomalies-et-les-risques)
- [Annexe : la couverture des cinq types de sources (C8)](#annexe--la-couverture-des-cinq-types-de-sources-c8)

---

## Introduction : les données nécessaires, en partant des usages

La question de décision est la suivante : *dans quelles communes de Bordeaux Métropole les populations d'oiseaux évoluent-elles le plus, et où la métropole doit-elle agir en priorité ?* Chaque indicateur attendu demande des données précises.

| Indicateur attendu | Données nécessaires | Source prévue | Disponible ? |
| --- | --- | --- | --- |
| Nombre d'espèces par commune et par année | Observations datées et géolocalisées, avec l'espèce | iNaturalist, xeno-canto, GBIF | 🟡 Partiel (2 sources sur 3) |
| Rattachement d'une observation à sa commune | Contours des communes, appartenance à la métropole | geo.api.gouv.fr | ✅ |
| Tendance d'une espèce sur 10 ans (2015-2025) | Un historique long et assez dense | GBIF (agrège iNaturalist, Faune-France, des programmes de suivi…) | ❌ Collecte GBIF à faire |
| Espèces menacées | Statut liste rouge de chaque espèce | Liste rouge UICN France (MNHN) | ❌ |
| Noms d'espèces cohérents entre sources | Un référentiel taxonomique commun | TAXREF (MNHN) | ❌ |
| Zones où éviter de publier des localisations précises | Zones de sensibilité pour la faune | Biodiv'Sports | ❌ Testée, pas collectée |
| Description des espèces pour le public | Nom, description, photo sous licence libre | Une page à scraper, par exemple Wikipédia 🔎 | ❌ |
| Effort d'observation, pour corriger les tendances | Nombre d'observateurs ou de sorties par zone | Pas de source identifiée 🔎 | ❌ |

Le dernier point est un **biais connu** des sciences participatives : une hausse des observations peut venir d'une hausse du nombre d'observateurs, et pas d'une hausse des oiseaux. Sans mesure de l'effort, les tendances devront être présentées avec cette réserve. C'est une question à poser aux exploitants en entretien E1.

---

## Partie 1 · Sémantique : le glossaire métier et les métadonnées

### 1.1 Le glossaire métier

Ce glossaire fixe le sens des mots du projet, pour que l'équipe technique, le chargé de mission et les élus parlent de la même chose. La dernière colonne indique où l'objet se trouve dans les données.

| Terme | Définition | Où on le trouve |
| --- | --- | --- |
| **Observation** | Le constat qu'un oiseau d'une espèce donnée a été vu ou entendu, à un endroit et à une date donnés, par une personne. C'est l'objet métier central du projet. | Une ligne de `brut.inaturalist_observations` |
| **Enregistrement sonore** | Une observation prouvée par un son (chant, cri), publiée sur xeno-canto. | Une ligne de `brut.xeno_canto_enregistrements` |
| **Occurrence** | Le nom que GBIF donne à une observation, quelle que soit son origine : observation de terrain, spécimen de musée, relevé d'un programme de suivi. | GBIF (à venir) |
| **Espèce, taxon** | Le groupe d'oiseaux identifié. Un taxon peut aussi être une sous-espèce, ou un genre quand l'identification est moins précise : c'est son **rang**. | `taxon_id`, `nom_scientifique`, `rang` |
| **Nom scientifique** | Le nom latin, en deux mots (genre et espèce), par exemple *Luscinia svecica*. Il est le même dans toutes les sources, et sert donc à les rapprocher. | `nom_scientifique` |
| **Nom vernaculaire** | Le nom courant, par exemple « gorgebleue à miroir ». Il change selon la langue : français pour iNaturalist, anglais pour xeno-canto. | `nom_francais`, `nom_anglais` |
| **Référentiel taxonomique (TAXREF)** | La liste officielle des espèces de France, tenue par le Muséum national d'histoire naturelle. Chaque nom a un identifiant (CD_NOM), et chaque synonyme renvoie au nom de référence (CD_REF). | `ref.taxref` (à venir) |
| **Statut de menace** | La catégorie de la liste rouge UICN, qui mesure le risque de disparition en France : préoccupation mineure (LC), quasi menacée (NT), vulnérable (VU), en danger (EN), en danger critique (CR). Une espèce est dite **menacée** à partir de VU. | `ref.liste_rouge` (à venir) |
| **Commune** | L'unité territoriale à laquelle on rattache chaque observation, identifiée par son code INSEE (5 caractères). | `ref.communes.code_insee` |
| **Bordeaux Métropole** | L'intercommunalité (EPCI) de 28 communes, de code SIREN 243300316. C'est le périmètre de décision du commanditaire. | `ref.communes.code_epci` |
| **Zone de sensibilité** | Un secteur où la faune est sensible au dérangement, à une période donnée (nidification, hivernage). | Biodiv'Sports (à venir) |
| **Espèce sensible** | Une espèce dont la localisation précise ne doit pas être diffusée, pour la protéger du dérangement ou du braconnage. Les plateformes floutent déjà certaines localisations. | `coordonnees_floutees` |
| **Niveau de validation** | Pour iNaturalist : « research » si l'identification est confirmée par la communauté, « needs_id » si elle reste à confirmer, « casual » s'il manque une information (date, lieu, preuve) ou si l'oiseau est captif. Pour xeno-canto : une note de A (excellente) à E sur la qualité du son. | `qualite` |
| **Précision de localisation** | Le rayon d'incertitude du lieu de l'observation, en mètres. | `precision_m` |
| **Oiseau captif** | Un oiseau en cage ou en parc. Il est à exclure des indicateurs sur les populations sauvages. | `captif` |
| **Licence** | Les conditions de réutilisation que l'auteur fixe pour chaque donnée (Creative Commons : CC0, CC BY, CC BY-NC…). | `licence` |
| **Dates d'observation, de publication, de mise à jour** | Trois dates différentes : le jour où l'oiseau a été vu, le jour où l'observation a été mise en ligne, et le jour de sa dernière modification (une identification corrigée, par exemple). | iNaturalist : `observe_le`, `cree_le`, `mis_a_jour_le` ; xeno-canto : `enregistre_le`, `mis_en_ligne_le` |
| **Effort d'observation** | Le nombre d'observateurs ou de sorties sur une zone et une période. Il sert à corriger les tendances. | Pas de source identifiée 🔎 |
| **Richesse spécifique** | Le nombre d'espèces différentes observées dans une commune sur une période. C'est le premier indicateur attendu. | Entrepôt (à venir) |
| **Tendance** | L'évolution d'un indicateur sur la période d'étude, 2015-2025. | Entrepôt (à venir) |
| **Type de son** | La nature du son enregistré : chant, cri, cri en vol… | `type_son` |
| **Espèces en fond** | Les autres espèces audibles sur un enregistrement. | `especes_en_fond` |

### 1.2 Les métadonnées des sources en production

| | iNaturalist | xeno-canto | Communes (geo.api.gouv.fr) |
| --- | --- | --- | --- |
| **Contenu** | Observations d'oiseaux en Gironde : espèce, date, lieu, niveau de validation | Enregistrements de chants en Gironde : espèce, date, lieu, type de son, qualité, lien vers le son | Les 534 communes de Gironde : code INSEE, nom, intercommunalité, population, contour |
| **Producteur, propriétaire** | Les observateurs bénévoles, sur la plateforme iNaturalist | Les enregistreurs bénévoles, sur la plateforme xeno-canto | IGN et INSEE, publiés par l'État |
| **Type de source (C8)** | Service web (API REST) | Service web (API avec clé) | Service web (API REST) |
| **Localisation** | `api.inaturalist.org/v1/observations` | `xeno-canto.org/api/3/recordings` | `geo.api.gouv.fr/departements/33/communes` |
| **Format** | JSON | JSON | GeoJSON |
| **Fréquence de mise à jour à la source** | En continu | En continu | Rare (fusions de communes) |
| **Volumétrie en base** | 13 210 observations | 497 enregistrements | 534 communes |
| **Qualité** | Variable : à filtrer selon le niveau de validation ; quelques dates impossibles, nettoyées | Note de A à E par enregistrement | Référence officielle |
| **Sensibilité** | Données personnelles indirectes (voir le [registre](rgpd/registre-des-traitements.md), T1) ; certaines localisations floutées à la source | Données personnelles indirectes (registre, T2) ; espèces protégées exclues à la source | Aucune |
| **Usage prévu** | Richesse spécifique et tendances par commune | Compléter avec les espèces plus souvent entendues que vues (nocturnes, discrètes) | Rattacher les observations aux communes, agréger par commune |

### 1.3 Les métadonnées des sources prévues

| Source | Contenu | Producteur | Type (C8) | Localisation et format | Volumétrie | Usage prévu | Statut |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **GBIF** | Occurrences d'oiseaux de toutes origines, sur une longue période | Réseau GBIF : des centaines de jeux de données | Système big data | Bucket public `gbif-open-data-eu-central-1`, Parquet | Instantané du 01/11/2026 : 253 Go, 10 346 fichiers, dont un extrait minuscule pour la Gironde | Tendances sur 10 ans | Validé par le formateur, collecte à écrire avec Spark SQL |
| **TAXREF** | Noms des espèces de France et leurs synonymes | MNHN | Fichier | Site de l'INPN, fichier texte tabulé | Quelques centaines de milliers de noms, toutes espèces confondues 🔎 | Rapprocher les noms entre sources | À faire |
| **Liste rouge UICN France** | Statut de menace des oiseaux nicheurs, hivernants et de passage | UICN France et MNHN | Fichier | CSV ou tableur | Quelques centaines de lignes 🔎 | Repérer les espèces menacées | À faire |
| **Page à scraper** | Fiches d'espèces : description, photo | À choisir, par exemple Wikipédia 🔎 | Scraping | HTML | Une page par espèce observée | Présenter les espèces au public | Page à choisir avec le formateur |
| **Base de données** | À définir | — | Base de données | SQL | — | — | Question au formateur : notre propre base PostgreSQL compte-t-elle ? |
| **Biodiv'Sports** | Zones de sensibilité pour la faune | Réseau Biodiv'Sports | Service web | API Geotrek v2, GeoJSON | Quelques dizaines de zones en Gironde 🔎 | Masquer les localisations dans les zones sensibles | Testée, collecte à écrire |
| **Faune-France (LPO)** | Observations validées par la LPO | LPO | Fichier | CSV, sur demande | — | Compléter GBIF | Demande à envoyer ; le projet ne doit pas en dépendre |
| **Movebank** | Trajets GPS d'oiseaux suivis | Chercheurs, par étude | Service web | API publique, JSON | — | — | Facultatif (temps réel hors périmètre) |
| **BirdWeather** | Détections acoustiques en continu | Stations des particuliers | Service web (GraphQL) | JSON | — | — | Facultatif |

---

## Partie 2 · Modèles de données : structure et stockage

### 2.1 La nature des données : structurées, semi-structurées, non structurées

| Source | Forme à la source | Nature | Ce qu'on stocke |
| --- | --- | --- | --- |
| iNaturalist | JSON imbriqué (taxon, point GeoJSON, observateur) | Semi-structurée | Des colonnes typées, après aplatissement ; les données de l'observateur sont écartées |
| xeno-canto | JSON | Semi-structurée | Des colonnes typées ; la liste des espèces en fond est gardée en tableau (`TEXT[]`) |
| geo.api.gouv.fr | GeoJSON | Semi-structurée | Le contour devient une géométrie PostGIS (`MULTIPOLYGON`) |
| GBIF | Parquet : colonnes typées, quelques listes imbriquées | Structurée | Un extrait filtré, dans une table |
| TAXREF, liste rouge | Fichier texte tabulé, CSV | Structurée | Des tables de référence |
| Page web | HTML | Non structurée | Les champs utiles extraits (nom, description, lien de la photo, licence) |
| Sons xeno-canto, photos iNaturalist | Audio, images | Non structurée | **Rien** : seulement leur lien (`url_son`, `url_sonagramme`, `url`) |

### 2.2 Le stockage

Toutes les données sont stockées dans **PostgreSQL 16 avec l'extension PostGIS**, dans un conteneur Docker (voir la [fiche 0001](decisions/0001-postgis.md)). La base est organisée en zones, chacune dans son schéma :

| Schéma | Rôle | Contenu | Statut |
| --- | --- | --- | --- |
| `brut` | Les données telles que collectées, une table par source | Sélection des colonnes utiles, minimisation RGPD ; aucune règle métier | ✅ 2 tables |
| `ref` | Les référentiels, qui changent peu | Communes, puis TAXREF, liste rouge, zones sensibles, fiches d'espèces | ✅ 1 table |
| Entrepôt | Les données prêtes pour l'analyse, en étoile | Faits et dimensions construits avec dbt | À faire (E5) |

Les règles communes aux tables brutes :
- la **clé primaire est l'identifiant de la source** : rejouer une collecte met à jour les lignes existantes, sans créer de doublon ;
- une colonne `ingere_le` date le chargement de chaque ligne ;
- les coordonnées sont stockées arrondies à 3 décimales (environ 100 m), et un **point PostGIS** (`geom`, en WGS 84) en est calculé automatiquement, avec un index spatial.

Les scripts de création sont versionnés dans le dossier `sql/` du dépôt.

### 2.3 Les tables en place

```mermaid
erDiagram
    INATURALIST_OBSERVATIONS }o--o| COMMUNES : "est située dans"
    XENO_CANTO_ENREGISTREMENTS }o--o| COMMUNES : "est situé dans (à faire)"
    INATURALIST_OBSERVATIONS {
        bigint id PK
        date observe_le
        text nom_scientifique
        text qualite
        text licence
        geometry geom
    }
    XENO_CANTO_ENREGISTREMENTS {
        bigint id PK
        date enregistre_le
        text nom_scientifique
        text type_son
        text licence
        geometry geom
    }
    COMMUNES {
        text code_insee PK
        text nom
        text code_epci
        geometry geom
    }
```

Le lien entre une observation et sa commune n'est pas une clé étrangère : c'est une **jointure spatiale** (le point est-il dans le contour ?). Une observation hors de la Gironde n'a pas de commune. Les tableaux ci-dessous détaillent chaque table.

**`brut.inaturalist_observations`** : une ligne par observation (13 210 lignes).

| Groupe | Colonnes | Remarque |
| --- | --- | --- |
| Identifiant | `id` (clé primaire) | L'identifiant iNaturalist |
| Espèce | `taxon_id`, `nom_scientifique`, `nom_francais`, `rang` | |
| Dates | `observe_le`, `observe_a`, `cree_le`, `mis_a_jour_le` | Les dates impossibles sont vidées |
| Lieu | `latitude`, `longitude`, `precision_m`, `coordonnees_floutees`, `geom` | Coordonnées arrondies |
| Validation et droits | `qualite`, `captif`, `licence` | |
| Traçabilité | `url`, `ingere_le` | Le lien permet de remonter à la source et à son auteur |

**`brut.xeno_canto_enregistrements`** : une ligne par enregistrement (497 lignes).

| Groupe | Colonnes | Remarque |
| --- | --- | --- |
| Identifiant | `id` (clé primaire) | L'identifiant xeno-canto |
| Espèce | `nom_scientifique`, `nom_anglais`, `statut_identification`, `especes_en_fond` | `especes_en_fond` est une liste |
| Dates | `enregistre_le`, `heure`, `mis_en_ligne_le` | L'heure est gardée en texte, telle que fournie |
| Lieu | `latitude`, `longitude`, `geom` | Coordonnées arrondies |
| Son | `type_son`, `qualite`, `duree_s`, `url_son`, `url_sonagramme` | Aucun fichier audio stocké |
| Droits et traçabilité | `licence`, `url`, `ingere_le` | |

**`ref.communes`** : une ligne par commune de Gironde (534 lignes, dont 28 de Bordeaux Métropole).

| Colonnes | Remarque |
| --- | --- |
| `code_insee` (clé primaire), `nom`, `code_epci`, `population` | `code_epci` = 243300316 pour Bordeaux Métropole |
| `geom` | Le contour (`MULTIPOLYGON`), avec un index spatial |
| `mis_a_jour_le` | Date du dernier rechargement |

**`brut.inaturalist_observations_communes`** (vue) : pour chaque observation, son code INSEE, le nom de sa commune et un repère « Bordeaux Métropole ». Elle est provisoire : elle deviendra un modèle dbt avec l'entrepôt.

### 2.4 Les modèles à venir

| Table prévue | Contenu | Clé | Ticket |
| --- | --- | --- | --- |
| `brut.gbif_occurrences` | Occurrences d'oiseaux en Gironde, 2015-2025, hors jeu iNaturalist | Identifiant GBIF | DE-34 |
| `ref.taxref` | Noms scientifiques et vernaculaires, rang, nom de référence | CD_NOM | DE-33 |
| `ref.liste_rouge` | Catégorie de menace par espèce et par saison (nicheur, hivernant, de passage) | CD_NOM et saison | DE-33 |
| `ref.zones_sensibles` | Contour, période et espèces concernées | Identifiant de la zone | DE-30 |
| `ref.fiches_especes` | Description, lien de la photo et sa licence | Nom scientifique | DE-32 |

**L'entrepôt (E5), en première approche 🔎 :** un modèle en étoile, à valider avec le data analyst.
- **Le fait :** une observation, quelle que soit sa source (iNaturalist, xeno-canto ou GBIF).
- **Les dimensions :**
  - l'espèce, avec son nom de référence TAXREF et son statut de menace ;
  - la commune, avec son appartenance à la métropole ;
  - la date ;
  - la source, avec la licence et le niveau de validation.

---

## Partie 3 · Traitements et flux

### 3.1 Le schéma des flux

```mermaid
flowchart LR
    subgraph SRC["Sources"]
        INAT["iNaturalist<br/>API REST"]
        XC["xeno-canto<br/>API avec clé"]
        GEO["geo.api.gouv.fr<br/>API REST"]
        GBIF["GBIF<br/>Parquet, 253 Go"]
        FIC["TAXREF · liste rouge<br/>fichiers"]
        WEB["Page web<br/>scraping"]
        BS["Biodiv'Sports<br/>API REST"]
    end

    subgraph BASE["PostgreSQL + PostGIS"]
        BRUT["Zone brute<br/>schéma brut"]
        REF["Référentiels<br/>schéma ref"]
        DWH["Entrepôt<br/>schéma en étoile (dbt)"]
    end

    subgraph SORTIE["Mise à disposition"]
        API["API REST<br/>FastAPI"]
        DASH["Tableau de bord"]
    end

    INAT & XC -->|"quotidien, Airflow"| BRUT
    GEO -->|"mensuel, Airflow"| REF
    GBIF -->|"Spark SQL, extrait Gironde"| BRUT
    FIC & WEB & BS --> REF
    BRUT & REF -->|"nettoyage, rattachement aux communes"| DWH
    DWH --> API & DASH

    classDef fait fill:#E8F5E9,stroke:#2E7D32,color:#1B1B1B
    classDef afaire fill:#FFF3E0,stroke:#EF6C00,color:#1B1B1B,stroke-dasharray: 4 3
    class INAT,XC,GEO,BRUT,REF fait
    class GBIF,FIC,WEB,BS,DWH,API,DASH afaire
```

En vert, ce qui est en place ; en orange pointillé, ce qui reste à faire. Le tableau suivant décrit les mêmes flux, traitement par traitement.

### 3.2 Les traitements, un par un

| Traitement | Entrée → sortie | Transformations | Fréquence et outil | Statut |
| --- | --- | --- | --- | --- |
| Collecte iNaturalist | API → `brut.inaturalist_observations` | Filtre : oiseaux, Gironde, licences réutilisables. Données de l'observateur écartées, coordonnées arrondies, dates impossibles vidées. | Chaque jour, DAG `collecte_inaturalist`, incrémental (`updated_since`) | ✅ |
| Collecte xeno-canto | API v3 → `brut.xeno_canto_enregistrements` | Filtre : oiseaux, rectangle autour de la Gironde, licences ND écartées. Nom de l'enregistreur, lieu-dit et remarques écartés, coordonnées arrondies, dates incomplètes vidées. | Chaque jour, DAG `collecte_xeno_canto`, incrémental (`since:`) | ✅ |
| Référentiel des communes | geo.api.gouv.fr → `ref.communes` | Contour converti en géométrie PostGIS ; rechargement complet | Chaque mois, DAG `referentiel_communes` | ✅ |
| Rattachement aux communes | Zone brute + `ref.communes` → vue `inaturalist_observations_communes` | Jointure spatiale, repère « Bordeaux Métropole » | À chaque lecture (vue) | ✅ iNaturalist ; xeno-canto à faire |
| Extraction GBIF | Bucket S3 → `brut.gbif_occurrences` | Requêtes Spark SQL : oiseaux, Gironde, 2015-2025, sans le jeu iNaturalist | Chaque trimestre | À faire (DE-34) |
| Référentiels TAXREF et liste rouge | Fichiers → `ref` | Chargement, normalisation des noms | Chaque année, à chaque nouvelle version | À faire (DE-33) |
| Scraping des fiches d'espèces | Page web → `ref.fiches_especes` | Extraction des champs utiles, licence gardée | Ponctuel | À faire (DE-32) |
| Zones sensibles | API Biodiv'Sports → `ref.zones_sensibles` | Contours et périodes | Chaque mois 🔎 | À faire (DE-30) |
| Agrégation et nettoyage (C10) | Zone brute + référentiels → données unifiées | Noms rapprochés avec TAXREF, doublons retirés, oiseaux captifs écartés, période 2015-2025 | Chaque jour | À faire (DE-36) |
| Entrepôt | Données unifiées → faits et dimensions | Modèles dbt testés | Chaque jour, après les collectes | À faire (E5) |
| Contrôles RGPD | Tables brutes et journaux d'Airflow | Suppression des lignes retirées ou passées sous une licence fermée à la source (P3) ; liste d'exclusion appliquée à chaque collecte (P4) ; recherche de données personnelles directes (P6) ; purge des journaux de plus de 30 jours (P7) | P3 et P6 chaque mois, P4 à chaque collecte, P7 chaque semaine | À faire (voir la [procédure de tri](rgpd/procedure-de-tri.md)) |

### 3.3 Ce que garantissent les traitements

- **Pas de doublon :** chaque ligne est insérée ou mise à jour par l'identifiant de la source. Une collecte peut donc être relancée sans risque.
- **Reprise sur erreur :** en cas d'erreur 429, 5xx ou réseau, la collecte réessaie jusqu'à 5 fois, avec un délai qui double à chaque essai (2, 4, 8… secondes). Si la tâche échoue quand même, Airflow la relance 2 fois, à 5 minutes d'intervalle.
- **Respect des sources :** une requête par seconde au plus, et un en-tête `User-Agent` qui identifie le projet.
- **Traçabilité :** la date de chargement de chaque ligne (`ingere_le`), les journaux Airflow, et le nombre de lignes chargées, ignorées ou nettoyées dans chaque journal de collecte.
- **Tests :** chaque transformation a ses tests automatiques, lancés par la CI à chaque push.

---

## Partie 4 · Mise à disposition, accès et conditions d'utilisation

### 4.1 Les conditions d'accès et d'usage des sources

| Source | Mode d'accès | Limites | Licence et conditions d'usage |
| --- | --- | --- | --- |
| iNaturalist | API publique, sans compte | Une requête par seconde au plus | Une licence par observation. On garde CC0, CC BY, CC BY-SA, CC BY-NC et CC BY-NC-SA, soit environ 56 % des observations. Les licences NC interdisent l'usage commercial. |
| xeno-canto | API v3, avec une clé personnelle gratuite, gardée hors de Git | Une requête par seconde au plus | Une licence par enregistrement ; les licences ND sont écartées. Les espèces protégées sont exclues des recherches par zone. |
| geo.api.gouv.fr | API publique, sans compte | — | Licence Ouverte (Etalab) : réutilisation libre, en citant la source |
| GBIF | Bucket S3 public, sans compte | Volume réseau : 253 Go par instantané | Une licence par jeu de données (CC0, CC BY, CC BY-NC). GBIF demande de citer les jeux de données utilisés 🔎. |
| TAXREF, liste rouge | Téléchargement sur le site de l'INPN | — | À vérifier 🔎 |
| Biodiv'Sports | API publique | — | À vérifier 🔎 |
| Faune-France | Sur demande à la LPO Aquitaine | — | Convention à établir. Ses conditions d'utilisation interdisent le scraping. |

### 4.2 Qui accède à quoi

Chaque public n'accède qu'à ce dont il a besoin, en lecture seule dès qu'il ne modifie pas les données.

| Zone | Public | Mode d'accès | Droits | Statut |
| --- | --- | --- | --- | --- |
| Zone brute et référentiels | Data engineer ; compte de service d'Airflow | Connexion PostgreSQL ; mots de passe dans `.env`, jamais dans Git | Lecture et écriture | ✅ |
| Entrepôt | Data analyst ; outil de tableau de bord | Rôle « analyste » | Lecture seule | À faire (DE-43) |
| API REST | Applications et services de la métropole | Jeton d'authentification ; documentation OpenAPI | Lecture seule ; un appel sans jeton valide est refusé | À faire (DE-38) |
| Tableau de bord | Chargé de mission, services, élus | Compte de la métropole 🔎 | Consultation | À faire (DE-45) |
| Grand public | Par la Direction de la Communication | Chiffres agrégés, validés par le chargé de mission | — | — |

### 4.3 Les conditions d'utilisation des données produites

- **Citer les auteurs, sans stocker leur nom.** Les licences CC BY demandent de citer l'auteur, mais le projet ne garde pas les noms des observateurs (RGPD). Chaque observation garde donc son lien (`url`), qui mène à l'auteur sur la plateforme. Les restitutions citent « les contributeurs d'iNaturalist et de xeno-canto », avec la licence. Cet arbitrage est à valider avec le DPO 🔎.
- **Pas d'usage commercial.** Une partie des données est sous licence NC : elles servent à une mission de service public, et ne sont ni vendues ni cédées. Une rediffusion reprend la licence la plus restrictive des données qu'elle contient.
- **Protéger les espèces sensibles.** Aucune localisation plus précise que la commune n'est diffusée pour une espèce menacée, ou dans une zone de sensibilité. En base, les coordonnées sont déjà arrondies à environ 100 m.
- **Respecter les données personnelles.** Les observations sont des données personnelles indirectes : leur traitement est décrit dans le [registre](rgpd/registre-des-traitements.md), et la [procédure de tri](rgpd/procedure-de-tri.md) fixe les contrôles et les suppressions.
- **Afficher les limites.** Chaque indicateur rappelle le biais d'effort d'observation et la part d'observations validées.

---

## Les écarts, les anomalies et les risques

| Constat | Conséquence | Action |
| --- | --- | --- |
| Des observations iNaturalist datées du 01/01/1970 | Analyse du 04/12/2026 : 3 observations, publiées le même soir (21/08/2026) en 2 minutes, toutes à minuit UTC pile. C'est la date « zéro » des systèmes informatiques, signe d'une date absente (photos sans date). À côté, 4 observations de juillet 1980, publiées en 2014, sont des carnets anciens saisis plus tard : elles sont plausibles. | ✅ Règle de nettoyage dans la collecte (DE-36) : les dates impossibles sont vidées (le 01/01/1970 à minuit UTC, ou une date postérieure à la publication), mais l'observation est gardée. Les dates anciennes plausibles sont conservées ; la période 2015-2025 sera filtrée dans l'entrepôt. |
| Aucune collecte depuis le 05/11/2026 | Les conteneurs étaient arrêtés. La collecte incrémentale rattrapera le retard au prochain lancement, mais la base n'est pas à jour. | Relancer Airflow ; à terme, une alerte si aucune collecte n'a réussi depuis 2 jours |
| Le rectangle de recherche xeno-canto dépasse la Gironde | Des enregistrements des départements voisins sont en base | Rattacher aussi les enregistrements aux communes, et écarter ceux hors de Gironde |
| Pas de mesure de l'effort d'observation | Les tendances peuvent refléter le nombre d'observateurs plutôt que les oiseaux | Le dire dans les indicateurs, et poser la question en entretien E1 |
| Noms d'espèces différents d'une source à l'autre (nom anglais pour xeno-canto, nom français pour iNaturalist) | Impossible de compter les espèces sans référentiel commun | Rapprocher les noms scientifiques avec TAXREF |
| Les mêmes observations peuvent arriver par deux chemins (iNaturalist en direct, et via GBIF qui l'agrège) | Doublons et surestimation | Écarter le jeu de données iNaturalist lors de la collecte GBIF, ou dédoublonner par identifiant d'origine 🔎 |
| Citer les auteurs sans stocker leur nom | Tension entre les licences CC BY et la minimisation RGPD | Lien vers chaque observation, citation collective ; à valider avec le DPO |
| Source « base de données » non confirmée | C8 n'est pas acquise si ce type manque | Question au formateur |
| Données de la LPO dépendantes d'une réponse extérieure | Calendrier incertain | Le projet fonctionne sans : GBIF et iNaturalist suffisent |

---

## Annexe : la couverture des cinq types de sources (C8)

Les cinq types sont exigés ensemble pour valider C8.

| Type exigé | Source retenue | Statut |
| --- | --- | --- |
| Service web (API REST) | iNaturalist, xeno-canto, geo.api.gouv.fr | ✅ En production |
| Page web (scraping) | Fiches d'espèces, page à choisir | ❌ À faire |
| Fichier de données | TAXREF et liste rouge | ❌ À faire |
| Base de données | À confirmer avec le formateur | ❓ Question ouverte |
| Système big data | GBIF avec Spark SQL | ❌ À faire (validé) |
