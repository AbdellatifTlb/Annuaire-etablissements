from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from statistics import median
from time import perf_counter

import pandas as pd


DepartmentCounts = dict[str, int]
DepartmentAlgorithm = Callable[[pd.DataFrame], DepartmentCounts]


def _validate_columns(frame: pd.DataFrame) -> None:
    required = {"etat", "libelle_departement"}
    missing = sorted(required.difference(frame.columns))
    if missing:
        raise ValueError(
            "Colonnes requises manquantes : " + ", ".join(missing)
        )


def _is_open(value: object) -> bool:
    return not pd.isna(value) and str(value).strip().upper() == "OUVERT"


def _department_label(value: object) -> str:
    if pd.isna(value):
        return "Non renseigné"
    label = str(value).strip()
    return label or "Non renseigné"


def count_open_by_department_loop(frame: pd.DataFrame) -> DepartmentCounts:
    """Count open establishments with a Python loop and Counter."""
    _validate_columns(frame)
    counts: Counter[str] = Counter()
    rows = frame[["etat", "libelle_departement"]].itertuples(
        index=False, name=None
    )
    for state, department in rows:
        if _is_open(state):
            counts[_department_label(department)] += 1
    return dict(sorted(counts.items()))


def count_open_by_department_apply(frame: pd.DataFrame) -> DepartmentCounts:
    """Count open establishments with row-wise pandas apply."""
    _validate_columns(frame)
    rows = frame[["etat", "libelle_departement"]]
    open_rows = rows.apply(lambda row: _is_open(row["etat"]), axis=1)
    counts = (
        rows.loc[open_rows, "libelle_departement"]
        .map(_department_label)
        .value_counts()
        .sort_index()
    )
    return {str(name): int(count) for name, count in counts.items()}


def count_open_by_department_vectorized(frame: pd.DataFrame) -> DepartmentCounts:
    """Count open establishments using pandas vectorized operations."""
    _validate_columns(frame)
    states = frame["etat"].astype("string").str.strip().str.upper()
    open_rows = states.eq("OUVERT").fillna(False)
    departments = (
        frame.loc[open_rows, "libelle_departement"]
        .astype("string")
        .str.strip()
        .replace("", pd.NA)
        .fillna("Non renseigné")
    )
    counts = departments.value_counts().sort_index()
    return {str(name): int(count) for name, count in counts.items()}


ALGORITHMS: tuple[tuple[str, DepartmentAlgorithm], ...] = (
    ("Boucle Python", count_open_by_department_loop),
    ("Pandas apply", count_open_by_department_apply),
    ("Pandas vectorisé", count_open_by_department_vectorized),
)


def benchmark_department_algorithms(
    frame: pd.DataFrame, repetitions: int = 3
) -> tuple[dict[str, float], DepartmentCounts, bool]:
    """Benchmark each method and report whether every result is identical."""
    if repetitions < 1:
        raise ValueError("Le nombre de répétitions doit être supérieur à zéro.")
    if frame.empty:
        raise ValueError("Aucune ligne à analyser.")

    _validate_columns(frame)
    timings: dict[str, float] = {}
    expected: DepartmentCounts | None = None
    results_match = True

    for label, algorithm in ALGORITHMS:
        durations: list[float] = []
        method_result: DepartmentCounts | None = None
        for _ in range(repetitions):
            started = perf_counter()
            result = algorithm(frame)
            durations.append(perf_counter() - started)
            if method_result is None:
                method_result = result
            elif result != method_result:
                results_match = False

        timings[label] = median(durations)
        if expected is None:
            expected = method_result
        elif method_result != expected:
            results_match = False

    if expected is None:
        raise RuntimeError("Aucun algorithme n'a produit de résultat.")
    return timings, expected, results_match
