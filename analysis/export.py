"""Write JSON for the static site and a readable model summary for the README."""

from __future__ import annotations

import json
import logging
import math
import re
from pathlib import Path
from typing import Any

import pandas as pd

from analysis import config
from analysis.clean import LatestYear, Units
from analysis.models import CrossSection

log = logging.getLogger(__name__)
T = config.TARGET
F = config.FACTORS


def rounded(obj: Any, ndigits: int = config.FLOAT_DECIMALS) -> Any:
    """Recursively round floats (NaN -> None) so JSON files stay small and valid."""
    if isinstance(obj, float):
        return None if math.isnan(obj) else round(obj, ndigits)
    if isinstance(obj, dict):
        return {str(k): rounded(v, ndigits) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [rounded(v, ndigits) for v in obj]
    if hasattr(obj, "item"):  # numpy scalars
        return rounded(obj.item(), ndigits)
    return obj


def write_json(obj: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(rounded(obj), ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )
    log.info("Wrote %s (%.1f kB)", path.relative_to(config.ROOT), path.stat().st_size / 1024)


def edition_from_filename(name: str) -> str:
    match = re.search(r"WHR[_ -]?(\d{2,4})", name, flags=re.IGNORECASE)
    if not match:
        return config.DEFAULT_EDITION
    year = int(match.group(1))
    return f"World Happiness Report {year + 2000 if year < 100 else year}"


def countries_latest(latest_df: pd.DataFrame, cs: CrossSection) -> list[dict[str, Any]]:
    fitted = cs.data.set_index("country")[["predicted", "residual"]]
    rows = []
    for _, r in latest_df.sort_values(T, ascending=False).iterrows():
        values = {f: r[f] for f in F}
        rows.append(
            {
                "country": r["country"],
                "iso3": r["iso3"],
                "region": r["region"],
                "region_group": r["region_group"],
                T: r[T],
                **values,
                # Position relative to the model sample, in SDs (unit-free for the site).
                "z": {f: (values[f] - cs.means[f]) / cs.stds[f] for f in F},
                "predicted": fitted["predicted"].get(r["country"], math.nan),
                "residual": fitted["residual"].get(r["country"], math.nan),
            }
        )
    return rows


def timeseries(panel: pd.DataFrame) -> dict[str, Any]:
    data = panel.dropna(subset=[T])
    years = sorted(int(y) for y in data["year"].unique())
    world = data.groupby("year")[T].mean()
    countries = {
        country: {int(y): v for y, v in zip(g["year"], g[T], strict=True)}
        for country, g in data.groupby("country")
    }
    meta = data.drop_duplicates("country").set_index("country")
    return {
        "years": years,
        "world": {int(y): v for y, v in world.items()},
        "countries": countries,
        "iso3": meta["iso3"].to_dict(),
        "region_group": meta["region_group"].to_dict(),
    }


def _factor_rows(block: dict[str, Any], vif: dict[str, float] | None) -> list[dict[str, Any]]:
    std = {r["term"]: r for r in block["standardized"]}
    shap = block.get("shapley", {})
    return [
        {
            "factor": f,
            "label": config.FACTOR_LABELS[f],
            "beta": std[f]["coef"],
            "ci_low": std[f]["ci_low"],
            "ci_high": std[f]["ci_high"],
            "p": std[f]["p"],
            "shapley_r2": shap[f]["r2"] if f in shap else None,
            "shapley_share": shap[f]["share"] if f in shap else None,
            "vif": vif[f] if vif else None,
        }
        for f in F
    ]


def importance(summary: dict[str, Any]) -> dict[str, Any]:
    cs, pp, fe = (summary[k] for k in ("cross_section", "panel_pooled", "panel_country_fe"))
    return {
        "key_factors": config.KEY_FACTORS,
        "cross_section": {
            "label": f"Cross-section {cs['year']}",
            "n": cs["n"],
            "r2": cs["r2"],
            "factors": _factor_rows(cs, cs["vif"]),
        },
        "panel": {
            "label": f"Pooled panel {pp['years'][0]}-{pp['years'][-1]} (year FE)",
            "n": pp["n"],
            "r2": pp["r2_within_year"],
            "factors": _factor_rows(pp, None),
        },
        "country_fe": {
            "label": "Within-country (country + year FE)",
            "n": fe["n"],
            "r2": fe["r2_within"],
            "factors": _factor_rows(fe, None),
        },
    }


def model_spec(cs: CrossSection) -> dict[str, Any]:
    """Unstandardized cross-section model, for the what-if simulator."""
    return {
        "year": cs.year,
        "n": int(cs.raw.nobs),
        "r2": float(cs.raw.rsquared),
        "intercept": float(cs.raw.params["const"]),
        "coefficients": {f: float(cs.raw.params[f]) for f in F},
        "means": cs.means.to_dict(),
        "stds": cs.stds.to_dict(),
        "min": cs.data[F].min().to_dict(),
        "max": cs.data[F].max().to_dict(),
        "target": {"min": float(cs.data[T].min()), "max": float(cs.data[T].max())},
        "labels": config.FACTOR_LABELS,
    }


def meta(
    panel: pd.DataFrame,
    raw_name: str,
    latest: LatestYear,
    units: Units,
    summary: dict[str, Any],
) -> dict[str, Any]:
    with_factors = panel.dropna(subset=F, how="all")
    return {
        "title": "World Happiness Report — What Actually Makes Countries Happy?",
        "source": "World Happiness Report, Gallup World Poll",
        "edition": edition_from_filename(raw_name),
        "source_file": raw_name,
        "data_url": config.DATA_URL,
        "repo_url": config.REPO_URL,
        "citation": (
            "Helliwell, J. F., Layard, R., Sachs, J. D., De Neve, J.-E., Aknin, L. B., & "
            "Wang, S. (Eds.). World Happiness Report. Wellbeing Research Centre, "
            "University of Oxford."
        ),
        "factor_units": units,
        "target_label": (
            "Life evaluation (3-year average, 0-10 Cantril ladder)"
            if units == "contribution"
            else "Life ladder (0-10 Cantril ladder)"
        ),
        "year_range": [int(panel["year"].min()), int(panel["year"].max())],
        "factor_year_range": [int(with_factors["year"].min()), int(with_factors["year"].max())],
        "latest_year": latest.year,
        "latest_year_rule": (
            f"Latest year where >= {latest.threshold:.0%} of the largest per-year country "
            f"count ({latest.max_countries}) has complete data on all six factors"
        ),
        "n_countries": int(panel["country"].nunique()),
        "n": {
            "latest_year_complete": latest.n_complete,
            "cross_section": summary["cross_section"]["n"],
            "panel_pooled": summary["panel_pooled"]["n"],
            "panel_country_fe": summary["panel_country_fe"]["n"],
        },
    }


def _fmt_ci(row: dict[str, float]) -> str:
    stars = (
        "***" if row["p"] < 0.001 else "**" if row["p"] < 0.01 else "*" if row["p"] < 0.05 else ""
    )
    return f"{row['coef']:.2f}{stars} [{row['ci_low']:.2f}, {row['ci_high']:.2f}]"


def markdown_summary(summary: dict[str, Any]) -> str:
    cs, pp, fe = (summary[k] for k in ("cross_section", "panel_pooled", "panel_country_fe"))
    by = {
        k: {r["term"]: r for r in summary[k]["standardized"]}
        for k in ("cross_section", "panel_pooled", "panel_country_fe")
    }
    order = sorted(F, key=lambda f: -cs["shapley"][f]["share"])
    lines = [
        "| Factor | Cross-section β [95% CI] | Shapley share of R² | VIF "
        "| Pooled panel β [95% CI] | Within-country β [95% CI] |",
        "|---|---|---|---|---|---|",
    ]
    for f in order:
        lines.append(
            f"| {config.FACTOR_LABELS[f]} | {_fmt_ci(by['cross_section'][f])} "
            f"| {cs['shapley'][f]['share']:.0%} | {cs['vif'][f]:.2f} "
            f"| {_fmt_ci(by['panel_pooled'][f])} | {_fmt_ci(by['panel_country_fe'][f])} |"
        )
    lines += [
        f"| **R²** | {cs['r2']:.3f} | | | {pp['r2_within_year']:.3f} (within-year) "
        f"| {fe['r2_within']:.3f} (within) |",
        f"| **N** | {cs['n']} countries ({cs['year']}) | | | {pp['n']} country-years, "
        f"{pp['n_countries']} countries | {fe['n']} country-years, {fe['n_countries']} countries |",
        "",
        "Standardized betas: SD change in life evaluation per 1 SD change in the factor. "
        "\\* p<0.05, \\*\\* p<0.01, \\*\\*\\* p<0.001. Cross-section SEs are HC1-robust; panel "
        "SEs are clustered by country.",
    ]
    return "\n".join(lines) + "\n"


def write_all(
    panel: pd.DataFrame,
    latest_df: pd.DataFrame,
    cs: CrossSection,
    summary: dict[str, Any],
    eda_summary: dict[str, Any],
    latest: LatestYear,
    units: Units,
    raw_name: str,
) -> None:
    site = config.SITE_DATA_DIR
    write_json(countries_latest(latest_df, cs), site / "countries_latest.json")
    write_json(timeseries(panel), site / "timeseries.json")
    write_json(importance(summary), site / "importance.json")
    write_json(model_spec(cs), site / "model.json")
    write_json(meta(panel, raw_name, latest, units, summary), site / "meta.json")

    write_json(summary, config.REPORTS_DIR / "models_summary.json")
    write_json(eda_summary, config.REPORTS_DIR / "eda_summary.json")
    md = config.REPORTS_DIR / "models_summary.md"
    md.write_text(markdown_summary(summary), encoding="utf-8")
    log.info("Wrote %s", md.relative_to(config.ROOT))
