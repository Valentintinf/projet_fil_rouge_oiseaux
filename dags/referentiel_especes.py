"""Rechargement annuel des référentiels d'espèces : TAXREF et la liste rouge (DE-33).

TAXREF sort une nouvelle version chaque année, en janvier : le DAG tourne le 1er février.
L'adresse de TAXREF change à chaque version : elle se met à jour dans
src/oiseaux/ingestion/referentiels_especes.py (URL_TAXREF). Le DAG peut aussi être lancé
à la main, par exemple après une nouvelle version de la BDC Statuts.
"""

from datetime import datetime, timedelta

from airflow.sdk import dag, task


@dag(
    dag_id="referentiel_especes",
    description="Rechargement de TAXREF (oiseaux) et de la liste rouge nationale des oiseaux",
    schedule="0 4 1 2 *",
    start_date=datetime(2026, 11, 1),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=15)},
    tags=["oiseaux", "ingestion", "referentiel", "fichier"],
)
def referentiel_especes() -> None:
    @task
    def charger() -> dict[str, int]:
        """Télécharge les deux archives, les lit et recharge les tables du schéma ref."""
        from oiseaux.ingestion import referentiels_especes

        return referentiels_especes.executer()

    charger()


referentiel_especes()
