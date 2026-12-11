"""Regression models: which factor matters most for life evaluations?

1. Cross-section (latest year): OLS on raw and z-scored variables, VIF, Shapley R²
   decomposition, residual diagnostics.
2. Pooled panel (all years with factors): year fixed effects, SEs clustered by country.
3. Two-way fixed effects (country + year): the within-country relationship.

Cross-section SEs are heteroskedasticity-robust (HC1).
"""

from __future__ import annotations

import itertools
import logging
import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.regression.linear_model import RegressionResultsWrapper
from statsmodels.stats.outliers_influence import variance_inflation_factor

from analysis import config
from analysis.clean import Units, complete_cases, zscore_within_year

log = logging.getLogger(__name__)
T = config.TARGET
F = config.FACTORS


def zscore(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    out = df.copy()
    out[columns] = (out[columns] - out[columns].mean()) / out[columns].std(ddof=1)
    return out


def r_squared(y: np.ndarray, x: np.ndarray | None) -> float:
    """R² of an OLS fit with intercept (x may be None or have zero columns)."""
    resid = y - y.mean()
    if x is not None and x.shape[1] > 0:
        design = np.column_stack([np.ones(len(y)), x])
        beta, *_ = np.linalg.lstsq(design, y, rcond=None)
        resid = y - design @ beta
    return 1.0 - float(resid @ resid) / float(((y - y.mean()) ** 2).sum())


def shapley_r2(df: pd.DataFrame, target: str, predictors: list[str]) -> dict[str, float]:
    """Shapley decomposition of R² (= general dominance weights).

    Each predictor's value is its average marginal R² gain over all 2^(k-1) subsets of
    the other predictors, weighted by |S|!(k-|S|-1)!/k!. The values sum to the full R².
    """
    y = df[target].to_numpy(float)
    x = df[predictors].to_numpy(float)
    k = len(predictors)
    cache: dict[tuple[int, ...], float] = {}

    def r2(subset: tuple[int, ...]) -> float:
        if subset not in cache:
            cache[subset] = r_squared(y, x[:, list(subset)]) if subset else 0.0
        return cache[subset]

    values: dict[str, float] = {}
    for i, name in enumerate(predictors):
        others = [j for j in range(k) if j != i]
        total = 0.0
        for size in range(k):
            weight = math.factorial(size) * math.factorial(k - size - 1) / math.factorial(k)
            for subset in itertools.combinations(others, size):
                total += weight * (r2(tuple(sorted((*subset, i)))) - r2(subset))
        values[name] = total
    return values


def coef_table(fit: RegressionResultsWrapper, terms: list[str]) -> list[dict[str, float | str]]:
    ci = fit.conf_int(alpha=0.05)
    return [
        {
            "term": t,
            "coef": float(fit.params[t]),
            "se": float(fit.bse[t]),
            "ci_low": float(ci.loc[t, 0]),
            "ci_high": float(ci.loc[t, 1]),
            "p": float(fit.pvalues[t]),
        }
        for t in terms
    ]


def vif(df: pd.DataFrame, predictors: list[str]) -> dict[str, float]:
    design = sm.add_constant(df[predictors]).to_numpy(float)
    return {p: float(variance_inflation_factor(design, i + 1)) for i, p in enumerate(predictors)}


@dataclass
class CrossSection:
    year: int
    data: pd.DataFrame
    raw: RegressionResultsWrapper
    std: RegressionResultsWrapper
    vif: dict[str, float]
    shapley: dict[str, float]
    collinearity: dict[str, float]
    means: pd.Series = field(repr=False)
    stds: pd.Series = field(repr=False)


def fit_cross_section(latest: pd.DataFrame) -> CrossSection:
    data = complete_cases(latest, [T, *F], "cross-section OLS").copy()
    raw = sm.OLS(data[T], sm.add_constant(data[F])).fit(cov_type="HC1")
    z = zscore(data, [T, *F])
    std = sm.OLS(z[T], sm.add_constant(z[F])).fit(cov_type="HC1")
    data["predicted"] = raw.fittedvalues
    data["residual"] = raw.resid

    # GDP and healthy life expectancy carry overlapping information: show how each one's
    # standardized beta changes when the other is left out of the model.
    gdp, hle = "log_gdp_per_capita", "healthy_life_expectancy"
    without = {}
    for drop, keep in [(hle, gdp), (gdp, hle)]:
        cols = [c for c in F if c != drop]
        without[keep] = float(sm.OLS(z[T], sm.add_constant(z[cols])).fit().params[keep])
    collinearity = {
        "r_gdp_hle": float(data[gdp].corr(data[hle])),
        "beta_gdp_without_hle": without[gdp],
        "beta_hle_without_gdp": without[hle],
        "r2_without_gdp": r_squared(z[T].to_numpy(), z[[c for c in F if c != gdp]].to_numpy()),
        "r2_without_hle": r_squared(z[T].to_numpy(), z[[c for c in F if c != hle]].to_numpy()),
    }
    return CrossSection(
        year=int(data["year"].iloc[0]),
        data=data,
        raw=raw,
        std=std,
        vif=vif(data, F),
        shapley=shapley_r2(z, T, F),
        collinearity=collinearity,
        means=data[F].mean(),
        stds=data[F].std(ddof=1),
    )


@dataclass
class PanelFit:
    name: str
    fit: RegressionResultsWrapper
    n: int
    n_countries: int
    years: list[int]
    r2_within: float
    shapley: dict[str, float] | None = None


def _panel_frame(panel: pd.DataFrame, units: Units, label: str) -> pd.DataFrame:
    """Complete cases, factors made comparable across years, then pooled z-scores.

    With WHR contribution data each year has its own scale, so factors are first
    standardised within year (this recovers within-year z-scores of the raw factors).
    """
    data = complete_cases(panel, [T, *F], label)
    if units == "contribution":
        data = zscore_within_year(data, F)
    return zscore(data, [T, *F])


def _dummies(series: pd.Series, prefix: str) -> pd.DataFrame:
    return pd.get_dummies(series.astype(str), prefix=prefix, drop_first=True, dtype=float)


def _demean(df: pd.DataFrame, columns: list[str], by: str) -> pd.DataFrame:
    out = df.copy()
    out[columns] = out[columns] - out.groupby(by)[columns].transform("mean")
    return out


def fit_pooled_panel(panel: pd.DataFrame, units: Units) -> PanelFit:
    """life_ladder ~ six factors + year FE, SEs clustered by country (standardized)."""
    data = _panel_frame(panel, units, "pooled panel (year FE)")
    design = sm.add_constant(pd.concat([data[F], _dummies(data["year"], "y")], axis=1))
    groups = pd.factorize(data["country"])[0]
    fit = sm.OLS(data[T], design).fit(cov_type="cluster", cov_kwds={"groups": groups})
    within_year = _demean(data, [T, *F], "year")
    return PanelFit(
        name="Pooled panel, year fixed effects",
        fit=fit,
        n=int(fit.nobs),
        n_countries=data["country"].nunique(),
        years=sorted(int(y) for y in data["year"].unique()),
        r2_within=r_squared(within_year[T].to_numpy(), within_year[F].to_numpy()),
        shapley=shapley_r2(within_year, T, F),
    )


def fit_country_fe(panel: pd.DataFrame, units: Units) -> PanelFit:
    """Two-way FE: does a country get happier when its own factors improve?

    Uses the same pooled z-scores as the pooled model, so coefficients are directly
    comparable: SDs of life evaluation per (pooled) SD of each factor.
    """
    data = _panel_frame(panel, units, "country fixed effects")
    multi_year = data.groupby("country")["year"].transform("size") > 1
    data = data[multi_year]
    design = sm.add_constant(
        pd.concat([data[F], _dummies(data["year"], "y"), _dummies(data["country"], "c")], axis=1)
    )
    groups = pd.factorize(data["country"])[0]
    fit = sm.OLS(data[T], design).fit(cov_type="cluster", cov_kwds={"groups": groups})
    within = _demean(_demean(data, [T, *F], "country"), [T, *F], "year")
    return PanelFit(
        name="Two-way fixed effects (country + year)",
        fit=fit,
        n=int(fit.nobs),
        n_countries=data["country"].nunique(),
        years=sorted(int(y) for y in data["year"].unique()),
        r2_within=r_squared(within[T].to_numpy(), within[F].to_numpy()),
    )


def residual_extremes(cs: CrossSection, n: int = 5) -> dict[str, list[dict[str, Any]]]:
    cols = ["country", "region", T, "predicted", "residual"]
    ranked = cs.data.sort_values("residual")
    return {
        "over": ranked.tail(n).iloc[::-1][cols].round(3).to_dict("records"),
        "under": ranked.head(n)[cols].round(3).to_dict("records"),
    }


def summarize(cs: CrossSection, pooled: PanelFit, fe: PanelFit, units: Units) -> dict[str, Any]:
    """Everything the README, JSON exports and site need, as plain Python types."""
    r2 = float(cs.std.rsquared)
    return {
        "units": units,
        "cross_section": {
            "year": cs.year,
            "n": int(cs.raw.nobs),
            "r2": r2,
            "adj_r2": float(cs.raw.rsquared_adj),
            "se_type": "HC1 (heteroskedasticity-robust)",
            "intercept": float(cs.raw.params["const"]),
            "coefficients": coef_table(cs.raw, F),
            "standardized": coef_table(cs.std, F),
            "vif": cs.vif,
            "shapley": {f: {"r2": v, "share": v / r2} for f, v in cs.shapley.items()},
            "collinearity": cs.collinearity,
            "residuals": residual_extremes(cs),
        },
        "panel_pooled": {
            "n": pooled.n,
            "n_countries": pooled.n_countries,
            "years": pooled.years,
            "r2": float(pooled.fit.rsquared),
            "r2_within_year": pooled.r2_within,
            "se_type": "clustered by country",
            "standardized": coef_table(pooled.fit, F),
            "shapley": {
                f: {"r2": v, "share": v / pooled.r2_within}
                for f, v in (pooled.shapley or {}).items()
            },
        },
        "panel_country_fe": {
            "n": fe.n,
            "n_countries": fe.n_countries,
            "years": fe.years,
            "r2": float(fe.fit.rsquared),
            "r2_within": fe.r2_within,
            "se_type": "clustered by country",
            "standardized": coef_table(fe.fit, F),
        },
    }
