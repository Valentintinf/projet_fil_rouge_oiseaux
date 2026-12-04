-- Référentiel : TAXREF, les noms des oiseaux de France (MNHN, Licence Ouverte Etalab).
-- Une ligne par nom, synonymes compris. Chaque nom renvoie à son nom de référence (cd_ref) :
-- c'est cd_ref qui sert à rapprocher les noms d'espèces des différentes sources.
-- La table est rechargée entièrement à chaque nouvelle version de TAXREF (DE-33).
CREATE SCHEMA IF NOT EXISTS ref;

CREATE TABLE IF NOT EXISTS ref.taxref (
    cd_nom INTEGER PRIMARY KEY,
    cd_ref INTEGER NOT NULL,
    cd_sup INTEGER,
    rang TEXT NOT NULL,
    nom_scientifique TEXT NOT NULL,
    auteur TEXT,
    nom_valide TEXT NOT NULL,
    nom_francais TEXT,
    nom_anglais TEXT,
    ordre TEXT,
    famille TEXT,
    -- Statut en France métropolitaine (P : présent, B : occasionnel, I : introduit,
    -- A : absent... voir statuts_note.csv dans l'archive TAXREF)
    statut_france TEXT,
    -- Habitat (1 : marin, 2 : eau douce, 3 : terrestre... voir habitats_note.csv)
    habitat TEXT,
    url_inpn TEXT,
    version_taxref TEXT NOT NULL,
    charge_le TIMESTAMPTZ NOT NULL DEFAULT now(),
    nom_de_reference BOOLEAN GENERATED ALWAYS AS (cd_nom = cd_ref) STORED
);

CREATE INDEX IF NOT EXISTS idx_taxref_cd_ref
ON ref.taxref (cd_ref);

-- Recherche d'un nom scientifique sans tenir compte des majuscules
CREATE INDEX IF NOT EXISTS idx_taxref_nom_scientifique
ON ref.taxref (lower(nom_scientifique));
