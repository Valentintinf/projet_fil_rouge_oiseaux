# Topographie des données

> Version 0.1 du 04/12/2026. Cette topographie recense les données **disponibles** et les données **nécessaires** au projet, d'où elles viennent, sous quelle forme, avec quelles contraintes, et ce qui manque encore. C'est une des sept parties du rapport de pilotage E2. Elle sert aussi de base au choix des sources d'E4 et au modèle de l'entrepôt d'E5.
>
> Volumes mesurés en base le 04/12/2026. Les points marqués 🔎 sont à vérifier.

## Sommaire

1. Les données nécessaires, en partant des usages
2. Les données disponibles, source par source
3. Ce qui est déjà en base
4. Les flux de données
5. La couverture des cinq types de sources (C8)
6. Les écarts, les anomalies et les risques

---

## 1. Les données nécessaires, en partant des usages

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

## 2. Les données disponibles, source par source

### 2.1 Sources en production

| | iNaturalist | xeno-canto | Communes (geo.api.gouv.fr) |
| --- | --- | --- | --- |
| **Contenu** | Observations d'oiseaux en Gironde : espèce, date, lieu, qualité | Enregistrements de chants en Gironde : espèce, date, lieu, type de son, qualité, lien vers le son | Les 534 communes de Gironde : code INSEE, nom, intercommunalité, contour |
| **Producteur** | Observateurs bénévoles, sciences participatives | Enregistreurs bénévoles | IGN et INSEE, via l'État |
| **Type (C8)** | Service web (API REST) | Service web (API avec clé) | Service web (API REST) |
| **Format** | JSON | JSON | GeoJSON |
| **Accès** | API publique, environ 60 requêtes par minute | API v3, clé gratuite | API publique |
| **Fréquence de mise à jour** | En continu | En continu | Rare (fusions de communes) |
| **Collecte** | Quotidienne, incrémentale (`updated_since`) | Quotidienne, incrémentale (`since:`) | Mensuelle, rechargement complet |
| **Licence** | Par observation : seules CC0, CC BY, CC BY-SA, CC BY-NC et CC BY-NC-SA sont gardées (environ 56 % des observations) | Par enregistrement : les licences ND sont écartées | Licence Ouverte (Etalab) |
| **Données personnelles** | Indirectes (voir le [registre](rgpd/registre-des-traitements.md), T1) | Indirectes (registre, T2) | Aucune |
| **Précision géographique** | Arrondie à environ 100 m ; certaines coordonnées sont déjà floutées à la source | Arrondie à environ 100 m | Contour exact |
| **Table** | `brut.inaturalist_observations` | `brut.xeno_canto_enregistrements` | `ref.communes` |

### 2.2 Sources prévues

| Source | Contenu | Type (C8) | Format | Accès et licence | Statut |
| --- | --- | --- | --- | --- | --- |
| **GBIF** | Occurrences d'oiseaux de toutes origines, sur une longue période | Système big data | Parquet : snapshot du 01/11/2026, 253 Go, 10 346 fichiers | Bucket public `gbif-open-data-eu-central-1`, sans compte ; licence par jeu de données (CC0, CC BY, CC BY-NC) | Validé par le formateur, collecte à écrire avec Spark SQL |
| **TAXREF** | Référentiel des noms d'espèces de France, avec leurs synonymes | Fichier | Fichier texte tabulé ou CSV | Téléchargement sur le site de l'INPN, Licence Ouverte 🔎 | À faire |
| **Liste rouge UICN France** | Statut de menace des oiseaux nicheurs, hivernants et de passage | Fichier | CSV ou tableur | INPN et UICN France, licence à vérifier 🔎 | À faire |
| **Page à scraper** | Fiches d'espèces (description, photo) | Scraping | HTML | Licence ouverte obligatoire, par exemple CC BY-SA pour Wikipédia 🔎 | Page à choisir avec le formateur |
| **Base de données** | À définir | Base de données | SQL | — | Question au formateur : notre propre base PostgreSQL compte-t-elle ? |
| **Biodiv'Sports** | Zones de sensibilité pour la faune | Service web | GeoJSON | API Geotrek v2 publique | Testée, collecte à écrire |
| **Faune-France (LPO)** | Observations validées par la LPO | Fichier | CSV | Sur demande à la LPO Aquitaine | Demande à envoyer ; le projet ne doit pas en dépendre |
| **Movebank** | Trajets GPS d'oiseaux suivis | Service web | JSON | API publique, licence propre à chaque étude | Facultatif (temps réel hors périmètre) |
| **BirdWeather** | Détections acoustiques en continu | Service web (GraphQL, temps réel) | JSON | Licence à confirmer | Facultatif |

---

## 3. Ce qui est déjà en base

Volumes mesurés le 04/12/2026 :

| Table | Lignes | Première date | Dernière date | Remarque |
| --- | --- | --- | --- | --- |
| `brut.inaturalist_observations` | 13 210 | 01/01/1970 ⚠️ | 05/11/2026 | Les dates du 01/01/1970 sont des dates absentes, nettoyées depuis (voir section 6). Après nettoyage, la vraie première date est en juillet 1980. |
| `brut.xeno_canto_enregistrements` | 497 | 22/10/2009 | 27/10/2026 | Dates d'enregistrement ; les dates incomplètes à la source sont laissées vides |
| `ref.communes` | 534 | — | — | Dont 28 communes de Bordeaux Métropole |

Ces volumes sont faibles. Une base PostgreSQL les absorbe sans difficulté. Le seul volume qui justifie un outil big data est le snapshot GBIF, d'où le choix de Spark SQL pour cette source uniquement.

---

## 4. Les flux de données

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

En vert, ce qui est en place ; en orange pointillé, ce qui reste à faire.

---

## 5. La couverture des cinq types de sources (C8)

Les cinq types sont exigés ensemble pour valider C8.

| Type exigé | Source retenue | Statut |
| --- | --- | --- |
| Service web (API REST) | iNaturalist, xeno-canto, geo.api.gouv.fr | ✅ En production |
| Page web (scraping) | Fiches d'espèces, page à choisir | ❌ À faire |
| Fichier de données | TAXREF et liste rouge | ❌ À faire |
| Base de données | À confirmer avec le formateur | ❓ Question ouverte |
| Système big data | GBIF avec Spark SQL | ❌ À faire (validé) |

---

## 6. Les écarts, les anomalies et les risques

| Constat | Conséquence | Action |
| --- | --- | --- |
| Des observations iNaturalist datées du 01/01/1970 | Analyse du 04/12/2026 : 3 observations, publiées le même soir (21/08/2026) en 2 minutes, toutes à minuit UTC pile. C'est la date « zéro » des systèmes informatiques, signe d'une date absente (photos sans date). À côté, 4 observations de juillet 1980, publiées en 2014, sont des carnets anciens saisis plus tard : elles sont plausibles. | ✅ Règle de nettoyage dans la collecte (DE-36) : les dates impossibles sont vidées (le 01/01/1970 à minuit UTC, ou une date postérieure à la publication), mais l'observation est gardée. Les dates anciennes plausibles sont conservées ; la période 2015-2025 sera filtrée dans l'entrepôt. |
| Aucune collecte depuis le 05/11/2026 | Les conteneurs étaient arrêtés. La collecte incrémentale rattrapera le retard au prochain lancement, mais la base n'est pas à jour. | Relancer Airflow ; à terme, une alerte si aucune collecte n'a réussi depuis 2 jours |
| Pas de mesure de l'effort d'observation | Les tendances peuvent refléter le nombre d'observateurs plutôt que les oiseaux | Le dire dans les indicateurs, et poser la question en entretien E1 |
| Noms d'espèces différents d'une source à l'autre (nom anglais pour xeno-canto, nom français pour iNaturalist) | Impossible de compter les espèces sans référentiel commun | Rapprocher les noms scientifiques avec TAXREF |
| Les mêmes observations peuvent arriver par deux chemins (iNaturalist en direct, et via GBIF qui l'agrège) | Doublons et surestimation | Écarter le jeu de données iNaturalist lors de la collecte GBIF, ou dédoublonner par identifiant d'origine 🔎 |
| Source « base de données » non confirmée | C8 n'est pas acquise si ce type manque | Question au formateur |
| Données de la LPO dépendantes d'une réponse extérieure | Calendrier incertain | Le projet fonctionne sans : GBIF et iNaturalist suffisent |
