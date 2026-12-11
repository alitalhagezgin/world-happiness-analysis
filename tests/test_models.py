from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from analysis import config
from analysis.export import markdown_summary, rounded
from analysis.models import (
    fit_country_fe,
    fit_cross_section,
    fit_pooled_panel,
    r_squared,
    shapley_r2,
    summarize,
)

F = config.FACTORS
T = config.TARGET
TRUE_COEFS = np.array([0.8, 1.5, 0.05, 2.0, 0.3, -0.6])


def synthetic(n: int = 400, noise: float = 0.0, seed: int = 1, year: int = 2023) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    cov = np.eye(6) + 0.3  # correlated predictors, like the real factors
    x = rng.multivariate_normal(np.zeros(6), cov, size=n) * [1, 0.1, 5, 0.1, 0.2, 0.2]
    y = 3 + x @ TRUE_COEFS + noise * rng.normal(size=n)
    df = pd.DataFrame(x, columns=F)
    df[T] = y
    df["year"] = year
    df["country"] = [f"c{i}" for i in range(n)]
    df["region"] = "Western Europe"
    return df


def test_standardized_model_reproduces_known_betas() -> None:
    df = synthetic(noise=0.0)
    cs = fit_cross_section(df)
    expected = TRUE_COEFS * df[F].std().to_numpy() / df[T].std()
    np.testing.assert_allclose(cs.std.params[F].to_numpy(), expected, atol=1e-8)
    np.testing.assert_allclose(cs.raw.params[F].to_numpy(), TRUE_COEFS, atol=1e-8)
    assert cs.raw.params["const"] == pytest.approx(3.0)
    assert cs.std.rsquared == pytest.approx(1.0)


def test_standardized_betas_invariant_to_affine_rescaling() -> None:
    """Why WHR 'Explained by' contributions give the same betas as raw factors."""
    df = synthetic(noise=0.5)
    scaled = df.copy()
    scaled[F] = 0.37 * (scaled[F] - scaled[F].min())
    a, b = fit_cross_section(df), fit_cross_section(scaled)
    np.testing.assert_allclose(a.std.params[F], b.std.params[F], atol=1e-10)
    assert a.shapley == pytest.approx(b.shapley)


def test_shapley_shares_sum_to_r2() -> None:
    df = synthetic(noise=1.0)
    values = shapley_r2(df, T, F)
    full = r_squared(df[T].to_numpy(), df[F].to_numpy())
    assert sum(values.values()) == pytest.approx(full, abs=1e-12)
    assert all(v >= -1e-12 for v in values.values())


def test_shapley_matches_known_case_for_uncorrelated_predictors() -> None:
    """With orthogonal predictors each Shapley value equals its own bivariate R²."""
    rng = np.random.default_rng(3)
    x = rng.normal(size=(500, 2))
    x = np.linalg.qr(x - x.mean(0))[0] * np.sqrt(500)
    df = pd.DataFrame(x, columns=["a", "b"])
    df["y"] = 2 * df["a"] + df["b"] + rng.normal(size=500)
    values = shapley_r2(df, "y", ["a", "b"])
    assert values["a"] == pytest.approx(r_squared(df["y"].to_numpy(), df[["a"]].to_numpy()))
    assert values["b"] == pytest.approx(r_squared(df["y"].to_numpy(), df[["b"]].to_numpy()))


def test_panel_models_and_summary_export() -> None:
    years = [synthetic(n=60, noise=0.3, seed=s, year=2019 + s) for s in range(4)]
    panel = pd.concat(years, ignore_index=True)
    cs = fit_cross_section(years[-1])
    pooled = fit_pooled_panel(panel, "raw")
    fe = fit_country_fe(panel, "raw")
    assert pooled.n == 240 and pooled.years == [2019, 2020, 2021, 2022]
    assert fe.n_countries == 60
    summary = summarize(cs, pooled, fe, "raw")
    shares = [v["share"] for v in summary["cross_section"]["shapley"].values()]
    assert sum(shares) == pytest.approx(1.0)
    json.dumps(rounded(summary))  # serialisable, no NaN
    assert "| **N** |" in markdown_summary(summary)


def test_rounded_handles_nan_and_numpy() -> None:
    assert rounded({"a": np.float64(1.23456), "b": float("nan"), "c": [np.int64(2)]}) == {
        "a": 1.235,
        "b": None,
        "c": [2],
    }
