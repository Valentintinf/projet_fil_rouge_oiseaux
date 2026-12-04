# Procédure de tri des données personnelles

> Version 0.1 du 04/12/2026 (ticket DE-37). Cette procédure dit quels traitements de conformité sont appliqués aux données personnelles, s'ils sont automatisés ou manuels, et à quelle fréquence. Elle complète le [registre des traitements](registre-des-traitements.md) : les codes T1 à T4 renvoient à ses fiches.

## Vue d'ensemble

| N° | Traitement de conformité | Traitements concernés | Automatisé ? | Fréquence | Statut |
| --- | --- | --- | --- | --- | --- |
| P1 | Minimisation et pseudonymisation à la collecte | T1, T2 | Oui | À chaque collecte (tous les jours) | ✅ En place |
| P2 | Filtre des licences | T1, T2 | Oui | À chaque collecte (tous les jours) | ✅ En place |
| P3 | Réconciliation avec les sources (suppressions et changements de licence) | T1, T2 | Oui | Tous les mois | 🛠️ À implémenter |
| P4 | Liste d'exclusion | T1, T2 | Oui | À chaque collecte | 🛠️ À implémenter |
| P5 | Traitement d'une demande d'effacement ou d'opposition | T1, T2 | Non | À la demande, réponse en moins d'un mois | 📄 Procédure rédigée |
| P6 | Contrôle qu'aucune donnée personnelle directe n'est entrée dans la base | T1, T2 | Semi (requête, puis lecture humaine) | Tous les mois, et avant chaque nouvelle source | 🛠️ Requête à écrire |
| P7 | Purge des journaux | T3 | Oui | Toutes les semaines | 🛠️ À implémenter |
| P8 | Revue des comptes d'accès | T3 | Non | Tous les trimestres | 📄 Procédure rédigée |
| P9 | Suppression des enregistrements d'entretien | T4 | Non | Après chaque entretien | 📄 Procédure rédigée |
| P10 | Revue du registre | Tous | Non | À chaque nouvelle source, et tous les trimestres | 📄 Procédure rédigée |

---

## P1 – Minimisation et pseudonymisation à la collecte

- **Quoi :** la fonction `transformer` de chaque collecte ne garde que les champs listés dans le registre. Le nom de l'observateur ou de l'enregistreur, le lieu-dit, les commentaires et les photos ne sont jamais écrits en base. Les coordonnées sont arrondies à 3 décimales, soit environ 100 m.
- **Comment :** automatiquement, dans `src/oiseaux/ingestion/inaturalist.py` et `src/oiseaux/ingestion/xeno_canto.py`.
- **Preuve :** les tests `test_transformer_ne_garde_aucune_donnee_personnelle` de `tests/test_inaturalist.py` et de `tests/test_xeno_canto.py` vérifient qu'aucune donnée personnelle ne passe. D'autres tests vérifient que les coordonnées sont arrondies. Ils tournent dans la CI à chaque push.

## P2 – Filtre des licences

- **Quoi :**
  - iNaturalist : on ne collecte que les observations sous CC0, CC BY, CC BY-SA, CC BY-NC ou CC BY-NC-SA ;
  - xeno-canto : on écarte les enregistrements sans licence ou sous licence « pas de modification » (ND).
- **Comment :** automatiquement, par le paramètre de licence de l'appel iNaturalist et par la fonction `est_reutilisable` de chaque collecte.
- **Preuve :** tests `test_est_reutilisable_selon_la_licence` (iNaturalist) et `test_licences` (xeno-canto) ; le journal de chaque collecte xeno-canto indique le nombre d'enregistrements écartés pour licence.

## P3 – Réconciliation mensuelle avec les sources

- **Pourquoi :** la collecte incrémentale ajoute et met à jour des lignes, mais ne voit pas ce qui a disparu à la source. Une observation supprimée par son auteur, ou passée sous une licence fermée, resterait sinon en base.
- **Quoi :** une fois par mois, on redemande à chaque source les identifiants déjà en base, par lots :
  - iNaturalist : paramètre `id` de l'API publique, 200 identifiants par appel ;
  - xeno-canto : collecte complète avec `--complet`.

  Les lignes absentes de la réponse, ou dont la licence n'est plus acceptée, sont supprimées.
- **Comment :** automatiquement, par un DAG Airflow mensuel `reconciliation_sources`, à créer. Le nombre de lignes supprimées est écrit dans le journal de la tâche.
- **Statut :** 🛠️ à implémenter. L'API iNaturalist des observations supprimées (`/observations/deleted`) demande une authentification (réponse 401, vérifié le 04/12/2026) : d'où ce choix d'interroger les identifiants.

## P4 – Liste d'exclusion

- **Quoi :** une table `ref.exclusions` contient la source et l'identifiant de chaque ligne à ne jamais recollecter (après une demande d'effacement ou d'opposition, voir P5).
- **Comment :** automatiquement, chaque collecte ignore les identifiants de cette liste avant le chargement.
- **Statut :** 🛠️ à implémenter, avec un test.

## P5 – Demande d'effacement ou d'opposition

Délai de réponse : **un mois au plus** (article 12.3 du RGPD).

1. Le DPO reçoit la demande et la transmet au data engineer, avec le lien ou l'identifiant de l'observation concernée.
2. Si la personne ne donne pas de lien, on lui explique que le projet ne stocke aucun nom et ne peut pas la retrouver seule. On l'invite à indiquer ses observations, ou à les supprimer sur la plateforme d'origine.
3. Le data engineer supprime les lignes de la base, puis ajoute leurs identifiants à la liste d'exclusion (P4).
4. Il vérifie qu'aucune trace ne reste dans les tables dérivées : vues, entrepôt, exports.
5. Le DPO répond à la personne, et la demande est notée dans le suivi des demandes (date, nature, date de réponse, sans copie des données).

## P6 – Contrôle mensuel des données personnelles

- **Quoi :** une requête de contrôle liste les colonnes de chaque table du schéma `brut`, et cherche dans les champs texte des motifs qui ne devraient pas s'y trouver : adresse e-mail, numéro de téléphone, mots comme « rue », « chemin » ou « jardin ». Un humain lit le résultat.
- **Quand :** tous les mois, et obligatoirement avant de mettre en production une nouvelle source.
- **Statut :** 🛠️ requête à écrire dans `sql/controles/`.

## P7 – Purge des journaux

- **Quoi :** les journaux d'Airflow (exécutions, tâches, connexions) sont gardés 30 jours au plus.
- **Comment :** automatiquement, par un DAG hebdomadaire qui lance `airflow db clean --clean-before-timestamp <aujourd'hui moins 30 jours>` et supprime les fichiers de journaux plus anciens.
- **Statut :** 🛠️ à implémenter.

## P8 – Revue trimestrielle des comptes

1. L'administrateur liste les comptes Airflow, ceux de la base et, plus tard, les jetons de l'API.
2. Il supprime les comptes des personnes qui n'en ont plus besoin, et vérifie qu'aucun compte n'est partagé.
3. Il note la date de la revue et le nombre de comptes supprimés.

## P9 – Enregistrements d'entretien

1. L'enregistrement n'a lieu qu'avec l'accord de la personne, demandé au début de l'entretien.
2. Le compte rendu est rédigé sans nom, avec seulement le rôle, puis envoyé à la personne pour validation.
3. L'enregistrement est supprimé dès la validation, au plus tard 7 jours après l'entretien. La date de suppression est notée dans le compte rendu.

## P10 – Revue du registre

- À chaque nouvelle source : on remplit sa fiche dans le registre, on applique P1, P2 et P6, puis on la met en production.
- Tous les trimestres : on relit le registre et cette procédure, et on met à jour leur historique.

## Historique

| Date | Version | Changement |
| --- | --- | --- |
| 04/12/2026 | 0.1 | Création : P1 à P10 |
