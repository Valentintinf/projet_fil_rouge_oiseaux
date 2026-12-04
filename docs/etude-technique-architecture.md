# Étude technique d'architecture

> Version 0.1 du 04/12/2026. Ce document est le dossier d'architecture du projet « Oiseaux de Gironde ». Il montre que la solution est réalisable avec les moyens du système d'information (SI) de la métropole. Il montre aussi qu'elle est sécurisée, conforme au RGPD et sobre sur le plan environnemental.
>
> Il suit la trame en 13 rubriques proposée par le responsable pédagogique, et couvre la compétence C3 de l'épreuve E2. Le rapport E2 en reprendra une version courte : ce document lui sert d'annexe détaillée.
>
> Il s'appuie sur le [cadrage](cadrage.md), la [topographie des données](topographie-des-donnees.md), les [fiches de décision](decisions/README.md) et le [registre des traitements](rgpd/registre-des-traitements.md). Les points marqués 🔎 sont des hypothèses à valider, surtout avec la Direction du Numérique.

## Où trouver chaque critère de C3

| Critère du jury | Section |
| --- | --- |
| L'étude couvre l'analyse fonctionnelle : ce que fait le système, et les contraintes métier qui pèsent sur l'architecture | [1](#1-contexte-et-besoins-fonctionnels) |
| … les besoins non fonctionnels | [2](#2-besoins-non-fonctionnels) |
| … la représentation fonctionnelle | [3](#3-architecture-fonctionnelle) |
| … la représentation applicative, avec une matrice qui qualifie les flux | [4](#4-architecture-applicative-et-matrice-des-flux) |
| … la représentation d'infrastructure | [5](#5-infrastructure-et-environnements) |
| … la représentation opérationnelle | [7](#7-exploitation-et-supervision) |
| … les décisions d'architecture documentées | [8](#8-décisions-darchitecture-et-alternatives) |
| … les processus de conformité RGPD (registre, tri, suppression), définis et illustrés | [9](#9-sécurité-et-rgpd) |
| … la stratégie d'écoresponsabilité selon le RGESN | [11](#11-écoresponsabilité-rgesn) |
| … les risques et les coûts | [12](#12-risques) et [13](#13-coûts-et-ressources) |
| Les choix techniques respectent les objectifs du projet et les moyens mobilisables | [13.4](#134-les-choix-respectent-les-objectifs-et-les-moyens) |
| Les choix s'appuient sur les ressources du SI directement mobilisables | [5.4](#54-les-ressources-du-si-mobilisables) |
| L'accessibilité des livrables est anticipée, avec des adaptations de poste si nécessaire | [10](#10-accessibilité) |
| Le choix des prestataires intègre leur démarche d'écoresponsabilité | [11.3](#113-les-prestataires-et-les-services-utilisés) |
| Le choix des outils et services concourt à l'écoconception | [11.2](#112-ce-que-le-projet-applique-famille-par-famille) |

---

## 1. Contexte et besoins fonctionnels

### 1.1 Le contexte

Bordeaux Métropole, par sa Direction Nature et biodiversité, veut savoir **dans quelles communes les populations d'oiseaux évoluent le plus, et où agir en priorité**. Les données existent, mais elles sont dispersées entre plusieurs plateformes : sciences participatives, enregistrements sonores, agrégateurs scientifiques. Leurs formats, leurs licences et leurs niveaux de qualité diffèrent. Le besoin complet est décrit dans le [cadrage](cadrage.md) et dans l'avant-projet.

### 1.2 Ce que fait le système

| N° | Fonction | Pour qui | Priorité | Statut |
| --- | --- | --- | --- | --- |
| BF1 | Collecter automatiquement les observations de plusieurs sources : API, fichiers, page web, système big data | Équipe data | Indispensable | 🟡 4 sources sur 7 |
| BF2 | Protéger les données dès la collecte : retirer les données personnelles directes, filtrer les licences, arrondir les coordonnées | DPO, observateurs | Indispensable | ✅ |
| BF3 | Rattacher chaque observation à sa commune, et repérer celles de la métropole | Chargé de mission | Indispensable | ✅ pour iNaturalist |
| BF4 | Harmoniser les noms d'espèces et retirer les doublons entre sources | Data analyst | Indispensable | 🟡 Référentiel TAXREF prêt (DE-33) ; rapprochement à faire (DE-36) |
| BF5 | Calculer les indicateurs par commune et par année : nombre d'espèces, tendance 2015-2025, espèces menacées | Chargé de mission, élus | Indispensable | 🛠️ E5 |
| BF6 | Exposer les indicateurs par une API documentée | Applications de la métropole | Indispensable | 🛠️ DE-38 |
| BF7 | Restituer les indicateurs dans un tableau de bord accessible | Chargé de mission, élus, services | Indispensable | 🛠️ DE-45 |
| BF8 | Ne jamais diffuser la localisation précise d'une espèce sensible | LPO, grand public | Indispensable | 🛠️ DE-30 |
| BF9 | Traiter les demandes RGPD et les suppressions faites à la source | DPO | Indispensable | 🟡 procédures rédigées |
| BF10 | Montrer l'activité du jour en temps réel | Agents de terrain | Facultatif | ➖ Hors périmètre |

### 1.3 Les contraintes métier qui pèsent sur l'architecture

| Contrainte métier | Conséquence pour l'architecture |
| --- | --- |
| La décision se prend **par commune** | Des données géographiques en base (PostGIS) et le référentiel officiel des communes |
| Les tendances portent sur **10 ans** (2015-2025) | Il faut l'historique de GBIF : un instantané de 253 Go en Parquet. Un moteur distribué (Spark) est donc nécessaire, mais pour cette seule source. |
| Les indicateurs se consultent au plus une fois par jour | Un traitement par lots chaque nuit, sans temps réel : l'architecture reste simple et sobre |
| Les observations sont des **données personnelles indirectes** | La minimisation se fait dès la collecte, avant tout stockage. Les métiers ne voient que des agrégats. |
| Chaque donnée a sa propre **licence** | La licence est stockée sur chaque ligne, et les licences incompatibles sont écartées à la collecte |
| Les localisations des **espèces sensibles** ne doivent pas être diffusées | Aucune diffusion plus fine que la commune pour ces espèces, et les zones sensibles en référentiel |
| Aucun budget logiciel, un seul data engineer | Des outils open source, un seul hôte, Docker Compose plutôt que Kubernetes |
| Les données de la LPO peuvent ne jamais arriver | Aucune brique n'en dépend : chaque source est un module indépendant |

---

## 2. Besoins non fonctionnels

| Catégorie | Exigence | Cible | Comment on la vérifie | Statut |
| --- | --- | --- | --- | --- |
| Fraîcheur | Les données de la veille sont disponibles le matin | J+1 | Date du dernier chargement de chaque source (`ingere_le`) ; alerte au-delà de 2 jours | 🟡 Alerte à faire |
| Disponibilité | Un service de consultation, non critique | Heures ouvrées ; une journée d'interruption est acceptable 🔎 | Contrôles de santé Docker et redémarrage automatique ; la collecte incrémentale rattrape le retard | ✅ |
| Performance | Réponse de l'API pour une commune | Moins d'une seconde 🔎 | Mesure en recette (E4) | 🛠️ |
| Performance | Extraction GBIF | Moins d'une nuit 🔎 | Mesure sur un échantillon ([fiche 0003](decisions/0003-spark-sql-gbif.md)) | 🛠️ |
| Volumétrie | Tenir l'historique 2015-2025 | Moins d'un million de lignes et moins de 1 Go en base 🔎 | Taille des tables, relevée chaque mois | ✅ 14 241 lignes au 04/12/2026 |
| Sécurité | Authentification partout, moindres privilèges, secrets hors de Git | — | [Section 9](#9-sécurité-et-rgpd) | 🟡 |
| Conformité | RGPD et licences respectés | Aucune donnée personnelle directe en base | Contrôle mensuel P6 | 🟡 |
| Qualité | Chaque changement est testé avant d'être fusionné | CI verte avant chaque fusion | GitHub Actions : lint, plus de 60 cas de test, dbt | ✅ |
| Maintenabilité | Un autre data engineer peut reprendre le projet | — | Deux langages seulement (Python, SQL), fiches de décision, guide d'exploitation (DE-46) | 🟡 |
| Portabilité, réversibilité | Aucune dépendance à un éditeur | Formats ouverts (SQL, Parquet, GeoJSON), conteneurs | Le projet s'installe avec une seule commande, `docker compose up` | ✅ |
| Accessibilité | Tableau de bord et documents accessibles | Critères prioritaires du RGAA | [Section 10](#10-accessibilité) | 🛠️ |
| Sobriété | Des ressources proportionnées au besoin | Démarche RGESN | [Section 11](#11-écoresponsabilité-rgesn) | 🟡 |

---

## 3. Architecture fonctionnelle

Ce schéma montre ce que fait le système, sans parler des outils.

```mermaid
flowchart LR
    SRC["Sources de données<br/>API · fichiers · page web · big data"]
    subgraph CHAINE["Chaîne de traitement"]
        direction LR
        C["1. Collecter"] --> P["2. Protéger<br/>minimiser · filtrer · exclure"]
        P --> S["3. Stocker<br/>tel que collecté"]
        S --> R["4. Rattacher et référencer<br/>commune · espèce · menace"]
        R --> U["5. Unifier et nettoyer<br/>noms · doublons · période"]
        U --> M["6. Modéliser<br/>indicateurs par commune"]
    end
    subgraph DISPO["Mise à disposition"]
        direction TB
        A["7. Exposer<br/>API"]
        T["8. Restituer<br/>tableau de bord"]
    end
    subgraph TRANSV["Fonctions transverses"]
        direction LR
        O["Orchestrer"]
        SU["Superviser"]
        G["Gouverner<br/>RGPD · licences · qualité"]
    end
    SRC --> C
    M --> A
    M --> T
    TRANSV -.-> CHAINE
```

Le même schéma, sous forme de tableau :

| Fonction | Ce qu'elle fait | Brique technique |
| --- | --- | --- |
| 1. Collecter | Interroge chaque source, à son rythme | Modules Python, Spark pour GBIF |
| 2. Protéger | Retire les données personnelles directes, écarte les licences incompatibles et les lignes exclues, arrondit les coordonnées | Modules Python, avant tout stockage |
| 3. Stocker | Garde les données telles que collectées, une table par source | Schéma `brut` de PostgreSQL |
| 4. Rattacher et référencer | Associe chaque observation à sa commune, à son nom de référence et à son statut de menace | PostGIS, schéma `ref` |
| 5. Unifier et nettoyer | Rapproche les noms, retire les doublons et les oiseaux captifs, limite à 2015-2025 | dbt |
| 6. Modéliser | Construit les faits et les dimensions de l'entrepôt | dbt |
| 7. Exposer | Sert les indicateurs aux applications | FastAPI |
| 8. Restituer | Présente les indicateurs aux décideurs | Tableau de bord |
| Transverses | Planifient, surveillent et contrôlent l'ensemble | Airflow, CI, registre RGPD |

---

## 4. Architecture applicative et matrice des flux

### 4.1 Les composants

| Composant | Rôle | Technologie | Où dans le dépôt | Statut |
| --- | --- | --- | --- | --- |
| Modules de collecte | Appeler chaque source, transformer, charger | Python 3.14, `requests`, `psycopg` | `src/oiseaux/ingestion/` | ✅ 3 modules |
| DAG | Planifier et relancer les collectes | Airflow 3.3.2 | `dags/` | ✅ 3 DAG |
| Base du projet | Stocker les zones brute, référentiels et entrepôt ; jointures spatiales | PostgreSQL 16, PostGIS 3.7 | `sql/` | ✅ |
| Extraction big data | Filtrer l'instantané GBIF | Spark SQL (PySpark 4.3), en local | `sql/spark/` | 🛠️ DE-34 |
| Transformations | Construire et tester l'entrepôt | dbt (`dbt-postgres`) | À créer | 🛠️ E5 |
| API | Exposer les indicateurs | FastAPI | À créer | 🛠️ DE-38 |
| Tableau de bord | Restituer les indicateurs | À choisir 🔎 | — | 🛠️ DE-45 |
| Contrôles qualité | Vérifier chaque commit | pre-commit, ruff, sqlfluff, detect-secrets, pytest | `.pre-commit-config.yaml`, `tests/` | ✅ |

**Règle de conception :** les DAG ne font qu'appeler le code de `src/oiseaux`. Chaque collecte peut donc aussi se lancer à la main, ce qui facilite les tests et les reprises.

### 4.2 Le schéma applicatif

Les numéros F1 à F10 renvoient à la matrice des flux (4.3).

```mermaid
flowchart LR
    subgraph EXT["Sources externes"]
        INAT["API iNaturalist"]
        XC["API xeno-canto"]
        GEO["geo.api.gouv.fr"]
        GBIF["Bucket S3 de GBIF"]
        FIC["Fichiers TAXREF<br/>et liste rouge"]
        WEB["Page web"]
        BS["API Biodiv'Sports"]
    end
    subgraph PLAT["Plateforme du projet"]
        AF["Airflow<br/>DAG et modules Python"]
        SP["Spark SQL<br/>en local"]
        subgraph PG["PostgreSQL et PostGIS"]
            BRUT[("brut")]
            REF[("ref")]
            DWH[("entrepôt")]
        end
        DBT["dbt"]
        API["API FastAPI"]
    end
    subgraph UTIL["Utilisateurs"]
        APPS["Applications<br/>de la métropole"]
        DASH["Tableau de bord"]
    end
    INAT -- F1 --> AF
    XC -- F2 --> AF
    GEO -- F3 --> AF
    GBIF -- F4 --> SP
    FIC -- F5 --> AF
    WEB -- F6 --> AF
    BS -- F7 --> AF
    AF --> BRUT
    AF --> REF
    SP --> BRUT
    BRUT -- F8 --> DBT
    REF -- F8 --> DBT
    DBT --> DWH
    DWH -- F9 --> API
    API -- F9 --> APPS
    DWH -- F10 --> DASH
```

### 4.3 La matrice des flux

La matrice qualifie chaque flux de données du projet. Les flux F11 à F13 ne portent pas de données d'observation, mais ils font partie du système. Le détail de chaque transformation est dans la [topographie des données](topographie-des-donnees.md#partie-3--traitements-et-flux).

| N° | Source → destination | Données transportées | Protocole et format | Sens | Fréquence | Volumétrie | Sensibilité | Authentification et sécurité | Traitement associé | Statut |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F1 | API iNaturalist → `brut.inaturalist_observations` | Observations d'oiseaux en Gironde : espèce, date, lieu, validation, licence | HTTPS, REST, JSON | Entrant | Chaque nuit, incrémental | 13 210 lignes en base ; quelques dizaines par jour 🔎 | Personnelles indirectes (registre, T1) | API publique, sans compte ; une requête par seconde au plus ; `User-Agent` du projet | Filtres, minimisation, arrondi, dates impossibles vidées, insertion ou mise à jour | ✅ |
| F2 | API xeno-canto v3 → `brut.xeno_canto_enregistrements` | Métadonnées d'enregistrements : espèce, date, lieu, type de son, licence, liens | HTTPS, REST, JSON | Entrant | Chaque nuit, incrémental | 497 lignes ; aucun fichier son | Personnelles indirectes (T2) | Clé d'API dans `.env`, masquée dans les messages d'erreur ; une requête par seconde au plus | Licences ND écartées, minimisation, arrondi, insertion ou mise à jour | ✅ |
| F3 | geo.api.gouv.fr → `ref.communes` | Communes de Gironde : code INSEE, nom, intercommunalité, population, contour | HTTPS, REST, GeoJSON | Entrant | Chaque mois, rechargement complet | 534 communes | Aucune | API publique, sans compte | Contour converti en géométrie PostGIS | ✅ |
| F4 | Bucket S3 de GBIF → Spark → `brut.gbif_occurrences` | Occurrences d'oiseaux en Gironde, 2015-2025 | S3 (`s3a`, HTTPS), Parquet | Entrant | Chaque trimestre | Lecture : les colonnes utiles d'un instantané de 253 Go ; extrait : quelques Mo | Personnelles indirectes (fiche à ajouter au registre) | Lecture anonyme, aucune écriture | Filtres en Spark SQL, jeu iNaturalist écarté | 🛠️ DE-34 |
| F5 | Sites de l'INPN et de PatriNat → `ref.taxref`, `ref.liste_rouge` | Noms des oiseaux, synonymes compris ; statuts de menace par saison | HTTPS, archives ZIP : texte tabulé et CSV | Entrant | Chaque année, le 1er février, rechargement complet | Archives de 58 et 33 Mo ; 6 451 noms et 917 statuts gardés | Aucune | Téléchargement public, sans compte ; archive refusée si elle n'est pas un ZIP ou dépasse 500 Mo | Oiseaux seulement, liste nationale de métropole, chargement en une transaction | ✅ DE-33 |
| F6 | Page web → `ref.fiches_especes` | Description, lien de la photo, licence | HTTPS, HTML | Entrant | Ponctuel | Une page par espèce observée | Aucune | Respect du `robots.txt` et des conditions d'utilisation ; une requête par seconde au plus | Extraction des champs utiles | 🛠️ DE-32 |
| F7 | API Biodiv'Sports → `ref.zones_sensibles` | Contours et périodes des zones sensibles | HTTPS, REST, GeoJSON | Entrant | Chaque mois 🔎 | Quelques dizaines de zones 🔎 | Pas de données personnelles, mais sensibles pour la faune | API publique | Conversion en géométrie | 🛠️ DE-30 |
| F8 | `brut` et `ref` → entrepôt | Observations unifiées, dimensions | SQL, dans PostgreSQL | Interne | Chaque nuit, après les collectes | Celle de la zone brute | Personnelles indirectes | Réseau Docker interne ; seul le rôle de dbt écrit dans l'entrepôt | Modèles dbt testés : noms TAXREF, doublons, période | 🛠️ E5 |
| F9 | Entrepôt → API → applications | Indicateurs agrégés par commune | HTTPS, REST, JSON | Sortant | À la demande | Quelques Ko par réponse 🔎 | Aucune : des agrégats | Jeton d'accès, lecture seule, HTTPS | Agrégation, pagination | 🛠️ DE-38 |
| F10 | Entrepôt → tableau de bord | Indicateurs agrégés | SQL, connexion PostgreSQL | Sortant | Rafraîchissement quotidien | Agrégats | Aucune | Rôle « analyste » en lecture seule | Requêtes d'indicateurs | 🛠️ DE-43, DE-45 |
| F11 | Airflow → `airflow-db` | État des exécutions, comptes, journaux | SQL, réseau Docker | Interne | En continu | Faible | Personnelles : comptes et journaux (T3) | Base sans port ouvert sur la machine ; purge à 30 jours (P7) | — | ✅ Purge à faire |
| F12 | Poste du data engineer → GitHub | Code, SQL et documentation : **aucune donnée** | HTTPS (Git) | Sortant | À chaque `push` | Quelques Ko | Aucune | detect-secrets et detect-private-key avant chaque commit | Lint et tests en CI | ✅ |
| F13 | GitHub Actions → registre `ghcr.io` | Image Docker de l'application | HTTPS | Sortant | À chaque fusion sur `main` | Une image | Aucune | Jeton éphémère fourni par GitHub Actions | Construction de l'image | ➖ Prêt ; actif quand l'API aura son `Dockerfile` |

---

## 5. Infrastructure et environnements

### 5.1 Les environnements

| Environnement | Rôle | Où | Composition | Statut |
| --- | --- | --- | --- | --- |
| Développement | Écrire et tester le code, lancer les collectes | Poste du data engineer : Windows 11, WSL 2, Docker, 32 Go de RAM | Docker Compose (6 services, 3 volumes) ; Spark en local sous WSL | ✅ |
| Intégration continue | Vérifier chaque changement | Machines éphémères de GitHub Actions (Ubuntu) | Lint, tests sur une base PostGIS jetable, dbt | ✅ |
| Production (cible) | Faire tourner les collectes, l'entrepôt, l'API et le tableau de bord | Une machine virtuelle Linux du centre de données de la métropole, gérée par la Direction du Numérique 🔎 | Le même fichier Docker Compose, plus l'API et le tableau de bord | 🔎 À valider avec la Direction du Numérique |

Il n'y a pas d'environnement de recette séparé. La recette se fait sur l'environnement de production, avant de l'ouvrir aux utilisateurs. C'est proportionné à l'enjeu : un outil de consultation, sans saisie, avec des données reconstructibles.

### 5.2 La représentation d'infrastructure

```mermaid
flowchart TB
    subgraph POSTE["Poste du data engineer · Windows 11 et WSL 2 · 32 Go de RAM"]
        subgraph DC["Docker Compose · réseau interne"]
            PGS[("postgres<br/>PostGIS 16-3.7<br/>port 5433")]
            ADB[("airflow-db<br/>PostgreSQL 16<br/>aucun port ouvert")]
            AS["airflow-apiserver<br/>interface, port 8081"]
            SCH["airflow-scheduler<br/>exécute les tâches"]
            DP["airflow-dag-processor<br/>lit les DAG"]
        end
        VOL[("Volumes Docker<br/>données · métadonnées · journaux")]
        SPK["Spark SQL en local<br/>Java 21, hors Docker<br/>(à installer, DE-34)"]
    end
    NET["Sources ouvertes<br/>API · bucket GBIF · fichiers"]
    subgraph GH["GitHub"]
        REPO["Dépôt de code"]
        CI["GitHub Actions<br/>machines éphémères"]
        REG["ghcr.io<br/>images Docker"]
    end
    SCH --> PGS
    SCH --> ADB
    AS --> ADB
    DP --> ADB
    PGS --- VOL
    ADB --- VOL
    SCH -- "HTTPS" --> NET
    SPK -- "S3, accès anonyme" --> NET
    SPK --> PGS
    POSTE -- "git push" --> REPO
    REPO --> CI
    CI --> REG
```

Le même schéma, service par service (fichier `docker-compose.yml`) :

| Service | Image | Rôle | Port ouvert sur la machine | Volume |
| --- | --- | --- | --- | --- |
| `postgres` | `postgis/postgis:16-3.7` | Base du projet | 5433 | `donnees_postgres` |
| `airflow-db` | `postgres:16` | Métadonnées d'Airflow, séparées des données du projet | Aucun | `donnees_airflow` |
| `airflow-init` | `oiseaux-airflow:3.3.2` | Prépare la base d'Airflow et le compte administrateur au premier lancement, puis s'arrête | Aucun | — |
| `airflow-apiserver` | `oiseaux-airflow:3.3.2` | Interface et API d'Airflow | 8081 | `journaux_airflow` |
| `airflow-scheduler` | `oiseaux-airflow:3.3.2` | Planifie et exécute les tâches (LocalExecutor) | Aucun | `journaux_airflow` |
| `airflow-dag-processor` | `oiseaux-airflow:3.3.2` | Lit les DAG | Aucun | `journaux_airflow` |

Les tâches d'Airflow joignent la base du projet par le réseau Docker (`postgres:5432`). L'image `oiseaux-airflow` est l'image officielle d'Airflow 3.3.2 pour Python 3.14, à laquelle on ajoute les dépendances du code de collecte.

### 5.3 Le dimensionnement

| Brique | Mémoire | Remarque |
| --- | --- | --- |
| Airflow (4 conteneurs) | Environ 4 Go | [Fiche 0002](decisions/0002-orchestrateur.md) |
| PostgreSQL du projet | 1 à 2 Go 🔎 | Volumes faibles |
| API et tableau de bord | 1 à 2 Go 🔎 | À mesurer |
| Spark, pendant l'extraction GBIF | 8 Go pour le driver | Airflow est arrêté pendant l'extraction ([fiche 0003](decisions/0003-spark-sql-gbif.md)) |

En fonctionnement courant, le projet demande environ 8 Go de mémoire. **Proposition pour la production 🔎 :** une machine virtuelle de 4 processeurs virtuels, 16 Go de mémoire et 50 Go de disque. L'extraction GBIF, qui devrait durer quelques heures par trimestre 🔎, reste sur le poste du data engineer. On évite ainsi de dimensionner un serveur pour un pic rare.

### 5.4 Les ressources du SI mobilisables

| Ressource | Disponible ? | Usage |
| --- | --- | --- |
| Poste de travail de 32 Go de RAM | ✅ Existant | Développement, extraction GBIF |
| Machine virtuelle Linux dans le centre de données de la métropole | 🔎 À demander à la Direction du Numérique | Production |
| Stockage de sauvegarde de la Direction du Numérique | 🔎 À demander | Copies quotidiennes de la base |
| Annuaire des agents | 🔎 À demander | Comptes du tableau de bord, en authentification unique si l'outil le permet |
| Comptes gratuits GitHub et Jira | ✅ | Code, CI, suivi du projet |
| Clé gratuite de l'API xeno-canto | ✅ | Collecte |
| Compétences internes : data engineer (Python, SQL, Docker) et data analyst (SQL, visualisation) | ✅ | Construction et exploitation |

Le projet ne demande **aucun achat, aucun abonnement et aucun prestataire**.

---

## 6. Flux de données et orchestration

La matrice (4.3) qualifie chaque flux. Cette section montre comment ils s'enchaînent dans le temps.

| Traitement | Rythme | Flux | Dépend de | Statut |
| --- | --- | --- | --- | --- |
| DAG `collecte_inaturalist` | Chaque nuit | F1 | — | ✅ |
| DAG `collecte_xeno_canto` | Chaque nuit | F2 | — | ✅ |
| DAG `referentiel_communes` | Chaque mois | F3 | — | ✅ |
| Construction de l'entrepôt (dbt, orchestré par Airflow avec Cosmos) | Chaque nuit | F8 | Les collectes de la nuit | 🛠️ DE-44 |
| DAG `reconciliation_sources` | Chaque mois | P3 | — | 🛠️ |
| Purge des journaux | Chaque semaine | P7 | — | 🛠️ |
| Extraction GBIF | Chaque trimestre | F4 | — | 🛠️ Lancée à la main au départ (fiche 0003) |

**Trois principes communs à toutes les collectes :**
- **incrémentales :** on ne demande que ce qui a changé depuis la dernière collecte (`updated_since` pour iNaturalist, `since:` pour xeno-canto). Une option `--complet` permet de tout recharger ;
- **rejouables :** chaque ligne est insérée ou mise à jour par l'identifiant de la source. Relancer une collecte ne crée pas de doublon ;
- **résistantes aux erreurs :** 5 essais avec un délai qui double, puis 2 relances par Airflow.

---

## 7. Exploitation et supervision

Cette section est la **représentation opérationnelle** : qui fait tourner le système, quand et comment.

### 7.1 Qui fait quoi, et quand

| Rôle | Responsabilités d'exploitation |
| --- | --- |
| Data engineer | Exploitation applicative : collectes, entrepôt, API, montées de version, incidents |
| Direction du Numérique 🔎 | Hébergement : machine virtuelle, système, sauvegardes, réseau |
| Chargé de mission | Qualité métier : signale les chiffres suspects |
| DPO | Demandes des personnes, validation du registre |

| Quand | Quoi | Qui | Comment | Statut |
| --- | --- | --- | --- | --- |
| Chaque nuit | Collectes iNaturalist et xeno-canto, puis construction de l'entrepôt | Automatique | Airflow | ✅ Collectes ; 🛠️ entrepôt |
| Chaque jour ouvré | Vérifier qu'aucune tâche n'a échoué | Data engineer | Interface Airflow, puis alerte | ✅ À la main ; 🛠️ alerte |
| Chaque semaine | Purge des journaux (P7) ; veille Airflow d'une heure | Automatique ; data engineer | DAG ; fiche de veille | 🛠️ ; ✅ |
| Chaque mois | Référentiel des communes ; réconciliation avec les sources (P3) ; contrôle des données personnelles (P6) ; mise à jour des dépendances | Automatique ; data engineer | DAG ; requête de contrôle ; Dependabot | ✅ ; 🛠️ |
| Chaque trimestre | Extraction GBIF ; revue des comptes (P8) ; revue du registre (P10) ; test de restauration d'une sauvegarde | Data engineer ; DPO | Spark ; procédures | 🛠️ |
| Chaque année | Nouvelles versions de TAXREF et de la liste rouge : mettre à jour l'adresse de TAXREF, puis recharger | Automatique, le 1er février ; data engineer | DAG `referentiel_especes` | ✅ |
| À la demande | Demande d'effacement ou d'opposition (P5) ; incident | DPO, data engineer | Procédure de tri | 📄 Rédigée |

Le guide d'exploitation détaillera ces gestes au sprint 6 (DE-46). Pour l'instant, le [README](../README.md) donne les commandes de démarrage.

### 7.2 La supervision

| Ce qu'on surveille | Comment | Quand on réagit | Statut |
| --- | --- | --- | --- |
| Santé des services | Contrôles de santé Docker ; redémarrage automatique (`restart: unless-stopped`) | Un conteneur signalé « unhealthy » | ✅ |
| Réussite des collectes | Interface Airflow, 2 relances automatiques | Une tâche en échec | ✅ Consultation ; 🛠️ notification |
| Fraîcheur des données | Date du dernier chargement par source | Plus de 2 jours sans collecte réussie | 🛠️ |
| Volume chargé | Lignes chargées, ignorées et nettoyées, dans le journal de chaque collecte | Une chute anormale 🔎 | ✅ Journal ; 🛠️ alerte |
| Qualité des données | Tests dbt : unicité, valeurs non nulles, valeurs acceptées | Un test en échec | 🛠️ E5 |
| Données personnelles | Contrôle mensuel P6 | Toute détection | 🛠️ |
| Failles des composants | Veille hebdomadaire, Dependabot | Une faille qui touche une version utilisée | 🟡 Veille en place, Dependabot à activer |

### 7.3 Les incidents prévus

| Situation | Réaction automatique | Action humaine |
| --- | --- | --- |
| Une source ne répond pas, ou limite les appels (erreur 429 ou 5xx) | 5 essais avec un délai qui double, puis 2 relances par Airflow | Aucune si la source revient : la collecte du lendemain rattrape le retard |
| La clé xeno-canto est refusée | La tâche échoue, la clé n'apparaît pas dans le message | Régénérer la clé, mettre à jour `.env` |
| Un conteneur s'arrête | Redémarrage automatique | Lire les journaux si l'arrêt se répète |
| Le contrôle P6 trouve une donnée personnelle | — | Supprimer la donnée, corriger la collecte, noter l'incident |
| La veille signale une faille | — | Planifier la montée de version |
| La base est perdue | — | Restaurer la dernière sauvegarde (7.4), puis relancer les collectes en mode incrémental |

### 7.4 La sauvegarde et la reprise

**Aujourd'hui, il n'y a pas de sauvegarde** : la base vit dans un volume Docker du poste. Le risque reste limité, car la zone brute se reconstruit par une collecte complète (`--complet`). Mais la liste d'exclusion (P4) et, plus tard, l'entrepôt ne se reconstruisent pas à l'identique.

**Ce qui est prévu 🔎 :**

| Élément | Choix |
| --- | --- |
| Méthode | `pg_dump` compressé de la base du projet, chaque nuit, après la construction de l'entrepôt |
| Destination | Le stockage de sauvegarde de la Direction du Numérique, hors de la machine |
| Conservation | 7 sauvegardes quotidiennes et 4 hebdomadaires |
| Perte de données maximale (RPO) | 24 heures |
| Délai de remise en service (RTO) | Un jour ouvré |
| Contrôle | Un test de restauration chaque trimestre |

Les sauvegardes respectent les durées de conservation du registre : une donnée supprimée de la base disparaît des sauvegardes au bout de 5 semaines au plus.

### 7.5 Le déploiement et les mises à jour

- **Changement de code :** une branche par ticket, une pull request, une CI verte, puis la fusion. La production se met à jour avec `git pull` et `docker compose up -d --build` 🔎.
- **Versions figées :** chaque image a une version explicite (`postgis/postgis:16-3.7`, `apache/airflow:3.3.2-python3.14`). Rien ne change sans une décision.
- **Montée de version d'Airflow :** la veille de la semaine 49 relève une faille de la branche 3.3, corrigée en 3.4.0, qui touche le projet. Le passage en 3.4 est prévu en janvier, avant la démonstration E4.

---

## 8. Décisions d'architecture et alternatives

Les décisions importantes sont écrites dans des [fiches de décision](decisions/README.md) : contexte, options étudiées, décision, conséquences.

| Décision | Choix retenu | Alternatives écartées | Raison principale | Où |
| --- | --- | --- | --- | --- |
| Rattacher les observations aux communes | PostGIS | GeoPandas, géocodage inverse par API, DuckDB spatial | Une jointure spatiale en SQL, réutilisable par dbt et accélérée par un index | [Fiche 0001](decisions/0001-postgis.md) |
| Orchestrer | Airflow 3.3, LocalExecutor | Prefect, Dagster, cron, Airflow managé par AWS (MWAA) | Standard du métier, intégration de dbt, gratuit | [Fiche 0002](decisions/0002-orchestrateur.md) |
| Traiter le big data | Spark SQL en local | Spark dans le cloud, DuckDB, export ou API de GBIF | Un vrai moteur distribué, gratuit, validé par le formateur | [Fiche 0003](decisions/0003-spark-sql-gbif.md) |
| Stocker et modéliser | PostgreSQL 16 et dbt | Entrepôt dans le cloud (BigQuery, Snowflake), DuckDB | Volumes faibles, gratuit, tests et documentation intégrés à dbt | [Cadrage](cadrage.md) ; fiche à écrire avec la modélisation (DE-40) |
| Exposer | FastAPI | Flask, Django REST Framework | Documentation OpenAPI générée, validation des types | [Cadrage](cadrage.md) |
| Déployer | Docker Compose | Kubernetes, installation directe sur le serveur | Un seul hôte, installation reproductible, simple à exploiter | [Cadrage](cadrage.md) |
| Sons et photos | Seulement leurs liens | Stockage objet (MinIO) | Volume, droits d'auteur, RGPD | [Topographie](topographie-des-donnees.md) |
| Restituer | À choisir | Par exemple Metabase, Superset 🔎 | Critères : accessibilité, open source, authentification unique | Fiche 0004 à écrire (DE-45) |

---

## 9. Sécurité et RGPD

### 9.1 Les mesures de sécurité

| Risque | Mesure | Statut |
| --- | --- | --- |
| Fuite d'un secret | Secrets dans `.env`, hors de Git ; `.env.example` sans aucune valeur ; detect-secrets et detect-private-key à chaque commit ; tout secret affiché est considéré comme compromis et régénéré | ✅ |
| Accès non autorisé à Airflow | Connexion obligatoire (gestionnaire FAB), un compte nominatif par personne | ✅ |
| Accès non autorisé à la base | Mot de passe ; base d'Airflow sans port ouvert ; rôles séparés, en écriture pour les collectes et en lecture seule pour les analystes | 🟡 Rôles à créer (DE-43) |
| Exposition réseau en production | Aujourd'hui, les ports 5433 et 8081 sont publiés sur toutes les interfaces de la machine. En production, il faut les lier à `127.0.0.1`, et ne publier l'API et le tableau de bord que derrière un proxy HTTPS. | 🛠️ |
| Chiffrement des secrets stockés par Airflow | Le projet ne stocke ni connexion ni variable dans Airflow : tout passe par les variables d'environnement. Mais la clé Fernet a une valeur vide par défaut dans le `docker-compose.yml`, et doit être définie en production. | 🔎 À vérifier |
| Accès à l'API | Jeton d'accès, lecture seule, HTTPS, limitation du nombre d'appels 🔎 | 🛠️ DE-38 |
| Clé d'API dans les journaux | La clé xeno-canto est masquée dans les messages d'erreur | ✅ |
| Failles des dépendances | Versions figées, veille hebdomadaire, Dependabot, passage en Airflow 3.4 | 🟡 |
| Perte de données | Sauvegarde quotidienne ([7.4](#74-la-sauvegarde-et-la-reprise)) | 🛠️ |
| Dépôt public | Le dépôt ne contient que du code et de la documentation, jamais de données | ✅ |

### 9.2 Le registre des traitements

Le [registre](rgpd/registre-des-traitements.md) suit le modèle de la CNIL. Il couvre 4 traitements :

| N° | Traitement | Données personnelles | Base légale | Statut |
| --- | --- | --- | --- | --- |
| T1 | Observations iNaturalist | Indirectes : identifiant, lien, lieu, date et heure | Mission d'intérêt public | ✅ En production |
| T2 | Enregistrements xeno-canto | Indirectes : identifiant, lien, lieu, date et heure | Mission d'intérêt public | ✅ En production |
| T3 | Comptes d'accès à la plateforme | Identifiant, nom, adresse e-mail, journaux de connexion | Intérêt légitime | ✅ Airflow ; 🛠️ API |
| T4 | Entretiens métier (E1) | Rôle, propos, enregistrement temporaire | Consentement | 🛠️ |

Les observations sont des données personnelles **indirectes** : le lien mène à une page qui affiche l'auteur, et un point à 100 m près, avec une date et une heure, peut désigner le jardin d'un particulier. Le projet les traite donc comme des données pseudonymisées, pas comme des données anonymes.

### 9.3 Les processus RGPD, de la collecte à la suppression

La [procédure de tri](rgpd/procedure-de-tri.md) définit 10 procédures (P1 à P10). Le schéma montre où chacune intervient dans la vie d'une donnée.

```mermaid
flowchart TD
    SRC["Observation publiée<br/>sur une plateforme"] --> COL["Collecte"]
    COL --> P1["P1 · Minimisation<br/>aucun nom, coordonnées arrondies"]
    P1 --> P2["P2 · Filtre des licences"]
    P2 --> P4["P4 · Liste d'exclusion<br/>lignes à ne jamais recollecter"]
    P4 --> BASE[("Base du projet")]
    BASE --> AGG["Indicateurs agrégés<br/>par commune"]
    AGG --> MET["Métiers et public :<br/>jamais les lignes"]
    BASE --> P3{"P3 · Chaque mois :<br/>toujours publiée,<br/>licence toujours valide ?"}
    P3 -- "non" --> DEL["Suppression de la ligne"]
    BASE --> P6["P6 · Chaque mois :<br/>recherche de données<br/>personnelles directes"]
    P6 -- "trouvée" --> DEL
    DEM["P5 · Demande d'effacement<br/>reçue par le DPO"] --> DEL
    DEL --> EXC["Identifiant ajouté<br/>à la liste d'exclusion"]
    EXC --> P4
    JOUR[("Journaux d'Airflow")] --> P7["P7 · Chaque semaine :<br/>purge au-delà de 30 jours"]
```

Le même schéma, en texte :
1. À la collecte, chaque observation passe trois filtres : minimisation (P1), licence (P2) et liste d'exclusion (P4). Ce qui n'est pas nécessaire n'entre jamais en base.
2. En base, les métiers et le public n'accèdent qu'à des indicateurs agrégés par commune.
3. Chaque mois, on supprime les observations retirées de leur plateforme ou passées sous une licence fermée (P3), ainsi que toute donnée personnelle directe trouvée par le contrôle (P6).
4. Une demande d'effacement (P5) entraîne la suppression des lignes et leur ajout à la liste d'exclusion, pour qu'elles ne reviennent pas à la collecte suivante.
5. Chaque semaine, les journaux d'Airflow de plus de 30 jours sont purgés (P7).
6. Autour de ce cycle : la revue des comptes chaque trimestre (P8), la suppression des enregistrements d'entretien (P9) et la revue du registre (P10).

### 9.4 Exemple : une demande d'effacement

```mermaid
sequenceDiagram
    participant P as Observateur
    participant D as DPO
    participant E as Data engineer
    participant B as Base du projet
    P->>D: Demande d'effacement, avec le lien de l'observation
    D->>E: Transmet la demande et le lien
    E->>B: Supprime les lignes concernées
    E->>B: Ajoute leurs identifiants à la liste d'exclusion (P4)
    E->>B: Vérifie les vues, l'entrepôt et les exports
    E->>D: Confirme la suppression
    D->>P: Répond en moins d'un mois
    Note over D: Note la demande dans le suivi,<br/>sans copie des données
```

En texte : l'observateur écrit au DPO avec le lien de son observation. Le DPO transmet au data engineer, qui supprime les lignes, ajoute leurs identifiants à la liste d'exclusion et vérifie qu'aucune trace ne reste dans les tables dérivées. Le DPO répond à la personne en moins d'un mois. Si la personne ne donne pas de lien, on lui explique que le projet ne stocke aucun nom et ne peut pas la retrouver seul.

### 9.5 Ce qui reste à faire

| Action | Statut |
| --- | --- |
| Coder P3 (DAG de réconciliation), P4 (table `ref.exclusions`), P6 (requête de contrôle) et P7 (purge) | 🛠️ Tickets à créer |
| Rédiger la mention d'information publique | 🛠️ DE-37 |
| Ajouter GBIF au registre avant sa mise en production (P10) | 🛠️ DE-34 |
| Vérifier avec le DPO si une analyse d'impact (AIPD) est nécessaire. A priori non : pas de données sensibles, pas de suivi des personnes. | 🔎 |

---

## 10. Accessibilité

### 10.1 Les livrables

| Règle | Application |
| --- | --- |
| Structure | Titres hiérarchisés, sommaire, tableaux avec en-têtes |
| Alternatives textuelles | Chaque schéma de ce document est doublé d'un tableau ou d'un texte qui dit la même chose |
| Contrastes | Vérifiés par calcul pour le support de la réunion de lancement : au moins 4,5 pour 1 |
| Formats | Markdown, lisible au lecteur d'écran ; PDF balisés ; langue déclarée |
| Supports de présentation | Police d'au moins 18 points pour le texte ; aucune information portée par la couleur seule |

Ces règles suivent les recommandations de l'association Valentin Haüy et d'AcceDe. Elles sont détaillées dans la stratégie de communication (E3, section 9).

### 10.2 Le tableau de bord

- **Cible :** les critères prioritaires du RGAA.
- **Pour chaque graphique,** un tableau de données en alternative.
- **Des couleurs lisibles** par les personnes daltoniennes, et jamais d'information portée par la couleur seule.
- **Une navigation complète au clavier.**
- **L'accessibilité est un critère de choix de l'outil** (DE-45). Un outil qui ne permet pas ces adaptations est écarté.

### 10.3 L'API

La documentation OpenAPI est générée en HTML structuré. Les messages d'erreur sont rédigés en texte clair, sans code couleur.

### 10.4 Les adaptations des postes de travail

Les besoins sont recensés au lancement du projet, avec le référent handicap des ressources humaines. Les adaptations possibles :

| Situation | Adaptations proposées |
| --- | --- |
| Déficience visuelle | Lecteur d'écran (NVDA, gratuit) ; mode « lecteur d'écran » de VS Code ; thème à fort contraste ; loupe ; grand écran ou second écran |
| Déficience motrice | Clavier ou souris adaptés ; dictée vocale ; outils du projet entièrement utilisables au clavier (terminal, VS Code, GitHub, Jira 🔎) |
| Troubles « dys » | Police adaptée dans l'éditeur ; documentation courte et structurée ; schémas doublés de textes |
| Déficience auditive | Sous-titres des vidéos de démonstration ; comptes rendus écrits de chaque réunion |

Le choix d'outils en ligne de commande et de documents en Markdown aide déjà : ils se lisent tous au lecteur d'écran, contrairement à des schémas en image seule.

---

## 11. Écoresponsabilité (RGESN)

### 11.1 La démarche

Le projet suit le **référentiel général de l'écoconception des services numériques (RGESN)**, version 2024. L'Arcep et l'Arcom l'ont publié le 17/05/2024, avec l'ADEME, la DINUM, la CNIL et l'Inria. Il compte **78 critères**, répartis en **9 familles** : stratégie, spécifications, architecture, expérience et interface utilisateur, contenus, frontend, backend, hébergement, algorithmie. Chaque critère a un niveau de priorité : prioritaire, recommandé ou modéré. Pour se prévaloir du référentiel, il faut publier une **déclaration d'écoconception**.

**Méthode du projet :**
1. appliquer les mesures ci-dessous dès la conception ;
2. faire l'autoévaluation avec le tableur officiel du référentiel, qui calcule un score d'avancement, au sprint 7 🔎 ;
3. publier la déclaration d'écoconception dans le dépôt, à la livraison.

*Source : Arcep, fiche pratique « Référentiel général de l'écoconception des services numériques », mise à jour le 17/05/2024.*

### 11.2 Ce que le projet applique, famille par famille

| Famille du RGESN | Mesure dans le projet | Statut |
| --- | --- | --- |
| Stratégie | Le service répond à une question de décision précise. Les fonctions sans usage démontré (temps réel, data lake) sont écartées. Des indicateurs environnementaux sont suivis (11.4). | ✅ |
| Spécifications | Une fraîcheur à J+1 plutôt que le temps réel ; la période limitée à 2015-2025 ; seules les colonnes utiles sont collectées | ✅ |
| Architecture | Un seul hôte et Docker Compose ; Spark seulement pour GBIF ; LocalExecutor, sans Redis ni workers Celery ; le poste existant est réutilisé | ✅ |
| Expérience et interface utilisateur | Un tableau de bord sobre : pages légères, sans rafraîchissement automatique ni animation | 🛠️ DE-45 |
| Contenus | Aucun son ni aucune photo stockés, seulement leurs liens. Les photos des fiches d'espèces sont liées, pas copiées. | ✅ |
| Frontend | Un tableau de bord utilisable sur des postes et des navigateurs anciens 🔎 | 🛠️ |
| Backend | Collectes incrémentales ; GBIF lu par colonnes, filtré et une fois par trimestre ; données minimisées ; API paginée et agrégée, avec un cache 🔎 ; purge des journaux et suppression des données retirées à la source | 🟡 |
| Hébergement | L'hébergement interne existant plutôt qu'un nouveau service cloud ; pas de serveur dimensionné pour le pic GBIF ; une CI qui annule les exécutions devenues inutiles et saute les étapes sans code | 🟡 |
| Algorithmie | Aucun modèle d'intelligence artificielle ni d'apprentissage automatique : c'est un choix de périmètre | ✅ Non applicable |

**Les outils concourent à cette démarche :**
- **PostgreSQL plutôt qu'un entrepôt cloud :** les volumes tiennent sur une seule machine, sans service permanent à distance ;
- **Spark seulement là où le volume l'exige :** un usage de quelques heures par trimestre, au lieu d'un cluster permanent ;
- **le Parquet de GBIF lu par colonnes :** Spark ne lit que les colonnes utiles des 253 Go, et ne garde que quelques Mo ;
- **une CI frugale :** les exécutions redondantes sont annulées. Il reste à mettre les dépendances en cache, pour ne pas les retélécharger à chaque exécution.

### 11.3 Les prestataires et les services utilisés

Le projet n'a **aucun prestataire payant**. Il utilise des services gratuits, dont la démarche environnementale a été regardée :

| Service | Usage dans le projet | Démarche environnementale publiée 🔎 | Ce que le projet fait de son côté |
| --- | --- | --- | --- |
| GitHub (Microsoft) | Code, CI | Microsoft s'est engagé à être « carbone négatif » en 2030 | CI limitée au nécessaire ; cache des dépendances à ajouter |
| Jira (Atlassian) | Suivi du projet | Atlassian a publié un objectif de neutralité carbone | Usage léger |
| Bucket de GBIF sur AWS (région de Francfort) | Source big data | Amazon s'est engagé à la neutralité carbone en 2040 | Lecture par colonnes, une fois par trimestre ; seul l'extrait est gardé |
| Centre de données de la métropole | Hébergement cible | Efficacité énergétique (PUE) et origine de l'électricité à demander à la Direction du Numérique | — |

Les engagements des fournisseurs sont à vérifier dans leurs derniers rapports environnementaux avant la soutenance.

**Critères pour un futur prestataire** (hébergeur, ou outil de tableau de bord en ligne) :
- un hébergement en France ou dans l'Union européenne ;
- un indicateur d'efficacité énergétique publié (PUE) ;
- la part d'électricité renouvelable ;
- un rapport environnemental public ;
- l'adhésion au code de conduite européen sur l'efficacité énergétique des centres de données ;
- une politique de durée de vie du matériel.

### 11.4 Les indicateurs de suivi

| Indicateur | Au 04/12/2026 | Objectif |
| --- | --- | --- |
| Taille de la base | À mesurer 🔎 | Moins de 1 Go |
| Lignes en base | 14 241 | Moins d'un million |
| Volume lu sur GBIF par extraction | À mesurer sur un échantillon | Le plus faible possible : colonnes et fichiers utiles seulement |
| Minutes de CI par mois | À relever dans GitHub | Stable |
| Sons et photos stockés | 0 | 0 |

---

## 12. Risques

| Risque | Probabilité | Impact | Parade |
| --- | --- | --- | --- |
| Le data engineer est seul sur la technique | Forte | Fort | Documentation à jour, fiches de décision, CI, guide d'exploitation (DE-46) |
| Perte de la base : un seul hôte, pas encore de sauvegarde | Moyenne | Fort | Sauvegarde quotidienne et test de restauration (7.4) ; zone brute reconstructible |
| Faille d'Airflow 3.3 (veille de la semaine 49) | Forte | Moyen | Passage en Airflow 3.4 en janvier ; interface non exposée hors du poste |
| Ports exposés en production | Moyenne | Fort | Ports liés à `127.0.0.1`, proxy HTTPS (9.1) |
| Une source change son API | Moyenne | Moyen | Versions d'API explicites (xeno-canto v3), tests, veille, alerte de fraîcheur |
| Le volume lu sur GBIF est trop long à traiter | Moyenne | Moyen | Mesure sur un échantillon, traitement par lots, extraction trimestrielle |
| Mémoire insuffisante pendant l'extraction GBIF | Moyenne | Moyen | Airflow arrêté pendant l'extraction, 8 Go pour le driver Spark |
| La Direction du Numérique ne fournit pas de serveur | Moyenne | Moyen | Tout tourne en Docker : le projet peut rester sur un poste dédié, ou passer chez un hébergeur choisi avec les critères de 11.3 |
| Fuite d'un secret | Faible | Fort | detect-secrets, `.env` hors de Git, régénération immédiate |
| Fin ou changement des offres gratuites (GitHub, Jira, xeno-canto) | Faible | Moyen | Formats ouverts, code portable, copie Git locale |

---

## 13. Coûts et ressources

### 13.1 Le coût de construction

Le budget prévisionnel est détaillé dans l'avant-projet. En résumé :

| Poste | Montant |
| --- | --- |
| Coûts humains : data engineer, data analyst, chargé de mission, DPO | 20 550 € |
| Matériel : quote-part du poste existant, électricité | 300 € |
| Logiciels et services | 0 € |
| Aléas (10 %) | 2 085 € |
| **Total** | **22 935 €** |

### 13.2 Le coût de fonctionnement après la livraison 🔎

| Poste | Hypothèse | Coût annuel |
| --- | --- | --- |
| Maintenance par le data engineer | Un jour par mois, à 260 € par jour | 3 120 € |
| Machine virtuelle interne | Coût interne de la Direction du Numérique | À demander 🔎 |
| Logiciels | Open source | 0 € |

### 13.3 La comparaison avec des solutions payantes

| Brique | Solution retenue | Alternative payante écartée | Écart |
| --- | --- | --- | --- |
| Orchestration | Airflow en local, 0 € | Airflow managé par AWS (MWAA), environ 350 $ par mois ([fiche 0002](decisions/0002-orchestrateur.md)) | Environ 4 200 $ par an évités |
| Big data | Spark en local, 0 € | Spark dans le cloud (EMR, Databricks) | Coût à l'usage évité, et aucun crédit cloud n'est fourni |
| Entrepôt | PostgreSQL et dbt, 0 € | Entrepôt cloud | Abonnement évité, pour des volumes qui tiennent sur une machine |

### 13.4 Les choix respectent les objectifs et les moyens

| Objectif ou contrainte | Choix qui y répondent | Moyens mobilisés |
| --- | --- | --- |
| O1 : consolider au moins 4 sources, 2015-2025, d'ici fin janvier 2027 | Collectes Python orchestrées par Airflow ; PostGIS ; Spark pour GBIF ; TAXREF | Poste de 32 Go existant, sources ouvertes |
| O2 : mettre les indicateurs à disposition, d'ici fin février 2027 | Entrepôt dbt, API FastAPI, tableau de bord | Le même hôte, des outils open source |
| O3 : garantir la conformité et la qualité | Minimisation à la collecte, registre, CI, tests, RGAA | pre-commit et GitHub Actions, gratuits |
| Budget logiciel nul | Uniquement de l'open source et des offres gratuites | — |
| Un seul data engineer, livraison mi-avril 2027 | Une pile simple et maîtrisée : Python, SQL, Docker ; pas de Kubernetes ni de cloud | Compétences internes |
| Hébergement par la Direction du Numérique | Docker Compose, installable sur une machine virtuelle standard | Machine virtuelle à demander 🔎 |

---

## Annexe : les actions issues de cette étude

| Action | Pourquoi | Quand | Ticket |
| --- | --- | --- | --- |
| Demander à la Direction du Numérique une machine virtuelle, un stockage de sauvegarde et le PUE du centre de données | Infrastructure, RGESN | Comité de pilotage du 18/12/2026 | — |
| Mettre en place la sauvegarde quotidienne et un test de restauration | Continuité | Sprint 2 | À créer |
| Ajouter l'alerte de fraîcheur et la notification des échecs | Supervision | Sprint 3 | À créer |
| Mettre les dépendances en cache dans la CI | Sobriété | Sprint 2 | À créer |
| Activer Dependabot | Sécurité | Tout de suite | — |
| Passer en Airflow 3.4 | Faille de la branche 3.3 | Janvier 2027 | À créer |
| Lier les ports à `127.0.0.1`, définir la clé Fernet, ajouter un proxy HTTPS | Sécurité de la production | Avant la mise en production (sprint 6) | À créer |
| Écrire la fiche de décision 0004 sur l'outil de tableau de bord | Décision documentée | Sprint 5 | DE-45 |
| Faire l'autoévaluation RGESN et publier la déclaration d'écoconception | RGESN | Sprint 7 | À créer |
