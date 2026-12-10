from __future__ import annotations

import hashlib

import pandas as pd
import streamlit as st

from data_utils import data_quality_summary
from python_algorithms import benchmark_department_algorithms

MAX_BENCHMARK_ROWS = 10_000


def render_python_course(frame: pd.DataFrame, source_key: str) -> None:
    """Render the course-oriented explanation and algorithm comparison."""
    st.title("Méthode Python")
    st.caption(
        "Le parcours des données, les contrôles de qualité et un atelier de "
        "comparaison d'algorithmes."
    )

    st.header("Le pipeline de traitement")
    steps = [
        (
            ":material/upload_file: 1. Lire",
            "Le CSV local ou téléversé est lu. Le séparateur et l'encodage "
            "UTF-8 ou Windows-1252 sont détectés.",
        ),
        (
            ":material/fact_check: 2. Contrôler",
            "Les colonnes obligatoires sont vérifiées; les identifiants restent "
            "du texte pour préserver les zéros initiaux.",
        ),
        (
            ":material/filter_alt: 3. Filtrer",
            "Les critères sont combinés avant de calculer les indicateurs "
            "et de préparer l'export.",
        ),
        (
            ":material/analytics: 4. Analyser",
            "Pandas calcule les effectifs; Streamlit affiche les résultats "
            "et permet de les explorer.",
        ),
    ]
    columns = st.columns(4)
    for column, (title, description) in zip(columns, steps, strict=True):
        with column.container(border=True, height="stretch"):
            st.markdown(f"#### {title}")
            st.markdown(description)

    st.caption(
        "Dans le code : `data_utils.py` gère la lecture et les filtres, "
        "`python_algorithms.py` contient les algorithmes testés, et "
        "`app.py` construit l'interface."
    )

    st.header("Contrôles de qualité")
    st.markdown(
        "Ces contrôles signalent les données à vérifier; ils ne suppriment "
        "aucune ligne et ne modifient pas le CSV."
    )
    quality = data_quality_summary(frame)
    metrics = st.columns(3)
    metrics[0].metric(
        "Identifiants absents", f"{quality['identifiants_absents']:,}".replace(",", " ")
    )
    metrics[1].metric(
        "Noms absents", f"{quality['noms_absents']:,}".replace(",", " ")
    )
    metrics[2].metric(
        "Répétitions d’identifiant",
        f"{quality['identifiants_repetes']:,}".replace(",", " "),
        help="Nombre de lignes portant un identifiant déjà rencontré.",
    )
    st.caption(
        f"Contrôle effectué sur {quality['etablissements']:,} lignes chargées."
        .replace(",", " ")
    )

    st.header("Atelier : compter les établissements ouverts")
    st.markdown(
        "On compare trois façons de compter les établissements ouverts par "
        "département : une boucle Python, `pandas.apply` et le calcul vectorisé "
        "de Pandas. Les trois résultats doivent être identiques."
    )
    st.code(
        """etat = frame["etat"].astype("string").str.strip().str.upper()
ouverts = etat.eq("OUVERT").fillna(False)
departements = (
    frame.loc[ouverts, "libelle_departement"]
    .astype("string").str.strip().replace("", pd.NA)
    .fillna("Non renseigné")
)
effectifs = departements.value_counts().sort_index()""",
        language="python",
    )
    st.markdown(
        "**Complexité.** Les trois méthodes parcourent les lignes : leur coût "
        "théorique est linéaire, **O(n)**. La vectorisation réduit généralement "
        "le travail effectué ligne par ligne par Python; le chronométrage "
        "ci-dessous permet de vérifier le résultat sur un échantillon réel."
    )

    required_columns = {"etat", "libelle_departement"}
    missing_columns = sorted(required_columns.difference(frame.columns))
    if missing_columns:
        st.info(
            "La comparaison nécessite les colonnes : "
            + ", ".join(sorted(required_columns))
            + "."
        )
        return
    if frame.empty:
        st.info("Aucune ligne ne peut être comparée pour cette source.")
        return

    maximum = min(len(frame), MAX_BENCHMARK_ROWS)
    sample_sizes = sorted({min(1_000, maximum), min(5_000, maximum), maximum})
    source_digest = hashlib.sha256(source_key.encode("utf-8")).hexdigest()[:12]
    selected_size = st.selectbox(
        "Taille de l’échantillon à comparer",
        options=sample_sizes,
        format_func=lambda size: f"{size:,} lignes".replace(",", " "),
        index=len(sample_sizes) - 1,
        key=f"python_benchmark_size_{source_digest}",
    )
    benchmark_key = f"python_benchmark_{source_digest}_{selected_size}"

    if st.button(
        "Lancer la comparaison",
        icon=":material/timer:",
        key=f"python_benchmark_run_{source_digest}_{selected_size}",
        type="primary",
    ):
        sample = frame[["etat", "libelle_departement"]].sample(
            n=selected_size, random_state=42
        )
        try:
            timings, counts, results_match = benchmark_department_algorithms(sample)
        except ValueError as error:
            st.error(str(error))
        else:
            st.session_state[benchmark_key] = {
                "timings": timings,
                "counts": counts,
                "results_match": results_match,
            }

    result = st.session_state.get(benchmark_key)
    if result is None:
        st.caption(
            f"Le test utilise au maximum {MAX_BENCHMARK_ROWS:,} lignes "
            "et ne modifie pas les données."
            .replace(",", " ")
        )
        return

    if result["results_match"]:
        st.success("Les trois algorithmes produisent les mêmes effectifs.")
    else:
        st.error("Les résultats diffèrent : vérifie les traitements des données.")

    timing_table = pd.DataFrame(
        [
            {"Méthode": method, "Temps médian (secondes)": round(seconds, 6)}
            for method, seconds in result["timings"].items()
        ]
    )
    st.dataframe(
        timing_table,
        hide_index=True,
        alt="Temps médian mesuré pour chaque algorithme de comptage.",
    )

    top_departments = (
        pd.DataFrame(
            result["counts"].items(),
            columns=["Département", "Établissements ouverts"],
        )
        .sort_values("Établissements ouverts", ascending=False)
        .head(10)
    )
    st.dataframe(
        top_departments,
        hide_index=True,
        alt="Les dix départements avec le plus d'établissements ouverts dans l'échantillon.",
    )
    st.caption(
        "Les temps dépendent de la machine, de la version de Python et de la "
        "taille de l’échantillon; le chargement du fichier n’est pas chronométré."
    )
