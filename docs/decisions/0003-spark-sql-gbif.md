# 0003 – Extraire les données GBIF avec Spark SQL, en local

- **Statut :** ✅ acceptée
- **Date :** 04/12/2026
- **Ticket :** DE-34

## Contexte

L'épreuve E4 (C8) exige d'extraire des données depuis **cinq types de sources**, dont un **système big data**. Le formateur précise que cela veut dire un système distribué ou dans le cloud : une base NoSQL locale n'a pas été acceptée. Le 06/11/2026, il a validé **GBIF traité avec Spark SQL** comme source big data du projet (voir le cadrage).

GBIF est la source la plus riche pour l'historique 2015-2025 : elle agrège iNaturalist, des programmes de suivi scientifique, des données de musées, etc. Elle publie chaque mois un **instantané complet** de ses occurrences en Parquet, dans un bucket S3 public. Vérifications faites le 04/12/2026 :

- bucket `gbif-open-data-eu-central-1`, lisible **sans compte AWS** ;
- un dossier par mois (`occurrence/2026-11-01/`, `occurrence/2026-12-01/`…) ;
- l'instantané de novembre fait **253 Go**, répartis en **10 346 fichiers** d'environ 40 Mo ;
- les fichiers ne sont **pas partitionnés par pays** : pour trouver les oiseaux de Gironde, il faut parcourir tout l'instantané.

Ce qu'on en garde est minuscule à côté : les oiseaux de Gironde. Toutes les autres sources tiennent sans peine dans PostgreSQL (13 210 observations iNaturalist, 497 enregistrements xeno-canto ; voir la [topographie des données](../topographie-des-donnees.md)).

**Contraintes :**

- budget de 0 €, et le formateur ne fournit **aucun crédit cloud** ;
- Python 3.14 et un poste de 32 Go de RAM, sous WSL ;
- le formateur a cité **Spark SQL**, et C9 demande des requêtes SQL d'extraction ;
- le résultat doit rejoindre la base PostgreSQL du projet.

## Options étudiées

| Option | Avantages | Inconvénients |
| --- | --- | --- |
| **Spark SQL en local** (PySpark, mode `local[*]`), lecture directe du bucket | Vrai moteur distribué : le même code tourne sur un cluster. Lecture du Parquet par colonnes, filtres en SQL. Gratuit. PySpark 4.3.0 prend en charge Python 3.14 (vérifié sur PyPI). Validé par le formateur. | Il faut installer Java et le connecteur S3 de Hadoop. Le volume lu sur le réseau à chaque extraction n'est pas encore mesuré. |
| Spark dans le cloud (AWS EMR, Databricks, Azure Synapse) | Proche des données, puissance à la demande | Payant, et aucun crédit n'est fourni. Configuration et compte cloud en plus. |
| DuckDB, lecture directe du bucket | Très simple, très rapide sur une seule machine, SQL natif | Ce n'est pas un système distribué : fragile au regard de la définition du « big data » donnée par le formateur. |
| Téléchargement filtré par l'API de GBIF (export à la demande) | Petit fichier déjà filtré, avec un DOI à citer | Revient à une source « fichier » : ne couvre pas le big data. Il faut un compte et attendre la préparation de l'export. |
| Recherche via l'API REST de GBIF | Aucune installation | Résultats limités par requête, et c'est encore une source « API » : ne couvre pas le big data |

## Décision

On extrait GBIF avec **Spark SQL, en local** (mode `local[*]`), **en lisant directement le bucket S3 public**, sans compte et sans le télécharger en entier.

1. **Lecture :** Spark ouvre l'instantané le plus récent (`s3a://gbif-open-data-eu-central-1/occurrence/<date>/occurrence.parquet/`) avec un accès anonyme. Il ne lit que les colonnes utiles : espèce, date, coordonnées, pays, région, classe, licence et jeu de données d'origine.
2. **Filtrage en Spark SQL :** classe *Aves*, pays FR, coordonnées dans le rectangle de la Gironde, années 2015 et suivantes, licences réutilisables. On écarte aussi le jeu de données iNaturalist, déjà collecté en direct, pour éviter les doublons.
3. **Écriture :** l'extrait est écrit en Parquet local (quelques Mo), puis chargé dans `brut.gbif_occurrences`, avec les mêmes règles de protection que les autres sources (P1 et P2 de la [procédure de tri](../rgpd/procedure-de-tri.md)).
4. **Rythme :** une extraction par trimestre, à partir du dernier instantané mensuel. Les tendances sur 10 ans n'ont pas besoin de plus.
5. **Mise au point :** d'abord sur une poignée de fichiers, pour mesurer le volume lu et le temps passé, puis sur l'instantané complet.

Les requêtes Spark SQL sont versionnées dans `sql/spark/`. Elles serviront aussi de preuve pour C9 (requêtes d'extraction).

## Conséquences

- ✅ Le cinquième type de source de C8 est couvert, avec l'outil validé par le formateur.
- ✅ Le même code passerait tel quel sur un cluster ou dans le cloud : seule la configuration de la session Spark change. C'est un argument pour l'oral.
- ✅ Spark ne sert que là où le volume le justifie. Le reste du projet reste sur PostgreSQL, plus simple à exploiter.
- ⚠️ **Nouvelles dépendances :** Java 21 sous WSL, `pyspark` 4.3, et les bibliothèques `hadoop-aws` et le SDK AWS, à aligner sur la version de Hadoop embarquée dans Spark.
- ⚠️ **Volume réseau inconnu.** Les fichiers ne sont pas triés par pays, donc Spark doit lire les colonnes filtrées de tous les fichiers. On mesure d'abord sur un échantillon. Si c'est trop long, on traite les fichiers par lots, ou on garde l'extraction en tâche manuelle trimestrielle.
- ⚠️ **Mémoire :** il faut laisser de la marge à Spark (par exemple 8 Go au driver). Il vaut mieux arrêter Airflow pendant l'extraction.
- ⚠️ **Licences et citation :** chaque occurrence garde sa licence. L'instantané doit être cité avec le DOI de son fichier `citation.txt`, à reporter dans la documentation et dans le registre.
- 🔜 L'orchestration par Airflow viendra une fois l'extraction stabilisée. L'image Airflow n'a pas Java : il faudra un conteneur Spark dédié, ou lancer la tâche hors d'Airflow.
- 🔜 La fiche de GBIF est à ajouter au [registre des traitements](../rgpd/registre-des-traitements.md) avant la mise en production (procédure P10).
