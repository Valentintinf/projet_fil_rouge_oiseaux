-- Référentiel : liste rouge nationale des oiseaux de France métropolitaine (UICN France,
-- MNHN, LPO...), extraite de la base de connaissances des statuts (BDC Statuts, PatriNat,
-- Licence Ouverte Etalab). Une ligne par espèce et par saison.
-- Dans la BDC v18, les statuts « nicheur » viennent de la liste de 2016, et les statuts
-- « hivernant » et « de passage » de la liste de 2011 : d'où la colonne annee_liste.
-- La table est rechargée entièrement à chaque nouvelle version de la BDC (DE-33).
CREATE SCHEMA IF NOT EXISTS ref;

CREATE TABLE IF NOT EXISTS ref.liste_rouge (
    -- Nom de référence TAXREF : clé de jointure avec ref.taxref et les observations
    cd_ref INTEGER NOT NULL,
    -- Nom cité par la liste rouge, parfois un synonyme
    cd_nom INTEGER NOT NULL,
    nom_scientifique TEXT NOT NULL,
    saison TEXT NOT NULL CHECK (saison IN ('nicheur', 'hivernant', 'de passage')),
    categorie TEXT NOT NULL CHECK (
        categorie IN ('EX', 'EW', 'RE', 'CR', 'EN', 'VU', 'NT', 'LC', 'DD', 'NA', 'NE')
    ),
    libelle_categorie TEXT NOT NULL,
    -- Critères UICN de la catégorie (« A2b »), ou motif de non-application (lettres a à d)
    criteres TEXT,
    annee_liste SMALLINT NOT NULL,
    territoire TEXT NOT NULL,
    cd_doc INTEGER NOT NULL,
    -- Référence de la liste, à citer (condition de la Licence Ouverte)
    citation TEXT NOT NULL,
    url_document TEXT,
    version_bdc TEXT NOT NULL,
    charge_le TIMESTAMPTZ NOT NULL DEFAULT now(),
    -- Espèce menacée : vulnérable, en danger ou en danger critique
    menacee BOOLEAN GENERATED ALWAYS AS (categorie IN ('CR', 'EN', 'VU')) STORED,
    PRIMARY KEY (cd_ref, saison)
);
