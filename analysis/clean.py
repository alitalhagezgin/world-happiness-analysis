"""Normalise columns, harmonise countries and choose the analysis year.

Missing values are *not* dropped here: each analysis drops incomplete rows for the
columns it actually uses (see `complete_cases`) and logs how many rows survive.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import Literal

import pandas as pd

from analysis import config
from analysis.countries import REGION_GROUP, canonical_name, map_countries

log = logging.getLogger(__name__)

Units = Literal["raw", "contribution"]
ID_COLUMNS = ["country", "year"]
REQUIRED = [*ID_COLUMNS, config.TARGET, *config.FACTORS]


def to_snake(name: object) -> str:
    """'Log GDP per capita' -> 'log_gdp_per_capita'; 'Life evaluation (3-year average)'
    -> 'life_evaluation_3_year_average'."""
    text = re.sub(r"[^0-9a-zA-Z]+", "_", str(name).strip().lower())
    return text.strip("_")


def normalize_columns(df: pd.DataFrame) -> tuple[pd.DataFrame, Units]:
    """Rename WHR headers to the project's snake_case names and keep only those.

    Returns the frame and the factor units: "raw" for the Table 2.1 panel, or
    "contribution" for ranking files whose factors are "Explained by: ..." columns.
    """
    raw_map: dict[str, str] = {}
    contrib_map: dict[str, str] = {}
    for col in df.columns:
        snake = to_snake(col)
        if snake.startswith(config.CONTRIBUTION_PREFIX):
            base = config.COLUMN_ALIASES.get(snake.removeprefix(config.CONTRIBUTION_PREFIX))
            if base in config.FACTORS:
                contrib_map[col] = base
        elif snake in config.COLUMN_ALIASES:
            target = config.COLUMN_ALIASES[snake]
            if target not in raw_map.values():
                raw_map[col] = target

    raw_factors = set(raw_map.values()) & set(config.FACTORS)
    if raw_factors == set(config.FACTORS):
        units: Units = "raw"
        rename = raw_map
    else:
        units = "contribution"
        rename = {c: t for c, t in raw_map.items() if t not in config.FACTORS} | contrib_map

    out = df.rename(columns=rename)
    missing = [c for c in REQUIRED if c not in out.columns]
    if missing:
        raise KeyError(
            f"Required columns not found: {missing}. Columns in file: {list(df.columns)}"
        )
    return out[REQUIRED].copy(), units


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Harmonise names and types, attach ISO3 + region, and check for duplicates."""
    out = df.copy()
    out = out.dropna(subset=ID_COLUMNS)
    out["country"] = out["country"].map(canonical_name)
    out["year"] = pd.to_numeric(out["year"], errors="raise").astype(int)
    for col in [config.TARGET, *config.FACTORS]:
        out[col] = pd.to_numeric(out[col], errors="coerce")

    dupes = out[out.duplicated(ID_COLUMNS, keep=False)]
    if not dupes.empty:
        raise ValueError(f"Duplicate country-year rows after name harmonisation:\n{dupes}")

    mapping = map_countries(out["country"].tolist())
    out["iso3"] = out["country"].map(lambda c: mapping[c][0])
    out["region"] = out["country"].map(lambda c: mapping[c][1])
    out["region_group"] = out["region"].map(REGION_GROUP)
    cols = ["country", "iso3", "region", "region_group", "year", config.TARGET, *config.FACTORS]
    return out[cols].sort_values(["country", "year"]).reset_index(drop=True)


def missingness_report(df: pd.DataFrame) -> pd.DataFrame:
    """Share of missing values per column, overall."""
    cols = [config.TARGET, *config.FACTORS]
    return pd.DataFrame(
        {"missing": df[cols].isna().sum(), "share": df[cols].isna().mean().round(3)}
    )


def coverage_by_year(df: pd.DataFrame) -> pd.DataFrame:
    """Countries per year, and how many have the target plus all six factors."""
    complete = df[[config.TARGET, *config.FACTORS]].notna().all(axis=1)
    return (
        df.assign(complete=complete)
        .groupby("year")
        .agg(countries=("country", "size"), complete=("complete", "sum"))
    )


@dataclass(frozen=True)
class LatestYear:
    year: int
    n_complete: int
    max_countries: int
    threshold: float


def select_latest_year(
    df: pd.DataFrame, threshold: float = config.COVERAGE_THRESHOLD
) -> LatestYear:
    """Latest year in which >= threshold x (max per-year country count) rows are complete."""
    cov = coverage_by_year(df)
    max_countries = int(cov["countries"].max())
    good = cov[cov["complete"] >= threshold * max_countries]
    if good.empty:
        raise ValueError(
            f"No year reaches {threshold:.0%} complete coverage of {max_countries} countries."
        )
    year = int(good.index.max())
    return LatestYear(year, int(good.loc[year, "complete"]), max_countries, threshold)


def complete_cases(df: pd.DataFrame, columns: list[str], label: str) -> pd.DataFrame:
    """Drop rows missing any of `columns`, logging how many rows the analysis keeps."""
    out = df.dropna(subset=columns)
    log.info(
        "[%s] using %d of %d rows (%d dropped for missing values)",
        label,
        len(out),
        len(df),
        len(df) - len(out),
    )
    return out


def zscore_within_year(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Standardise columns within each year (mean 0, sd 1 per year).

    For WHR contribution data, each year's factor is an affine transform of the raw
    factor (coefficient_t x (x - benchmark_t)), so within-year z-scores equal the
    within-year z-scores of the underlying raw factor.
    """
    out = df.copy()
    grouped = out.groupby("year")[columns]
    out[columns] = (out[columns] - grouped.transform("mean")) / grouped.transform("std")
    return out


# Factors whose WHR contribution moves opposite to the raw variable. WHR measures the
# corruption contribution from the most corrupt benchmark, so a larger contribution
# means *less* perceived corruption.
REVERSED_CONTRIBUTIONS = ["perceptions_of_corruption"]


def orient_contributions(df: pd.DataFrame) -> pd.DataFrame:
    """Flip reversed contribution columns so every factor keeps its raw direction."""
    out = df.copy()
    out[REVERSED_CONTRIBUTIONS] = -out[REVERSED_CONTRIBUTIONS]
    return out


# Values in WHR contribution files that are placeholders for missing data, not
# measurements: (ISO3, factor, first affected year). Venezuela's GDP contribution is
# 0.85 in 2020 and exactly 0.000 from 2021 onwards (below Yemen and DR Congo), because
# its GDP series stopped being published.
CONTRIBUTION_PLACEHOLDERS: list[tuple[str, str, int]] = [
    ("VEN", "log_gdp_per_capita", 2021),
]


def mask_placeholders(df: pd.DataFrame) -> pd.DataFrame:
    """Set known placeholder zeros to missing (logged), so they are not used as data."""
    out = df.copy()
    for iso3, factor, first_year in CONTRIBUTION_PLACEHOLDERS:
        hit = (out["iso3"] == iso3) & (out["year"] >= first_year) & (out[factor] == 0)
        if hit.any():
            log.warning(
                "Treating %d placeholder zero(s) of %s for %s as missing",
                int(hit.sum()),
                factor,
                iso3,
            )
            out.loc[hit, factor] = float("nan")
    return out
