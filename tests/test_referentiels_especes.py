"""Tests du chargement des référentiels TAXREF et liste rouge (DE-33).

Les tests unitaires construisent de petites archives ZIP au même format que les vraies
(colonnes et séparateurs relevés sur TAXREF v18 et la BDC Statuts v18) : aucun
téléchargement. Les tests d'intégration utilisent la base de test (voir conftest.py).
"""

import csv
import io
import zipfile
from pathlib import Path
from typing import Any

import psycopg
import pytest

from oiseaux.ingestion import referentiels_especes as ref

COLONNES_TAXREF = [
    "REGNE", "PHYLUM", "CLASSE", "ORDRE", "FAMILLE", "SOUS_FAMILLE", "TRIBU", "GROUP1_INPN",
    "GROUP2_INPN", "GROUP3_INPN", "CD_NOM", "CD_TAXSUP", "CD_SUP", "CD_REF", "CD_BA", "RANG",
    "LB_NOM", "LB_AUTEUR", "NOMENCLATURAL_COMMENT", "NOM_COMPLET", "NOM_COMPLET_HTML",
    "NOM_VALIDE", "NOM_VERN", "NOM_VERN_ENG", "HABITAT", "FR", "GF", "MAR", "GUA", "SM", "SB",
    "SPM", "MAY", "EPA", "REU", "SA", "TA", "TAAF", "PF", "NC", "WF", "CLI", "URL", "URL_INPN",
]  # fmt: skip

COLONNES_BDC = [
    "CD_NOM", "CD_REF", "CD_SUP", "CD_TYPE_STATUT", "LB_TYPE_STATUT", "REGROUPEMENT_TYPE",
    "CODE_STATUT", "LABEL_STATUT", "RQ_STATUT", "CD_SIG", "CD_DOC", "LB_NOM", "LB_AUTEUR",
    "NOM_COMPLET_HTML", "NOM_VALIDE_HTML", "REGNE", "PHYLUM", "CLASSE", "ORDRE", "FAMILLE",
    "GROUP1_INPN", "GROUP2_INPN", "LB_ADM_TR", "NIVEAU_ADMIN", "CD_ISO3166_1", "CD_ISO3166_2",
    "FULL_CITATION", "DOC_URL", "THEMATIQUE", "TYPE_VALUE",
]  # fmt: skip

CITATION_2016 = (
    "UICN Comité français, MNHN, LPO, SEOF &amp; ONCFS. 2016. <em>La Liste rouge des espèces "
    "menacées en France - Chapitre Oiseaux de France métropolitaine.</em> 31 pp."
)
CITATION_2011 = (
    "UICN Comité français, MNHN, LPO, SEOF &amp; ONCFS. 2011. <em>La Liste rouge des espèces "
    "menacées en France - Chapitre Oiseaux de France métropolitaine.</em> Paris, France. 27 pp."
)


def nom_taxref(**valeurs: str) -> dict[str, str]:
    """Un nom TAXREF : l'autour des palombes, sauf valeurs données."""
    ligne = dict.fromkeys(COLONNES_TAXREF, "")
    ligne.update(
        REGNE="Animalia", PHYLUM="Chordata", CLASSE="Aves", ORDRE="Accipitriformes",
        FAMILLE="Accipitridae", CD_NOM="2891", CD_SUP="188728", CD_REF="2891", RANG="ES",
        LB_NOM="Accipiter gentilis", LB_AUTEUR="(Linnaeus, 1758)",
        NOM_VALIDE="Accipiter gentilis (Linnaeus, 1758)", NOM_VERN="Autour des palombes",
        NOM_VERN_ENG="Northern Goshawk", HABITAT="3", FR="P",
        URL_INPN="https://inpn.mnhn.fr/espece/cd_nom/2891",
    )  # fmt: skip
    ligne.update(valeurs)
    return ligne


def statut_bdc(**valeurs: str) -> dict[str, str]:
    """Un statut de la BDC : le grand cormoran... nicheur, liste 2016, sauf valeurs données."""
    ligne = dict.fromkeys(COLONNES_BDC, "")
    ligne.update(
        CD_NOM="2440", CD_REF="2440", CD_TYPE_STATUT="LRN",
        LB_TYPE_STATUT="Liste rouge nationale", REGROUPEMENT_TYPE="Liste rouge",
        CODE_STATUT="LC", LABEL_STATUT="Préoccupation mineure", RQ_STATUT="Nicheur",
        CD_SIG="TERFXFR", CD_DOC="165208", LB_NOM="Phalacrocorax carbo", CLASSE="Aves",
        LB_ADM_TR="France métropolitaine", NIVEAU_ADMIN="Territoire",
        FULL_CITATION=CITATION_2016, DOC_URL="https://inpn.mnhn.fr/docs-web/docs/download/165208",
        THEMATIQUE="STATUTS", TYPE_VALUE="VALUE",
    )  # fmt: skip
    ligne.update(valeurs)
    return ligne


def ecrire_csv(lignes: list[dict[str, str]], colonnes: list[str], separateur: str) -> str:
    sortie = io.StringIO()
    ecrivain = csv.DictWriter(
        sortie, fieldnames=colonnes, delimiter=separateur, quoting=csv.QUOTE_ALL
    )
    ecrivain.writeheader()
    ecrivain.writerows(lignes)
    return sortie.getvalue()


def archive_taxref(dossier: Path, lignes: list[dict[str, str]], version: str = "18") -> Path:
    chemin = dossier / "taxref.zip"
    with zipfile.ZipFile(chemin, "w") as archive:
        archive.writestr(f"TAXREFv{version}.txt", ecrire_csv(lignes, COLONNES_TAXREF, "\t"))
        archive.writestr("statuts_note.csv", "ORDRE;STATUT;DESCRIPTION\n")
    return chemin


def archive_bdc(dossier: Path, lignes: list[dict[str, str]], version: str = "18") -> Path:
    chemin = dossier / "bdc.zip"
    with zipfile.ZipFile(chemin, "w") as archive:
        nom = f"BDC_{version}/bdc_{version}_01.csv"
        archive.writestr(nom, ecrire_csv(lignes, COLONNES_BDC, ","))
    return chemin


# --- TAXREF ---------------------------------------------------------------------------


def test_lire_taxref_garde_les_oiseaux_et_leurs_synonymes(tmp_path: Path) -> None:
    lignes = [
        nom_taxref(),
        nom_taxref(CD_NOM="2892", LB_NOM="Astur gentilis", NOM_VERN="", NOM_VERN_ENG=""),
        nom_taxref(CLASSE="Mammalia", CD_NOM="60015", CD_REF="60015", LB_NOM="Lutra lutra"),
    ]

    version, noms = ref.lire_taxref(archive_taxref(tmp_path, lignes))

    assert version == "18"
    assert [n["cd_nom"] for n in noms] == [2891, 2892]
    synonyme = noms[1]
    assert (synonyme["cd_ref"], synonyme["nom_scientifique"]) == (2891, "Astur gentilis")
    assert synonyme["nom_francais"] is None  # valeur vide


def test_transformer_taxref_types_et_colonnes() -> None:
    nom = ref.transformer_taxref(nom_taxref(CD_SUP=""), "18")

    assert nom == {
        "cd_nom": 2891,
        "cd_ref": 2891,
        "cd_sup": None,
        "rang": "ES",
        "nom_scientifique": "Accipiter gentilis",
        "auteur": "(Linnaeus, 1758)",
        "nom_valide": "Accipiter gentilis (Linnaeus, 1758)",
        "nom_francais": "Autour des palombes",
        "nom_anglais": "Northern Goshawk",
        "ordre": "Accipitriformes",
        "famille": "Accipitridae",
        "statut_france": "P",
        "habitat": "3",
        "url_inpn": "https://inpn.mnhn.fr/espece/cd_nom/2891",
        "version_taxref": "18",
    }


def test_lire_taxref_prend_la_version_dans_le_nom_du_fichier(tmp_path: Path) -> None:
    version, _ = ref.lire_taxref(archive_taxref(tmp_path, [nom_taxref()], version="19"))

    assert version == "19"


def test_lire_taxref_signale_une_colonne_disparue(tmp_path: Path) -> None:
    chemin = tmp_path / "taxref.zip"
    colonnes = [c for c in COLONNES_TAXREF if c != "CD_REF"]
    ligne = {c: v for c, v in nom_taxref().items() if c != "CD_REF"}
    with zipfile.ZipFile(chemin, "w") as archive:
        archive.writestr("TAXREFv18.txt", ecrire_csv([ligne], colonnes, "\t"))

    with pytest.raises(ref.FormatInattenduError, match="CD_REF"):
        ref.lire_taxref(chemin)


def test_lire_taxref_signale_une_archive_sans_fichier_taxref(tmp_path: Path) -> None:
    chemin = tmp_path / "autre.zip"
    with zipfile.ZipFile(chemin, "w") as archive:
        archive.writestr("lisez-moi.txt", "rien")

    with pytest.raises(ref.FormatInattenduError, match="TAXREF"):
        ref.lire_taxref(chemin)


# --- liste rouge ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("remarque", "saison", "criteres"),
    [
        ("Nicheur", "nicheur", None),
        ("pr. A2b - Nicheur", "nicheur", "pr. A2b"),
        ("Hivernant", "hivernant", None),
        ("c - Hivernant", "hivernant", "c"),
        ("b - Visiteur", "de passage", "b"),
    ],
)
def test_lire_saison(remarque: str, saison: str, criteres: str | None) -> None:
    assert ref.lire_saison(remarque) == (saison, criteres)


@pytest.mark.parametrize("remarque", ["", "A2b", "Visiteur occasionnel"])
def test_lire_saison_refuse_une_remarque_illisible(remarque: str) -> None:
    with pytest.raises(ref.FormatInattenduError, match="Saison"):
        ref.lire_saison(remarque)


def test_nettoyer_citation_retire_le_html() -> None:
    assert ref.nettoyer_citation(CITATION_2016) == (
        "UICN Comité français, MNHN, LPO, SEOF & ONCFS. 2016. La Liste rouge des espèces "
        "menacées en France - Chapitre Oiseaux de France métropolitaine. 31 pp."
    )


def test_annee_de_la_liste() -> None:
    assert ref.annee_de_la_liste(ref.nettoyer_citation(CITATION_2011)) == 2011


def test_lire_liste_rouge_garde_les_oiseaux_de_metropole(tmp_path: Path) -> None:
    lignes = [
        statut_bdc(),  # gardé
        statut_bdc(CODE_STATUT="VU", LABEL_STATUT="Vulnérable", RQ_STATUT="d - Hivernant",
                   CD_DOC="31343", FULL_CITATION=CITATION_2011),  # gardé
        statut_bdc(CD_SIG="TER971", LB_ADM_TR="Guadeloupe"),  # outre-mer
        statut_bdc(CLASSE="Mammalia", CD_NOM="60015", CD_REF="60015"),  # pas un oiseau
        statut_bdc(CD_TYPE_STATUT="LRR", CD_SIG="INSEER75"),  # liste rouge régionale
        statut_bdc(CD_TYPE_STATUT="LRM", CD_SIG="WORLD"),  # liste rouge mondiale
    ]  # fmt: skip

    version, statuts = ref.lire_liste_rouge(archive_bdc(tmp_path, lignes))

    assert version == "18"
    assert [(s["saison"], s["categorie"], s["annee_liste"]) for s in statuts] == [
        ("nicheur", "LC", 2016),
        ("hivernant", "VU", 2011),
    ]
    hivernant = statuts[1]
    assert hivernant["criteres"] == "d"
    assert hivernant["citation"].startswith("UICN Comité français, MNHN, LPO, SEOF & ONCFS. 2011.")


def test_garder_le_plus_recent_par_espece_et_saison() -> None:
    ancien = ref.transformer_statut(statut_bdc(FULL_CITATION=CITATION_2011), "18")
    recent = ref.transformer_statut(statut_bdc(CODE_STATUT="NT", LABEL_STATUT="Quasi"), "18")
    hivernant = ref.transformer_statut(statut_bdc(RQ_STATUT="Hivernant"), "18")

    retenus = ref.garder_le_plus_recent([ancien, recent, hivernant])

    assert sorted((s["saison"], s["annee_liste"], s["categorie"]) for s in retenus) == [
        ("hivernant", 2016, "LC"),
        ("nicheur", 2016, "NT"),
    ]


# --- téléchargement -------------------------------------------------------------------


class FausseReponse:
    def __init__(self, status_code: int, contenu: bytes = b"") -> None:
        self.status_code = status_code
        self.contenu = contenu

    def __enter__(self) -> FausseReponse:
        return self

    def __exit__(self, *_: object) -> None:
        pass

    def iter_content(self, chunk_size: int) -> list[bytes]:
        return [self.contenu[i : i + chunk_size] for i in range(0, len(self.contenu), chunk_size)]


class FausseSession:
    def __init__(self, reponses: list[FausseReponse]) -> None:
        self.reponses = list(reponses)
        self.entetes: list[dict[str, str]] = []

    def get(self, url: str, **options: Any) -> FausseReponse:
        self.entetes.append(options["headers"])
        return self.reponses.pop(0)


def contenu_zip() -> bytes:
    sortie = io.BytesIO()
    with zipfile.ZipFile(sortie, "w") as archive:
        archive.writestr("TAXREFv18.txt", "CD_NOM\n")
    return sortie.getvalue()


def ne_pas_attendre(_secondes: float) -> None:
    pass


def test_telecharger_ecrit_l_archive_et_envoie_l_entete_accept(tmp_path: Path) -> None:
    session = FausseSession([FausseReponse(200, contenu_zip())])

    chemin = ref.telecharger(
        session, "https://exemple.test/a.zip", tmp_path / "a.zip", accept=ref.ACCEPT_TAXREF
    )

    assert zipfile.is_zipfile(chemin)
    assert session.entetes == [{"Accept": "application/hal+json;version=1"}]


def test_telecharger_reessaie_apres_une_erreur_503(tmp_path: Path) -> None:
    session = FausseSession([FausseReponse(503), FausseReponse(200, contenu_zip())])

    ref.telecharger(session, "https://exemple.test/a.zip", tmp_path / "a.zip",
                    attendre=ne_pas_attendre)  # fmt: skip

    assert len(session.entetes) == 2


def test_telecharger_refuse_un_fichier_qui_n_est_pas_un_zip(tmp_path: Path) -> None:
    session = FausseSession([FausseReponse(200, b"<html>Maintenance</html>")])

    with pytest.raises(ref.TelechargementError, match="pas une archive ZIP"):
        ref.telecharger(session, "https://exemple.test/a.zip", tmp_path / "a.zip")


def test_telecharger_s_arrete_si_le_fichier_est_trop_gros(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(ref, "TAILLE_MAX_OCTETS", 10)
    session = FausseSession([FausseReponse(200, contenu_zip())])

    with pytest.raises(ref.TelechargementError, match="trop gros"):
        ref.telecharger(session, "https://exemple.test/a.zip", tmp_path / "a.zip")


def test_telecharger_signale_une_erreur_404(tmp_path: Path) -> None:
    session = FausseSession([FausseReponse(404)])

    with pytest.raises(ref.TelechargementError, match="404"):
        ref.telecharger(session, "https://exemple.test/a.zip", tmp_path / "a.zip")


# --- intégration (PostgreSQL) ---------------------------------------------------------


@pytest.mark.integration
def test_remplacer_taxref_recharge_toute_la_table(connexion: psycopg.Connection) -> None:
    premier = ref.transformer_taxref(nom_taxref(), "17")
    second = ref.transformer_taxref(nom_taxref(CD_NOM="2892", LB_NOM="Astur gentilis"), "17")
    ref.remplacer_taxref(connexion, [premier, second])

    ref.remplacer_taxref(connexion, [{**premier, "version_taxref": "18"}])
    lignes = connexion.execute(
        "SELECT cd_nom, version_taxref, nom_de_reference FROM ref.taxref"
    ).fetchall()

    assert lignes == [(2891, "18", True)]


@pytest.mark.integration
def test_liste_rouge_espece_menacee_et_controle_de_coherence(
    connexion: psycopg.Connection,
) -> None:
    ref.remplacer_taxref(connexion, [ref.transformer_taxref(nom_taxref(), "18")])
    menacee = statut_bdc(CD_NOM="2891", CD_REF="2891", LB_NOM="Accipiter gentilis",
                         CODE_STATUT="VU", LABEL_STATUT="Vulnérable")  # fmt: skip
    absente_de_taxref = statut_bdc()  # cd_ref 2440, absent de ref.taxref
    statuts = [ref.transformer_statut(s, "18") for s in (menacee, absente_de_taxref)]

    ref.remplacer_liste_rouge(connexion, statuts)
    lignes = connexion.execute(
        "SELECT cd_ref, categorie, menacee FROM ref.liste_rouge ORDER BY cd_ref"
    ).fetchall()

    assert lignes == [(2440, "LC", False), (2891, "VU", True)]
    assert ref.compter_statuts_sans_nom(connexion) == 1


@pytest.mark.integration
def test_la_base_refuse_une_categorie_inconnue(connexion: psycopg.Connection) -> None:
    statut = ref.transformer_statut(statut_bdc(CODE_STATUT="XX"), "18")

    with pytest.raises(psycopg.errors.CheckViolation):
        ref.remplacer_liste_rouge(connexion, [statut])
    connexion.rollback()
