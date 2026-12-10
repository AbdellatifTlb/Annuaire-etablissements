from __future__ import annotations

import base64
import hashlib
import math
import os
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from course_page import render_python_course
from data_utils import (
    display_value,
    filter_annuaire,
    filter_quick_view,
    load_annuaire,
    numeric_series,
    truthy_series,
)


DEFAULT_CSV = Path(
    os.environ.get(
        "ANNUAIRE_CSV_PATH",
        str(Path.home() / "Downloads" / "annuaire_complet.csv"),
    )
)
PAGE_SIZE = 25
MAX_MAP_POINTS = 5000
SCHOOL_PHOTO = Path(__file__).parent / "assets" / "school_photo.jpg"
PLOTLY_CONFIG = {"locale": "fr"}

st.set_page_config(
    page_title="Annuaire des établissements",
    page_icon="🏫",
    layout="wide",
    initial_sidebar_state="expanded",
)

@st.cache_data(show_spinner=False, max_entries=1)
def school_photo_data_uri(path: str) -> str:
    encoded_photo = base64.b64encode(Path(path).read_bytes()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded_photo}"


BACKGROUND_STYLE_TEMPLATE = """
    <style>
    html {
        background-image:
            linear-gradient(rgba(255, 249, 232, 0.94), rgba(255, 249, 232, 0.96)),
            url("__SCHOOL_PHOTO_DATA_URI__");
        background-position: center, 50% 50%;
        background-size: cover, 106% 106%;
        background-repeat: no-repeat;
        background-attachment: fixed;
        animation: annuaire-photo-3d 32s ease-in-out infinite alternate;
    }
    body,
    .stApp {
        background: transparent !important;
    }
    @keyframes annuaire-photo-3d {
        from {
            background-position: center, 48% 52%;
            background-size: cover, 105% 105%;
        }
        to {
            background-position: center, 52% 48%;
            background-size: cover, 112% 112%;
        }
    }
    @media (prefers-reduced-motion: reduce) {
        html {
            animation: none;
        }
    }
    .st-key-reset_filters button,
    .st-key-toggle_favorite button,
    .st-key-download_filtered button,
    .st-key-download_favorites button {
        background-color: #1565C0;
        border-color: #1565C0;
        color: #FFFFFF;
    }
    .st-key-reset_filters button:hover,
    .st-key-toggle_favorite button:hover,
    .st-key-download_filtered button:hover,
    .st-key-download_favorites button:hover {
        background-color: #0D47A1;
        border-color: #0D47A1;
        color: #FFFFFF;
    }
    .st-key-remove_favorite button {
        background-color: #B71C1C;
        border-color: #B71C1C;
        color: #FFFFFF;
    }
    .st-key-remove_favorite button:hover {
        background-color: #8E1515;
        border-color: #8E1515;
        color: #FFFFFF;
    }
    .st-key-reset_filters button:focus-visible,
    .st-key-toggle_favorite button:focus-visible,
    .st-key-download_filtered button:focus-visible,
    .st-key-download_favorites button:focus-visible,
    .st-key-remove_favorite button:focus-visible {
        outline: 3px solid #F9A825;
        outline-offset: 2px;
    }
    </style>
"""
SCHOOL_PHOTO_DATA_URI = school_photo_data_uri(str(SCHOOL_PHOTO))
st.html(BACKGROUND_STYLE_TEMPLATE.replace("__SCHOOL_PHOTO_DATA_URI__", SCHOOL_PHOTO_DATA_URI))


@st.cache_data(show_spinner=False, max_entries=3)
def load_local_file(path: str, modified_ns: int, file_size: int) -> pd.DataFrame:
    return load_annuaire(path)


@st.cache_data(show_spinner=False, max_entries=2)
def load_uploaded_file(contents: bytes) -> pd.DataFrame:
    return load_annuaire(contents)


def available_values(frame: pd.DataFrame, column: str) -> list[str]:
    if column not in frame.columns:
        return []
    return sorted(
        frame[column].dropna().astype(str).str.strip().loc[lambda values: values.ne("")].unique(),
        key=str.casefold,
    )


def plotly_layout(fig: object, height: int = 330) -> object:
    fig.update_layout(
        height=height,
        margin=dict(l=12, r=32, t=42, b=16),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Segoe UI, sans-serif", color="#43546c", size=12),
        title_font=dict(family="Segoe UI, sans-serif", size=17, color="#172b4d"),
        legend_title_text="",
        hoverlabel=dict(
            bgcolor="#17324D",
            bordercolor="#17324D",
            font=dict(color="#FFFFFF", family="Segoe UI, sans-serif"),
        ),
    )
    fig.update_xaxes(showgrid=False, linecolor="#e1e9f1", automargin=True)
    fig.update_yaxes(gridcolor="#edf1f6", zeroline=False, automargin=True)
    return fig


def count_bar_chart(
    counts: pd.DataFrame,
    category_column: str,
    title: str,
    color: str,
    height: int,
    sort_by_count: bool = True,
) -> object:
    ordered = (
        counts.sort_values("Nombre", ascending=True)
        if sort_by_count
        else counts
    )
    maximum = max(1, int(ordered["Nombre"].max())) if not ordered.empty else 1
    fig = px.bar(
        ordered,
        x="Nombre",
        y=category_column,
        orientation="h",
        text="Nombre",
        title=title,
        color_discrete_sequence=[color],
    )
    fig.update_traces(
        texttemplate="%{x:,.0f}",
        textposition="outside",
        cliponaxis=False,
        marker_line_width=0,
        hovertemplate=(
            f"<b>%{{y}}</b><br>Établissements : %{{x:,.0f}}<extra></extra>"
        ),
    )
    fig.update_xaxes(
        range=[0, maximum * 1.24],
        dtick=max(1, math.ceil(maximum / 5)),
        tickformat=",d",
        title_text="Nombre d’établissements",
        showgrid=True,
    )
    if sort_by_count:
        fig.update_yaxes(categoryorder="total ascending", title_text=None)
    else:
        fig.update_yaxes(
            categoryorder="array",
            categoryarray=ordered[category_column].tolist(),
            title_text=None,
        )
    return plotly_layout(fig, height)


def format_count(value: int) -> str:
    return f"{value:,}".replace(",", " ")


def render_department_chart(frame: pd.DataFrame, source_key: str) -> None:
    if frame.empty:
        return
    if "libelle_departement" not in frame.columns:
        st.info("Le graphique des départements nécessite leur nom.")
        return

    department_names = (
        frame["libelle_departement"]
        .astype("string")
        .str.strip()
        .replace("", pd.NA)
        .fillna("Non renseigné")
    )
    department_counts = (
        department_names
        .value_counts()
        .head(15)
        .rename_axis("Département")
        .reset_index(name="Nombre")
    )
    department_stats = department_counts
    options = department_stats["Département"].tolist()
    source_digest = hashlib.sha256(source_key.encode("utf-8")).hexdigest()[:12]
    selection_key = f"department_selection_{source_digest}"
    if selection_key not in st.session_state:
        st.session_state[selection_key] = options
    else:
        previous_selection = st.session_state[selection_key]
        valid_selection = [name for name in previous_selection if name in options]
        if previous_selection and not valid_selection:
            st.session_state[selection_key] = options
        elif valid_selection != previous_selection:
            st.session_state[selection_key] = valid_selection

    with st.container(border=True):
        st.subheader("Top 15 des départements")
        st.caption(
            "Classement du plus grand au plus petit effectif; les valeurs exactes "
            "sont affichées sur chaque barre."
        )
        selected_departments = st.multiselect(
            "Départements à comparer",
            options=options,
            key=selection_key,
        )
        chart_data = department_stats[
            department_stats["Département"].isin(selected_departments)
        ]
        if chart_data.empty:
            st.info("Sélectionnez au moins un département pour afficher le graphique.")
            return

        fig = count_bar_chart(
            chart_data,
            "Département",
            "Nombre d’établissements par département",
            "#C62828",
            520,
        )
        chart_state = st.plotly_chart(
            fig,
            key=f"department_chart_{source_digest}",
            on_select="rerun",
            selection_mode=("points", "box", "lasso"),
            width="stretch",
            alt="Classement des 15 départements les plus représentés, avec leurs effectifs exacts.",
            config={**PLOTLY_CONFIG, "scrollZoom": False},
        )
        if chart_state.selection.points:
            st.caption(
                f"{len(chart_state.selection.points)} point(s) sélectionné(s) "
                "dans le graphique."
            )


def render_dashboard(
    frame: pd.DataFrame,
    sidebar_filtered: pd.DataFrame,
    source_key: str,
    quick_view: str,
) -> None:
    total = len(frame)
    open_count = (
        int(frame["etat"].astype("string").str.strip().str.upper().eq("OUVERT").sum())
        if "etat" in frame.columns
        else None
    )
    contact_count = (
        int(frame["telephone"].astype("string").str.strip().ne("").fillna(False).sum())
        if "telephone" in frame.columns
        else None
    )
    mapped_count = int(
        (numeric_series(frame, "latitude").between(-90, 90)
         & numeric_series(frame, "longitude").between(-180, 180)).sum()
    )

    metrics = st.columns(4)
    metrics[0].metric("Établissements", format_count(total), border=True)
    metrics[1].metric(
        "Établissements ouverts",
        format_count(open_count) if open_count is not None else "—",
        border=True,
    )
    metrics[2].metric(
        "Avec téléphone",
        format_count(contact_count) if contact_count is not None else "—",
        border=True,
    )
    metrics[3].metric("Géolocalisés", format_count(mapped_count), border=True)

    st.markdown("#### Raccourcis de filtrage")
    st.caption("Ces boutons filtrent les indicateurs, les graphiques, la liste et la carte.")
    quick_views = [
        ("all", "Tous les résultats", ":material/dataset:"),
    ]
    if "etat" in sidebar_filtered.columns:
        quick_views.append(("open", "Établissements ouverts", ":material/check_circle:"))
    if "telephone" in sidebar_filtered.columns:
        quick_views.append(("phone", "Avec téléphone", ":material/call:"))
    if {"latitude", "longitude"}.issubset(sidebar_filtered.columns):
        quick_views.append(("geolocated", "Géolocalisés", ":material/location_on:"))
    with st.container(horizontal=True, vertical_alignment="center"):
        for view_name, label, icon in quick_views:
            count = len(filter_quick_view(sidebar_filtered, view_name))
            st.button(
                f"{label} · {format_count(count)}",
                key=f"quick_view_{view_name}",
                icon=icon,
                type="primary" if quick_view == view_name else "secondary",
                on_click=set_quick_view,
                args=(source_key, view_name),
            )

    chart_left, chart_right = st.columns(2)
    with chart_left:
        if "type_etablissement" in frame.columns:
            types = (
                frame["type_etablissement"]
                .fillna("Non renseigné")
                .value_counts()
                .head(12)
                .rename_axis("Type")
                .reset_index(name="Nombre")
            )
            fig = count_bar_chart(
                types,
                "Type",
                "Établissements par type",
                "#1565C0",
                410,
            )
            with st.container(border=True):
                st.plotly_chart(
                    fig,
                    width="stretch",
                    alt="Nombre exact d’établissements filtrés pour chaque type.",
                    config=PLOTLY_CONFIG,
                )
        else:
            st.info("La colonne du type d’établissement est absente.")

    with chart_right:
        if "libelle_region" in frame.columns:
            region_counts = (
                frame["libelle_region"]
                .fillna("Non renseignée")
                .value_counts()
                .head(12)
                .rename_axis("Région")
                .reset_index(name="Nombre")
                .sort_values("Nombre", ascending=True)
            )
            fig = px.scatter(
                region_counts,
                x="Nombre",
                y="Région",
                size="Nombre",
                size_max=20,
                color="Nombre",
                text="Nombre",
                color_continuous_scale=["#1565C0", "#F9A825", "#C62828"],
                title="Établissements par région",
            )
            fig.update_traces(
                marker=dict(line=dict(color="#FFFFFF", width=1)),
                texttemplate="%{text:,.0f}",
                textposition="middle right",
                cliponaxis=False,
                hovertemplate=(
                    "<b>%{y}</b><br>Établissements : %{x:,.0f}<extra></extra>"
                )
            )
            fig.update_layout(coloraxis_colorbar=dict(title="Effectifs", tickformat=",d"))
            fig.update_xaxes(
                range=[0, float(region_counts["Nombre"].max()) * 1.25],
                tickformat=",d",
                title_text="Nombre d’établissements",
                showgrid=True,
                gridcolor="#edf1f6",
            )
            fig.update_yaxes(
                categoryorder="array",
                categoryarray=region_counts["Région"].tolist(),
                title_text=None,
            )
            with st.container(border=True):
                st.plotly_chart(
                    plotly_layout(fig, 410),
                    width="stretch",
                    alt="Classement des régions selon leurs effectifs, affichés au bout de chaque point.",
                    config=PLOTLY_CONFIG,
                )
        else:
            st.info("La colonne de région est absente.")

    chart_left, chart_right = st.columns(2)
    with chart_left:
        if "statut_public_prive" in frame.columns:
            status_counts = (
                frame["statut_public_prive"]
                .fillna("Non renseigné")
                .value_counts()
                .rename_axis("Statut")
                .reset_index(name="Nombre")
            )
            fig = px.pie(
                status_counts,
                names="Statut",
                values="Nombre",
                hole=0.62,
                title="Public / privé",
                color_discrete_sequence=["#C62828", "#1565C0", "#F9A825"],
            )
            fig.update_traces(
                textposition="inside",
                texttemplate="%{value} · %{percent}",
                insidetextorientation="horizontal",
                hovertemplate=(
                    "<b>%{label}</b><br>Établissements : %{value:,.0f}"
                    "<br>Part : %{percent}<extra></extra>"
                ),
                marker=dict(line=dict(color="#FFFFFF", width=2)),
            )
            with st.container(border=True):
                st.plotly_chart(
                    plotly_layout(fig, 350),
                    width="stretch",
                    alt="Effectifs et parts des établissements selon leur statut public ou privé.",
                    config=PLOTLY_CONFIG,
                )
        else:
            st.info("La colonne du statut est absente.")

    with chart_right:
        service_columns = [
            ("restauration", "Restauration"),
            ("hebergement", "Hébergement"),
            ("apprentissage", "Apprentissage"),
            ("ulis", "ULIS"),
            ("post_bac", "Post-bac"),
            ("section_sport", "Section sport"),
            ("section_internationale", "Section internationale"),
        ]
        present_services = [(column, label) for column, label in service_columns if column in frame.columns]
        if present_services:
            service_counts = pd.DataFrame(
                {
                    "Service": [label for _, label in present_services],
                    "Nombre": [int(truthy_series(frame, column).sum()) for column, _ in present_services],
                }
            ).sort_values("Nombre")
            fig = count_bar_chart(
                service_counts,
                "Service",
                title="Services et dispositifs",
                color="#F9A825",
                height=350,
            )
            with st.container(border=True):
                st.plotly_chart(
                    fig,
                    width="stretch",
                    alt="Classement des services selon le nombre exact d’établissements qui les proposent.",
                    config=PLOTLY_CONFIG,
                )
        else:
            st.info("Aucune colonne de service n’est disponible dans cette source.")

    if "date_ouverture" in frame.columns:
        dates = pd.to_datetime(frame["date_ouverture"], errors="coerce")
        years = dates.dt.year.dropna().astype(int)
        if not years.empty:
            decades = (years // 10) * 10
            decade_counts = (
                decades.value_counts()
                .sort_index()
                .rename_axis("Décennie")
                .reset_index(name="Nombre")
            )
            decade_counts["Décennie"] = decade_counts["Décennie"].map(
                lambda year: f"{year}–{year + 9}"
            )
            fig = px.line(
                decade_counts,
                x="Décennie",
                y="Nombre",
                markers=True,
                title="Établissements par décennie d’ouverture renseignée",
            )
            fig.update_traces(
                line=dict(color="#1565C0", width=3),
                marker=dict(color="#C62828", size=9, line=dict(color="#FFFFFF", width=2)),
                fill="tozeroy",
                fillcolor="rgba(21,101,192,0.12)",
                hovertemplate=(
                    "<b>%{x}</b><br>Établissements : %{y:,.0f}<extra></extra>"
                ),
            )
            fig.update_xaxes(title_text=None, showgrid=False)
            fig.update_yaxes(
                title_text="Nombre d’établissements",
                tickformat=",d",
                showgrid=True,
                gridcolor="#edf1f6",
            )
            with st.container(border=True):
                st.plotly_chart(
                    plotly_layout(fig, 480),
                    width="stretch",
                    alt="Évolution du nombre d’établissements selon leur décennie d’ouverture renseignée.",
                    config=PLOTLY_CONFIG,
                )
            st.caption(
                "Chaque point regroupe les dates d’ouverture renseignées sur dix ans. "
                "La somme des points correspond aux fiches datées du résultat filtré."
            )

    render_department_chart(frame, source_key)

    if total == 0:
        st.info("Aucun établissement ne correspond aux filtres actuels.")


def render_directory(frame: pd.DataFrame, favorite_ids: set[str]) -> None:
    if frame.empty:
        st.info("Aucun résultat. Modifiez les filtres dans la barre latérale.")
        return

    page_count = math.ceil(len(frame) / PAGE_SIZE)
    page = st.number_input("Page", min_value=1, max_value=page_count, value=1, step=1)
    start = (int(page) - 1) * PAGE_SIZE
    page_frame = frame.iloc[start : start + PAGE_SIZE]
    st.caption(f"Résultats {start + 1:,} à {start + len(page_frame):,} sur {len(frame):,}".replace(",", " "))

    preferred_columns = [
        "identifiant_de_l_etablissement",
        "nom_etablissement",
        "type_etablissement",
        "statut_public_prive",
        "etat",
        "adresse_1",
        "code_postal",
        "nom_commune",
        "libelle_departement",
        "telephone",
        "web",
    ]
    visible_columns = [column for column in preferred_columns if column in page_frame.columns]
    column_config = (
        {"web": st.column_config.LinkColumn("Site web", display_text="Ouvrir ↗")}
        if "web" in page_frame.columns
        else None
    )
    st.dataframe(
        page_frame[visible_columns],
        width="stretch",
        hide_index=True,
        height=420,
        column_config=column_config,
        alt="Résultats filtrés de l’annuaire, affichés par page.",
    )

    def format_establishment(index: object) -> str:
        row = frame.loc[index]
        identifier = display_value(row.get("identifiant_de_l_etablissement"))
        name = display_value(row.get("nom_etablissement"))
        town = display_value(row.get("nom_commune"))
        return f"{name} · {town} · {identifier}"

    selected_index = st.selectbox(
        "Consulter la fiche complète",
        page_frame.index.tolist(),
        format_func=format_establishment,
    )
    selected = frame.loc[selected_index]
    st.subheader(display_value(selected.get("nom_etablissement")))
    selected_id = display_value(selected.get("identifiant_de_l_etablissement"))
    is_favorite = selected_id in favorite_ids
    if st.button(
        "Retirer des favoris" if is_favorite else "Ajouter aux favoris",
        key="toggle_favorite",
        icon=":material/favorite:" if not is_favorite else ":material/heart_broken:",
        disabled=selected_id == "Non renseigné",
    ):
        if is_favorite:
            favorite_ids.discard(selected_id)
        else:
            favorite_ids.add(selected_id)
        st.rerun()

    address_parts = [
        display_value(selected.get(column))
        for column in ("adresse_1", "code_postal", "nom_commune")
        if column in frame.columns and display_value(selected.get(column)) != "Non renseigné"
    ]
    if address_parts:
        st.caption(" · ".join(address_parts))

    link_columns = (
        ("web", "Site de l’établissement"),
        ("fiche_onisep", "Fiche Onisep"),
    )
    links = [
        (label, display_value(selected.get(column)))
        for column, label in link_columns
        if column in frame.columns
        and display_value(selected.get(column)).startswith(("https://", "http://"))
    ]
    if links:
        link_cols = st.columns(min(len(links), 2))
        for column, (label, url) in zip(link_cols, links):
            column.link_button(label, url)

    details = pd.DataFrame(
        {
            "Information": frame.columns,
            "Valeur": [display_value(selected[column]) for column in frame.columns],
        }
    )
    st.dataframe(
        details,
        width="stretch",
        hide_index=True,
        height=520,
        alt="Toutes les informations disponibles sur l’établissement sélectionné.",
    )


def render_favorites(frame: pd.DataFrame, favorite_ids: set[str]) -> None:
    identifier_column = "identifiant_de_l_etablissement"
    saved = frame[frame[identifier_column].astype("string").isin(favorite_ids)]
    if saved.empty:
        st.info("Votre collection est vide. Ajoutez un établissement depuis l’annuaire.")
        return

    st.metric("Établissements enregistrés", format_count(len(saved)), border=True)
    preferred_columns = [
        "identifiant_de_l_etablissement",
        "nom_etablissement",
        "type_etablissement",
        "etat",
        "code_postal",
        "nom_commune",
        "telephone",
    ]
    visible_columns = [column for column in preferred_columns if column in saved.columns]
    st.dataframe(
        saved[visible_columns],
        width="stretch",
        hide_index=True,
        alt="Établissements enregistrés dans votre collection de favoris.",
    )

    selected_index = st.selectbox(
        "Choisir un favori à retirer",
        saved.index.tolist(),
        format_func=lambda index: (
            f"{display_value(saved.loc[index].get('nom_etablissement'))} · "
            f"{display_value(saved.loc[index].get('nom_commune'))}"
        ),
        key="favorite_to_remove",
    )
    if st.button(
        "Retirer de ma collection",
        key="remove_favorite",
        icon=":material/delete:",
    ):
        favorite_ids.discard(display_value(saved.loc[selected_index][identifier_column]))
        st.rerun()

    st.download_button(
        "Télécharger ma collection (CSV)",
        data=saved.to_csv(index=False, sep=";", encoding="utf-8-sig").encode("utf-8-sig"),
        file_name="mes_etablissements_favoris.csv",
        mime="text/csv",
        icon=":material/download:",
        key="download_favorites",
    )


def render_map(frame: pd.DataFrame) -> None:
    if "latitude" not in frame.columns or "longitude" not in frame.columns:
        st.info("Cette source ne contient pas de coordonnées de latitude et longitude.")
        return
    mapped = frame.copy()
    mapped["latitude"] = numeric_series(mapped, "latitude")
    mapped["longitude"] = numeric_series(mapped, "longitude")
    mapped = mapped[
        mapped["latitude"].between(-90, 90) & mapped["longitude"].between(-180, 180)
    ]
    if mapped.empty:
        st.info("Aucun établissement géolocalisé ne correspond aux filtres.")
        return
    st.caption(f"{len(mapped):,} établissement(s) avec coordonnées valides.".replace(",", " "))
    if len(mapped) > MAX_MAP_POINTS:
        st.caption(
            f"La carte affiche un échantillon de {MAX_MAP_POINTS:,} points pour rester fluide.".replace(",", " ")
        )
        mapped = mapped.sample(MAX_MAP_POINTS, random_state=42)
    st.map(
        mapped[["latitude", "longitude"]],
        latitude="latitude",
        longitude="longitude",
        size=8,
        alt="Localisation des établissements filtrés ayant des coordonnées valides.",
    )


with st.container(border=True):
    intro, illustration = st.columns([1.35, 1], vertical_alignment="center")
    with intro:
        st.badge("Explorer les établissements", icon=":material/school:", color="blue")
        st.title("L’annuaire des établissements scolaires")
        st.markdown(
            "Trouvez une école, comparez les résultats et gardez vos établissements "
            "utiles dans une collection personnelle."
        )
    with illustration:
        st.image(
            str(SCHOOL_PHOTO),
            alt="Élèves et enseignant réunis dans une salle de classe.",
            width="stretch",
        )
        st.caption(
            "[Photo · Unsplash](https://images.unsplash.com/photo-1509062522246-3755977927d7) "
            "· [Licence](https://unsplash.com/license)"
        )

uploaded_file = None
source_key = ""
with st.sidebar:
    st.markdown("## Votre espace d’exploration")
    st.caption("Tous les indicateurs et graphiques suivent les filtres choisis.")
    if DEFAULT_CSV.is_file():
        st.success(f"Source connectée : {DEFAULT_CSV.name}")
    else:
        st.warning("Le fichier annuaire par défaut est introuvable.")
    uploaded_file = st.file_uploader("Charger un autre fichier CSV", type=["csv"])

try:
    if uploaded_file is not None:
        uploaded_contents = uploaded_file.getvalue()
        source_frame = load_uploaded_file(uploaded_contents)
        source_label = uploaded_file.name
        source_key = f"upload:{hashlib.sha256(uploaded_contents).hexdigest()}"
    elif DEFAULT_CSV.is_file():
        stat = DEFAULT_CSV.stat()
        source_frame = load_local_file(str(DEFAULT_CSV), stat.st_mtime_ns, stat.st_size)
        source_label = DEFAULT_CSV.name
        source_key = f"local:{DEFAULT_CSV.resolve()}:{stat.st_mtime_ns}:{stat.st_size}"
    else:
        st.info(
            "Pour commencer, placez `annuaire_complet.csv` dans le dossier Downloads "
            "ou chargez un fichier CSV compatible dans la barre latérale."
        )
        st.stop()
except ValueError as error:
    st.error(str(error))
    st.stop()

favorites_by_source = st.session_state.setdefault("favorites_by_source", {})
favorite_ids = favorites_by_source.setdefault(source_key, set())
quick_views_by_source = st.session_state.setdefault("quick_views_by_source", {})
quick_view = quick_views_by_source.setdefault(source_key, "all")


def clear_filters(source_key: str) -> None:
    st.session_state["filter_search"] = ""
    st.session_state["filter_regions"] = []
    st.session_state["filter_departments"] = []
    st.session_state["filter_types"] = []
    st.session_state["filter_statuses"] = []
    st.session_state["filter_states"] = []
    st.session_state["filter_commune"] = ""
    st.session_state["filter_services"] = []
    st.session_state["quick_views_by_source"][source_key] = "all"


def set_quick_view(source_key: str, quick_view: str) -> None:
    st.session_state["quick_views_by_source"][source_key] = quick_view


with st.sidebar:
    st.divider()
    st.markdown("### Filtres")
    search = st.text_input(
        "Recherche rapide",
        placeholder="Nom, identifiant, adresse…",
        key="filter_search",
    )
    regions = st.multiselect(
        "Région",
        available_values(source_frame, "libelle_region"),
        key="filter_regions",
    )
    departments_available = source_frame
    if regions and "libelle_region" in source_frame.columns:
        departments_available = source_frame[
            source_frame["libelle_region"].astype("string").isin(regions)
        ]
    departments = st.multiselect(
        "Département",
        available_values(departments_available, "libelle_departement"),
        key="filter_departments",
    )
    establishment_types = st.multiselect(
        "Type d’établissement",
        available_values(source_frame, "type_etablissement"),
        key="filter_types",
    )
    statuses = st.multiselect(
        "Statut",
        available_values(source_frame, "statut_public_prive"),
        key="filter_statuses",
    )
    states = st.multiselect(
        "État",
        available_values(source_frame, "etat"),
        key="filter_states",
    )
    commune = st.text_input("Commune", placeholder="Ex. Lyon", key="filter_commune")

    service_labels = {
        "restauration": "Restauration",
        "hebergement": "Hébergement",
        "apprentissage": "Apprentissage",
        "ulis": "ULIS",
        "segpa": "SEGPA",
        "post_bac": "Post-bac",
        "section_sport": "Section sport",
        "section_internationale": "Section internationale",
    }
    present_services = [
        (column, label)
        for column, label in service_labels.items()
        if column in source_frame.columns
    ]
    selected_service_labels = st.multiselect(
        "Services et dispositifs",
        [label for _, label in present_services],
        key="filter_services",
    )
    services = [
        (column, label)
        for column, label in present_services
        if label in selected_service_labels
    ]
    st.button(
        "Effacer tous les filtres",
        icon=":material/refresh:",
        key="reset_filters",
        on_click=clear_filters,
        args=(source_key,),
        type="primary",
        width="stretch",
    )

sidebar_filtered = filter_annuaire(
    source_frame,
    search,
    regions,
    departments,
    establishment_types,
    statuses,
    states,
    commune,
    services,
)
filtered = filter_quick_view(sidebar_filtered, quick_view)

st.caption(
    f"Source : {source_label} · {len(source_frame):,} établissements au total".replace(",", " ")
)
dashboard_tab, directory_tab, map_tab, favorites_tab, course_tab = st.tabs(
    [
        ":material/analytics: Tableau de bord",
        ":material/search: Annuaire",
        ":material/map: Carte",
        f":material/favorite: Favoris ({len(favorite_ids)})",
        ":material/school: Méthode Python",
    ]
)
with dashboard_tab:
    render_dashboard(filtered, sidebar_filtered, source_key, quick_view)
with directory_tab:
    st.subheader("Les établissements")
    st.caption("Parcourez les résultats filtrés et ouvrez une fiche pour consulter tous les champs.")
    render_directory(filtered, favorite_ids)
    if not filtered.empty:
        st.download_button(
            "Télécharger les résultats filtrés (CSV)",
            data=filtered.to_csv(index=False, sep=";", encoding="utf-8-sig").encode("utf-8-sig"),
            file_name="etablissements_filtres.csv",
            mime="text/csv",
            icon=":material/download:",
            key="download_filtered",
        )
with map_tab:
    st.subheader("Carte des établissements")
    render_map(filtered)
with favorites_tab:
    st.subheader("Ma collection")
    st.caption("Vos favoris sont conservés pendant la session et liés au fichier chargé.")
    render_favorites(source_frame, favorite_ids)
with course_tab:
    render_python_course(source_frame, source_key)
