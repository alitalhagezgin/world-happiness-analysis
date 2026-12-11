from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from analysis import config
from analysis.clean import (
    clean,
    complete_cases,
    normalize_columns,
    orient_contributions,
    select_latest_year,
    to_snake,
    zscore_within_year,
)
from analysis.countries import UnmappedCountryError, canonical_name, map_countries, to_iso3
from analysis.load import RawDataNotFoundError, find_raw_file

F = config.FACTORS


def table_2_1_frame() -> pd.DataFrame:
    """Headers as they appear in the WHR 2024 'Data for Table 2.1' file."""
    return pd.DataFrame(
        {
            "Country name": ["Finland", "Turkiye", "Congo (Kinshasa)"],
            "year": [2023, 2023, 2023],
            "Life Ladder": [7.7, 4.9, 3.3],
            "Log GDP per capita": [10.8, 10.3, 7.0],
            "Social support": [0.95, 0.80, 0.65],
            "Healthy life expectancy at birth": [71.0, 68.0, 55.0],
            "Freedom to make life choices": [0.96, 0.55, 0.65],
            "Generosity": [0.0, -0.1, 0.0],
            "Perceptions of corruption": [0.2, 0.8, 0.8],
            "Positive affect": [0.7, 0.5, 0.5],
        }
    )


def test_to_snake_handles_whr_headers() -> None:
    assert to_snake("Log GDP per capita") == "log_gdp_per_capita"
    assert to_snake("Life evaluation (3-year average)") == "life_evaluation_3_year_average"
    assert to_snake("  Explained by: Social support ") == "explained_by_social_support"


def test_normalize_columns_raw_table() -> None:
    df, units = normalize_columns(table_2_1_frame())
    assert units == "raw"
    assert list(df.columns) == ["country", "year", config.TARGET, *F]
    assert df["healthy_life_expectancy"].tolist() == [71.0, 68.0, 55.0]


def test_normalize_columns_contribution_file() -> None:
    raw = pd.DataFrame(
        {
            "Year": [2025],
            "Rank": [1],
            "Country name": ["Finland"],
            "Life evaluation (3-year average)": [7.7],
            "Explained by: Log GDP per capita": [1.9],
            "Explained by: Social support": [1.6],
            "Explained by: Healthy life expectancy": [0.9],
            "Explained by: Freedom to make life choices": [1.1],
            "Explained by: Generosity": [0.1],
            "Explained by: Perceptions of corruption": [0.5],
            "Dystopia + residual": [1.6],
        }
    )
    df, units = normalize_columns(raw)
    assert units == "contribution"
    assert df.loc[0, "log_gdp_per_capita"] == 1.9
    assert orient_contributions(df).loc[0, "perceptions_of_corruption"] == -0.5


def test_normalize_columns_reports_missing() -> None:
    with pytest.raises(KeyError, match="generosity"):
        normalize_columns(table_2_1_frame().drop(columns="Generosity"))


def test_clean_maps_whr_names_and_regions() -> None:
    df, _ = normalize_columns(table_2_1_frame())
    out = clean(df)
    assert set(out["country"]) == {"Finland", "Türkiye", "DR Congo"}
    assert dict(zip(out["country"], out["iso3"], strict=True)) == {
        "DR Congo": "COD",
        "Finland": "FIN",
        "Türkiye": "TUR",
    }
    assert out.set_index("country").loc["Türkiye", "region"] == "Middle East and North Africa"


@pytest.mark.parametrize(
    ("name", "iso3"),
    [
        ("Turkiye", "TUR"),
        ("Taiwan Province of China", "TWN"),
        ("Hong Kong S.A.R. of China", "HKG"),
        ("State of Palestine", "PSE"),
        ("Congo (Brazzaville)", "COG"),
        ("Congo (Kinshasa)", "COD"),
        ("Germany", "DEU"),
    ],
)
def test_whr_specific_names(name: str, iso3: str) -> None:
    assert to_iso3(name) == iso3


def test_unmapped_countries_fail_loudly() -> None:
    with pytest.raises(UnmappedCountryError, match="Atlantis"):
        map_countries(["Finland", "Atlantis", "Narnia"])


def test_canonical_name_merges_spellings() -> None:
    assert canonical_name("Swaziland") == canonical_name("Eswatini") == "Eswatini"


def test_complete_cases_drops_only_rows_missing_used_columns() -> None:
    df = pd.DataFrame({"a": [1.0, np.nan, 3.0], "b": [1.0, 2.0, np.nan], "c": [np.nan] * 3})
    assert len(complete_cases(df, ["a"], "test")) == 2
    assert len(complete_cases(df, ["a", "b"], "test")) == 1
    assert len(df) == 3  # input untouched


def _panel(counts: dict[int, tuple[int, int]]) -> pd.DataFrame:
    """year -> (countries, complete countries)."""
    rows = []
    for year, (n, n_complete) in counts.items():
        for i in range(n):
            value = 1.0 if i < n_complete else np.nan
            rows.append(
                {"country": f"c{i}", "year": year, config.TARGET: 5.0} | dict.fromkeys(F, value)
            )
    return pd.DataFrame(rows)


def test_select_latest_year_skips_thin_recent_years() -> None:
    df = _panel({2021: (100, 95), 2022: (100, 85), 2023: (90, 60)})
    chosen = select_latest_year(df, threshold=0.8)
    assert (chosen.year, chosen.n_complete, chosen.max_countries) == (2022, 85, 100)


def test_select_latest_year_uses_latest_when_covered() -> None:
    assert select_latest_year(_panel({2022: (100, 90), 2023: (95, 81)})).year == 2023


def test_select_latest_year_fails_without_coverage() -> None:
    with pytest.raises(ValueError, match="coverage"):
        select_latest_year(_panel({2022: (100, 10)}))


def test_zscore_within_year_removes_year_specific_scale() -> None:
    rng = np.random.default_rng(0)
    x = rng.normal(size=50)
    df = pd.DataFrame({"year": [1] * 50 + [2] * 50, "f": np.r_[2 * x + 1, 0.5 * x - 3]})
    z = zscore_within_year(df, ["f"])
    np.testing.assert_allclose(z["f"].iloc[:50], z["f"].iloc[50:])


def test_find_raw_file_fallback(tmp_path: Path) -> None:
    with pytest.raises(RawDataNotFoundError, match="worldhappiness.report"):
        find_raw_file(tmp_path)
    other = tmp_path / "WHR26_Data.xlsx"
    other.touch()
    assert find_raw_file(tmp_path) == other
    (tmp_path / "another.xlsx").touch()
    with pytest.raises(RawDataNotFoundError, match="several"):
        find_raw_file(tmp_path)
    preferred = tmp_path / config.RAW_FILE.name
    preferred.touch()
    assert find_raw_file(tmp_path) == preferred
