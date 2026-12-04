"""Chargement des référentiels d'espèces : TAXREF et la liste rouge des oiseaux de France.

Ticket Jira : DE-33. C'est la source « fichier » de la compétence C8.

Sources (MNHN et PatriNat, Licence Ouverte Etalab : la source doit être citée) :
- TAXREF, le référentiel taxonomique national. L'archive ZIP (58 Mo) contient un fichier
  texte tabulé (``TAXREFv18.txt``, 709 000 noms). On garde les oiseaux (classe Aves), soit
  6 451 noms, synonymes compris. Chaque nom renvoie à son nom de référence (CD_REF).
- BDC Statuts, la base de connaissances des statuts des espèces. L'archive ZIP (31 Mo)
  contient un fichier CSV (``bdc_18_01.csv``, 329 Mo). On garde la liste rouge nationale des
  oiseaux de France métropolitaine : un statut par espèce et par saison (nicheur, hivernant,
  de passage).

Choix de conception :
- Les archives sont téléchargées dans un dossier temporaire, supprimé à la fin. Le fichier
  utile est lu directement dans l'archive, sans rien extraire sur le disque.
- Rechargement complet des deux tables, dans une seule transaction : en cas d'erreur, la
  version précédente des référentiels reste en place.
- Si une colonne attendue disparaît d'une version à l'autre, le chargement s'arrête avec un
  message clair, plutôt que de charger des données fausses.
- Aucune donnée personnelle : ce sont des référentiels sur les espèces.

Lancement : ``python -m oiseaux.ingestion.referentiels_especes --help``
"""

import argparse
import csv
import html
import io
import logging
import re
import tempfile
import time
import zipfile
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import psycopg
import requests
from psycopg import sql

from oiseaux.base_de_donnees import connecter, executer_script

# TAXREF v18, publiée le 09/01/2025. L'adresse change à chaque version : à mettre à jour
# chaque année, depuis la page « Référentiels et bases de données » de l'INPN.
URL_TAXREF = "https://taxref.mnhn.fr/api/sources/454260/download"
# L'API de TAXREF refuse les requêtes sans cet en-tête (erreur 406 « Not Acceptable »).
ACCEPT_TAXREF = "application/hal+json;version=1"
# Toujours la dernière version de la BDC Statuts.
URL_BDC_STATUTS = "https://assets.patrinat.fr/files/referentiel/BDC.zip"

TAILLE_MAX_OCTETS = 500 * 1024**2
TAILLE_MORCEAU_OCTETS = 1024**2
TENTATIVES_MAX = 3
CODES_A_REESSAYER = (429, 500, 502, 503, 504)
USER_AGENT = (
    "oiseaux-gironde/0.1 (projet pedagogique; "
    "+https://github.com/Valentintinf/projet_fil_rouge_oiseaux)"
)

# Fichiers lus dans les archives. Le numéro de version fait partie du nom.
FICHIER_TAXREF = re.compile(r"(?:^|/)TAXREFv(\d+)\.txt$")
FICHIER_BDC = re.compile(r"(?:^|/)bdc_(\d+)_\d+\.csv$", re.IGNORECASE)

CLASSE_OISEAUX = "Aves"
LISTE_ROUGE_NATIONALE = "LRN"
FRANCE_METROPOLITAINE = "TERFXFR"
# Saison, en fin de la remarque RQ_STATUT : « pr. A2b - Nicheur », « b - Visiteur »...
SAISONS = {"Nicheur": "nicheur", "Hivernant": "hivernant", "Visiteur": "de passage"}

COLONNES_TAXREF = (
    "CLASSE", "ORDRE", "FAMILLE", "CD_NOM", "CD_SUP", "CD_REF", "RANG", "LB_NOM", "LB_AUTEUR",
    "NOM_VALIDE", "NOM_VERN", "NOM_VERN_ENG", "HABITAT", "FR", "URL_INPN",
)  # fmt: skip
COLONNES_BDC = (
    "CD_NOM", "CD_REF", "CD_TYPE_STATUT", "CODE_STATUT", "LABEL_STATUT", "RQ_STATUT", "CD_SIG",
    "CD_DOC", "LB_NOM", "CLASSE", "LB_ADM_TR", "FULL_CITATION", "DOC_URL",
)  # fmt: skip

REQUETE_TAXREF = """
INSERT INTO ref.taxref (
    cd_nom, cd_ref, cd_sup, rang, nom_scientifique, auteur, nom_valide, nom_francais,
    nom_anglais, ordre, famille, statut_france, habitat, url_inpn, version_taxref
) VALUES (
    %(cd_nom)s, %(cd_ref)s, %(cd_sup)s, %(rang)s, %(nom_scientifique)s, %(auteur)s,
    %(nom_valide)s, %(nom_francais)s, %(nom_anglais)s, %(ordre)s, %(famille)s,
    %(statut_france)s, %(habitat)s, %(url_inpn)s, %(version_taxref)s
)
"""

REQUETE_LISTE_ROUGE = """
INSERT INTO ref.liste_rouge (
    cd_ref, cd_nom, nom_scientifique, saison, categorie, libelle_categorie, criteres,
    annee_liste, territoire, cd_doc, citation, url_document, version_bdc
) VALUES (
    %(cd_ref)s, %(cd_nom)s, %(nom_scientifique)s, %(saison)s, %(categorie)s,
    %(libelle_categorie)s, %(criteres)s, %(annee_liste)s, %(territoire)s, %(cd_doc)s,
    %(citation)s, %(url_document)s, %(version_bdc)s
)
"""

journal = logging.getLogger(__name__)

Ligne = dict[str, Any]
Attente = Callable[[float], None]


class TelechargementError(RuntimeError):
    """Le fichier n'a pas pu être téléchargé, ou ce n'est pas une archive ZIP valide."""


class FormatInattenduError(ValueError):
    """Le contenu de l'archive ne correspond pas au format attendu."""


# --- téléchargement -------------------------------------------------------------------


def telecharger(
    session: requests.Session,
    url: str,
    destination: Path,
    *,
    accept: str | None = None,
    attendre: Attente = time.sleep,
) -> Path:
    """Télécharge une archive par morceaux, réessaie si besoin, et vérifie que c'est un ZIP."""
    entetes = {"Accept": accept} if accept else {}
    for tentative in range(1, TENTATIVES_MAX + 1):
        delai = 2**tentative
        try:
            with session.get(url, headers=entetes, stream=True, timeout=(30, 300)) as reponse:
                if reponse.status_code in CODES_A_REESSAYER:
                    journal.warning(
                        "Réponse %s, nouvel essai dans %s s", reponse.status_code, delai
                    )
                    attendre(delai)
                    continue
                if reponse.status_code != 200:
                    raise TelechargementError(f"Erreur {reponse.status_code} sur {url}")
                ecrire_par_morceaux(reponse, destination)
        except requests.ConnectionError, requests.Timeout:
            journal.warning("Erreur réseau, nouvel essai dans %s s", delai)
            attendre(delai)
            continue
        if not zipfile.is_zipfile(destination):
            raise TelechargementError(f"Le fichier reçu de {url} n'est pas une archive ZIP")
        journal.info("Téléchargé : %s (%.1f Mo)", url, destination.stat().st_size / 1024**2)
        return destination
    raise TelechargementError(f"{url} ne répond pas après {TENTATIVES_MAX} tentatives")


def ecrire_par_morceaux(reponse: requests.Response, destination: Path) -> None:
    """Écrit la réponse sur le disque, en s'arrêtant si elle dépasse la taille maximale."""
    taille = 0
    with destination.open("wb") as fichier:
        for morceau in reponse.iter_content(chunk_size=TAILLE_MORCEAU_OCTETS):
            taille += len(morceau)
            if taille > TAILLE_MAX_OCTETS:
                raise TelechargementError(
                    f"Fichier trop gros : plus de {TAILLE_MAX_OCTETS // 1024**2} Mo"
                )
            fichier.write(morceau)


# --- lecture des archives -------------------------------------------------------------


def trouver_fichiers(archive: zipfile.ZipFile, motif: re.Pattern[str]) -> list[tuple[str, str]]:
    """Fichiers de l'archive dont le nom suit le motif, avec leur numéro de version."""
    trouves = sorted(
        (nom, correspondance.group(1))
        for nom in archive.namelist()
        if (correspondance := motif.search(nom))
    )
    if not trouves:
        raise FormatInattenduError(f"Aucun fichier « {motif.pattern} » dans l'archive")
    return trouves


def lire_csv(
    archive: zipfile.ZipFile, nom: str, colonnes: tuple[str, ...], *, separateur: str
) -> Iterator[dict[str, str]]:
    """Lit un fichier CSV de l'archive ligne par ligne, après avoir vérifié ses colonnes."""
    csv.field_size_limit(10**7)  # certaines citations de la BDC sont longues
    with archive.open(nom) as fichier:
        texte = io.TextIOWrapper(fichier, encoding="utf-8", newline="")
        lecteur = csv.DictReader(texte, delimiter=separateur)
        manquantes = [c for c in colonnes if c not in (lecteur.fieldnames or [])]
        if manquantes:
            raise FormatInattenduError(f"Colonnes absentes de {nom} : {', '.join(manquantes)}")
        yield from lecteur


def texte(valeur: str | None) -> str | None:
    """Texte nettoyé ; une valeur vide donne None."""
    valeur = (valeur or "").strip()
    return valeur or None


def entier(valeur: str | None) -> int | None:
    """Entier ; une valeur vide donne None."""
    valeur = (valeur or "").strip()
    return int(valeur) if valeur else None


# --- TAXREF ---------------------------------------------------------------------------


def transformer_taxref(ligne: dict[str, str], version: str) -> Ligne:
    """Garde les colonnes utiles d'un nom TAXREF."""
    return {
        "cd_nom": int(ligne["CD_NOM"]),
        "cd_ref": int(ligne["CD_REF"]),
        "cd_sup": entier(ligne["CD_SUP"]),
        "rang": ligne["RANG"].strip(),
        "nom_scientifique": ligne["LB_NOM"].strip(),
        "auteur": texte(ligne["LB_AUTEUR"]),
        "nom_valide": ligne["NOM_VALIDE"].strip(),
        "nom_francais": texte(ligne["NOM_VERN"]),
        "nom_anglais": texte(ligne["NOM_VERN_ENG"]),
        "ordre": texte(ligne["ORDRE"]),
        "famille": texte(ligne["FAMILLE"]),
        "statut_france": texte(ligne["FR"]),
        "habitat": texte(ligne["HABITAT"]),
        "url_inpn": texte(ligne["URL_INPN"]),
        "version_taxref": version,
    }


def lire_taxref(chemin: Path) -> tuple[str, list[Ligne]]:
    """Renvoie la version de TAXREF et les noms d'oiseaux, synonymes compris."""
    with zipfile.ZipFile(chemin) as archive:
        nom, version = trouver_fichiers(archive, FICHIER_TAXREF)[-1]
        noms = [
            transformer_taxref(ligne, version)
            for ligne in lire_csv(archive, nom, COLONNES_TAXREF, separateur="\t")
            if ligne["CLASSE"] == CLASSE_OISEAUX
        ]
    journal.info("TAXREF v%s : %s noms d'oiseaux lus", version, len(noms))
    return version, noms


# --- liste rouge (BDC Statuts) --------------------------------------------------------


def lire_saison(remarque: str) -> tuple[str, str | None]:
    """Sépare la saison et les critères de la remarque RQ_STATUT.

    « pr. A2b - Nicheur » donne (« nicheur », « pr. A2b ») ; « Hivernant » donne
    (« hivernant », None) ; « b - Visiteur » donne (« de passage », « b »).
    """
    criteres, _, saison = remarque.strip().rpartition(" - ")
    if saison not in SAISONS:
        raise FormatInattenduError(f"Saison illisible dans la remarque « {remarque} »")
    return SAISONS[saison], texte(criteres)


def nettoyer_citation(citation: str) -> str:
    """Retire les balises HTML et les entités de la citation (« &amp; » devient « & »)."""
    return html.unescape(re.sub(r"<[^>]+>", "", citation)).strip()


def annee_de_la_liste(citation: str) -> int:
    """Année de publication de la liste, la première année citée dans la référence."""
    trouvee = re.search(r"\b(?:19|20)\d{2}\b", citation)
    if not trouvee:
        raise FormatInattenduError(f"Année introuvable dans la citation « {citation[:80]} »")
    return int(trouvee.group())


def est_liste_rouge_oiseaux_metropole(ligne: dict[str, str]) -> bool:
    """Liste rouge nationale, oiseaux, France métropolitaine."""
    return (
        ligne["CLASSE"] == CLASSE_OISEAUX
        and ligne["CD_TYPE_STATUT"] == LISTE_ROUGE_NATIONALE
        and ligne["CD_SIG"] == FRANCE_METROPOLITAINE
    )


def transformer_statut(ligne: dict[str, str], version: str) -> Ligne:
    """Garde les colonnes utiles d'un statut de liste rouge."""
    saison, criteres = lire_saison(ligne["RQ_STATUT"])
    citation = nettoyer_citation(ligne["FULL_CITATION"])
    return {
        "cd_ref": int(ligne["CD_REF"]),
        "cd_nom": int(ligne["CD_NOM"]),
        "nom_scientifique": ligne["LB_NOM"].strip(),
        "saison": saison,
        "categorie": ligne["CODE_STATUT"].strip(),
        "libelle_categorie": ligne["LABEL_STATUT"].strip(),
        "criteres": criteres,
        "annee_liste": annee_de_la_liste(citation),
        "territoire": ligne["LB_ADM_TR"].strip(),
        "cd_doc": int(ligne["CD_DOC"]),
        "citation": citation,
        "url_document": texte(ligne["DOC_URL"]),
        "version_bdc": version,
    }


def garder_le_plus_recent(statuts: list[Ligne]) -> list[Ligne]:
    """Un seul statut par espèce et par saison : celui de la liste la plus récente."""
    retenus: dict[tuple[int, str], Ligne] = {}
    for statut in statuts:
        cle = (statut["cd_ref"], statut["saison"])
        if cle not in retenus or statut["annee_liste"] > retenus[cle]["annee_liste"]:
            retenus[cle] = statut
    remplaces = len(statuts) - len(retenus)
    if remplaces:
        journal.info("%s statuts remplacés par ceux d'une liste plus récente", remplaces)
    return list(retenus.values())


def lire_liste_rouge(chemin: Path) -> tuple[str, list[Ligne]]:
    """Renvoie la version de la BDC et la liste rouge des oiseaux de métropole."""
    statuts = []
    with zipfile.ZipFile(chemin) as archive:
        fichiers = trouver_fichiers(archive, FICHIER_BDC)
        version = fichiers[-1][1]
        for nom, _ in fichiers:
            statuts += [
                transformer_statut(ligne, version)
                for ligne in lire_csv(archive, nom, COLONNES_BDC, separateur=",")
                if est_liste_rouge_oiseaux_metropole(ligne)
            ]
    statuts = garder_le_plus_recent(statuts)
    journal.info("BDC Statuts v%s : %s statuts de liste rouge lus", version, len(statuts))
    return version, statuts


# --- chargement en base ---------------------------------------------------------------


def preparer_base(connexion: psycopg.Connection) -> None:
    """Crée les tables des référentiels si elles n'existent pas."""
    executer_script(connexion, "ref/taxref.sql")
    executer_script(connexion, "ref/liste_rouge.sql")


def remplacer(connexion: psycopg.Connection, table: str, requete: str, lignes: list[Ligne]) -> int:
    """Vide la table puis la recharge. Le commit est fait par l'appelant."""
    schema, nom = table.split(".")
    with connexion.cursor() as curseur:
        curseur.execute(sql.SQL("DELETE FROM {}").format(sql.Identifier(schema, nom)))
        curseur.executemany(requete, lignes)
    return len(lignes)


def remplacer_taxref(connexion: psycopg.Connection, noms: list[Ligne]) -> int:
    return remplacer(connexion, "ref.taxref", REQUETE_TAXREF, noms)


def remplacer_liste_rouge(connexion: psycopg.Connection, statuts: list[Ligne]) -> int:
    return remplacer(connexion, "ref.liste_rouge", REQUETE_LISTE_ROUGE, statuts)


def compter_statuts_sans_nom(connexion: psycopg.Connection) -> int:
    """Statuts dont le nom de référence est absent de TAXREF (contrôle de cohérence)."""
    ligne = connexion.execute(
        "SELECT count(*) FROM ref.liste_rouge AS lr "
        "WHERE NOT EXISTS (SELECT 1 FROM ref.taxref AS t WHERE t.cd_nom = lr.cd_ref)"
    ).fetchone()
    return ligne[0] if ligne else 0


def executer(
    *, archive_taxref: Path | None = None, archive_bdc: Path | None = None
) -> dict[str, int]:
    """Télécharge (sauf archive locale fournie), lit et charge les deux référentiels."""
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT

    with tempfile.TemporaryDirectory(prefix="referentiels_") as dossier:
        if archive_taxref is None:
            archive_taxref = telecharger(
                session, URL_TAXREF, Path(dossier) / "taxref.zip", accept=ACCEPT_TAXREF
            )
        if archive_bdc is None:
            archive_bdc = telecharger(session, URL_BDC_STATUTS, Path(dossier) / "bdc.zip")
        version_taxref, noms = lire_taxref(archive_taxref)
        version_bdc, statuts = lire_liste_rouge(archive_bdc)

    with connecter() as connexion:
        preparer_base(connexion)
        totaux = {
            "taxref": remplacer_taxref(connexion, noms),
            "liste_rouge": remplacer_liste_rouge(connexion, statuts),
        }
        sans_nom = compter_statuts_sans_nom(connexion)
        connexion.commit()

    journal.info(
        "Terminé : TAXREF v%s, %s noms ; BDC v%s, %s statuts de liste rouge",
        version_taxref, totaux["taxref"], version_bdc, totaux["liste_rouge"],
    )  # fmt: skip
    if sans_nom:
        journal.warning("%s statuts de liste rouge sans nom correspondant dans TAXREF", sans_nom)
    return totaux


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--archive-taxref", type=Path, help="archive TAXREF déjà téléchargée (au lieu de l'URL)"
    )
    parser.add_argument(
        "--archive-bdc", type=Path, help="archive BDC Statuts déjà téléchargée (au lieu de l'URL)"
    )
    arguments = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    executer(archive_taxref=arguments.archive_taxref, archive_bdc=arguments.archive_bdc)


if __name__ == "__main__":
    main()
