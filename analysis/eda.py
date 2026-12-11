"""Exploratory analysis: rankings, regions, correlations, trends and bivariate fits.

Every function returns plain numbers (used in the README and JSON) and, where
relevant, writes a static PNG to reports/figures/.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import statsmodels.api as sm  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

from analysis import config  # noqa: E402
from analysis.clean import Units, complete_cases  # noqa: E402
from analysis.countries import REGION_GROUPS  # noqa: E402

log = logging.getLogger(__name__)
T = config.TARGET


def apply_style() -> None:
    plt.rcParams.update(
        {
            "figure.dpi": 110,
            "savefig.dpi": 160,
            "savefig.bbox": "tight",
            "figure.facecolor": "white",
            "font.family": "sans-serif",
            "font.sans-serif": ["Segoe UI", "Helvetica Neue", "Arial", "DejaVu Sans"],
            "font.size": 10,
            "text.color": config.INK,
            "axes.labelcolor": config.INK_MUTED,
            "axes.edgecolor": config.BASELINE,
            "axes.linewidth": 0.8,
            "axes.grid": True,
            "axes.axisbelow": True,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.titlesize": 11,
            "axes.titleweight": "semibold",
            "axes.titlelocation": "left",
            "grid.color": config.GRID,
            "grid.linewidth": 0.7,
            "xtick.color": config.INK_MUTED,
            "ytick.color": config.INK_MUTED,
            "legend.frameon": False,
            "legend.fontsize": 9,
        }
    )


def axis_label(factor: str, units: Units) -> str:
    label = config.FACTOR_LABELS[factor]
    return label if units == "raw" else f"{label} (WHR contribution)"


def group_style(group: str) -> tuple[str, str]:
    i = REGION_GROUPS.index(group)
    return config.PALETTE[i], config.MARKERS[i]


def _save(fig: plt.Figure, name: str) -> Path:
    config.FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    path = config.FIGURES_DIR / name
    fig.savefig(path)
    plt.close(fig)
    log.info("Wrote %s", path.relative_to(config.ROOT))
    return path


def latest_rankings(latest: pd.DataFrame, n: int = 10) -> dict[str, Any]:
    ranked = complete_cases(latest, [T], "rankings").sort_values(T, ascending=False)
    top, bottom = ranked.head(n), ranked.tail(n)

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharex=True)
    for ax, part, title in [(axes[0], top, f"Top {n}"), (axes[1], bottom, f"Bottom {n}")]:
        part = part.iloc[::-1]
        ax.barh(part["country"], part[T], color=config.PALETTE[0], height=0.7)
        for y, v in enumerate(part[T]):
            ax.text(v + 0.08, y, f"{v:.2f}", va="center", fontsize=8, color=config.INK_MUTED)
        ax.set_title(title)
        ax.grid(axis="y", visible=False)
        ax.set_xlim(0, 8.6)
    axes[0].set_xlabel("Life evaluation (0-10)")
    axes[1].set_xlabel("Life evaluation (0-10)")
    year = int(latest["year"].iloc[0])
    fig.suptitle(
        f"Happiest and least happy countries, {year}", x=0.01, ha="left", fontweight="semibold"
    )
    fig.tight_layout()
    _save(fig, "top_bottom.png")

    cols = ["country", "region", T]
    return {
        "top": top[cols].round(3).to_dict("records"),
        "bottom": bottom[cols].round(3).to_dict("records"),
    }


def region_distribution(latest: pd.DataFrame) -> dict[str, float]:
    data = complete_cases(latest, [T], "region distribution")
    order = data.groupby("region")[T].median().sort_values()
    fig, ax = plt.subplots(figsize=(8, 4.6))
    groups = [data.loc[data["region"] == r, T].to_numpy() for r in order.index]
    ax.boxplot(
        groups,
        orientation="horizontal",
        widths=0.55,
        patch_artist=True,
        showfliers=False,
        boxprops={"facecolor": "#cce3fd", "edgecolor": config.PALETTE[0]},
        medianprops={"color": config.PALETTE[0], "linewidth": 2},
        whiskerprops={"color": config.BASELINE},
        capprops={"color": config.BASELINE},
    )
    rng = np.random.default_rng(config.SEED)
    for i, g in enumerate(groups, start=1):
        ax.scatter(
            g,
            i + rng.uniform(-0.15, 0.15, len(g)),
            s=10,
            color=config.INK_MUTED,
            alpha=0.6,
            zorder=3,
            linewidths=0,
        )
    ax.set_yticks(range(1, len(order) + 1), order.index)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Life evaluation (0-10)")
    ax.set_title(f"Life evaluation by region, {int(latest['year'].iloc[0])}")
    _save(fig, "region_distribution.png")
    return order.round(3).to_dict()


def correlation_matrix(latest: pd.DataFrame) -> pd.DataFrame:
    cols = [T, *config.FACTORS]
    data = complete_cases(latest, cols, "correlation matrix")
    corr = data[cols].corr()
    labels = ["Life evaluation", *[config.FACTOR_LABELS[f] for f in config.FACTORS]]

    cmap = LinearSegmentedColormap.from_list("div", list(config.DIVERGING))
    fig, ax = plt.subplots(figsize=(7, 6))
    mask = np.triu(np.ones_like(corr, dtype=bool), k=0)
    shown = np.ma.array(corr.to_numpy(), mask=mask)
    im = ax.imshow(shown, cmap=cmap, vmin=-1, vmax=1)
    for i in range(len(cols)):
        for j in range(i):
            v = corr.iloc[i, j]
            ax.text(
                j,
                i,
                f"{v:.2f}",
                ha="center",
                va="center",
                fontsize=8.5,
                color="white" if abs(v) > 0.6 else config.INK,
            )
    ax.set_xticks(range(len(cols) - 1), labels[:-1], rotation=40, ha="right")
    ax.set_yticks(range(1, len(cols)), labels[1:])
    ax.set_xlim(-0.5, len(cols) - 1.5)
    ax.set_ylim(len(cols) - 0.5, 0.5)
    ax.grid(False)
    for spine in ax.spines.values():
        spine.set_visible(False)
    fig.colorbar(im, ax=ax, shrink=0.7, label="Pearson r")
    ax.set_title(f"Correlations, {int(latest['year'].iloc[0])} (N={len(data)})")
    _save(fig, "correlation_matrix.png")
    return corr


def world_trend(panel: pd.DataFrame, focus_iso3: str = config.FOCUS_ISO3) -> dict[str, Any]:
    """World mean life evaluation by year, and the focus country against it."""
    data = complete_cases(panel, [T], "world trend")
    by_year = data.groupby("year")[T]
    world = pd.DataFrame(
        {
            "mean": by_year.mean(),
            "p25": by_year.quantile(0.25),
            "p75": by_year.quantile(0.75),
            "n": by_year.size(),
        }
    )
    focus = data[data["iso3"] == focus_iso3].set_index("year")[T]
    focus_name = data.loc[data["iso3"] == focus_iso3, "country"].iloc[0]

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.fill_between(
        world.index,
        world["p25"],
        world["p75"],
        color="#cce3fd",
        linewidth=0,
        label="Middle 50% of countries",
    )
    ax.plot(
        world.index,
        world["mean"],
        color=config.PALETTE[0],
        lw=2,
        marker="o",
        ms=4,
        label="World mean",
    )
    ax.plot(
        focus.index,
        focus.to_numpy(),
        color=config.PALETTE[1],
        lw=2,
        marker="o",
        ms=4,
        label=focus_name,
    )
    for series, name in [(world["mean"], "World mean"), (focus, focus_name)]:
        ax.annotate(
            f"{name} {series.iloc[-1]:.2f}",
            (series.index[-1], series.iloc[-1]),
            xytext=(6, 0),
            textcoords="offset points",
            va="center",
            fontsize=9,
            color=config.INK,
        )
    ax.set_ylabel("Life evaluation (0-10)")
    ax.set_xlim(world.index.min() - 0.3, world.index.max() + 2.2)
    ax.set_xticks(range(int(world.index.min()), int(world.index.max()) + 1, 2))
    ax.legend(loc="lower left")
    ax.set_title(f"{focus_name} vs the world average")
    _save(fig, "world_trend.png")
    return {
        "world": world.round(3).reset_index().to_dict("records"),
        "focus_country": focus_name,
        "focus": {int(k): round(float(v), 3) for k, v in focus.items()},
    }


def bivariate(latest: pd.DataFrame, units: Units) -> dict[str, dict[str, float]]:
    """Scatter + OLS line of life evaluation against each key factor."""
    results: dict[str, dict[str, float]] = {}
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.3), sharey=True)
    for ax, factor in zip(axes, config.KEY_FACTORS, strict=True):
        data = complete_cases(latest, [T, factor], f"bivariate {factor}")
        fit = sm.OLS(data[T], sm.add_constant(data[factor])).fit()
        r = float(np.corrcoef(data[factor], data[T])[0, 1])
        results[factor] = {
            "r": r,
            "r2": float(fit.rsquared),
            "slope": float(fit.params[factor]),
            "n": int(fit.nobs),
        }
        for group in REGION_GROUPS:
            sub = data[data["region_group"] == group]
            color, marker = group_style(group)
            ax.scatter(
                sub[factor],
                sub[T],
                s=26,
                color=color,
                marker=marker,
                alpha=0.85,
                edgecolors="white",
                linewidths=0.6,
                label=group,
            )
        xs = np.linspace(data[factor].min(), data[factor].max(), 50)
        ax.plot(xs, fit.params["const"] + fit.params[factor] * xs, color=config.INK, lw=1.5)
        ax.set_title(
            f"r = {r:.2f}   R² = {fit.rsquared:.2f}   (N={int(fit.nobs)})",
            fontsize=10,
            fontweight="normal",
        )
        ax.set_xlabel(axis_label(factor, units))
    axes[0].set_ylabel("Life evaluation (0-10)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, bbox_to_anchor=(0.5, -0.1))
    fig.suptitle(
        f"Money vs health vs freedom, {int(latest['year'].iloc[0])}",
        x=0.01,
        ha="left",
        fontweight="semibold",
    )
    fig.tight_layout()
    _save(fig, "bivariate.png")
    return results


MODEL_SERIES = [
    ("cross_section", "Cross-section (latest year)"),
    ("panel_pooled", "Pooled panel, year FE"),
    ("panel_country_fe", "Within-country (two-way FE)"),
]


def importance_figure(summary: dict[str, Any]) -> None:
    """Standardized betas with 95% CIs, and each factor's Shapley share of R²."""
    cs = summary["cross_section"]
    order = sorted(config.FACTORS, key=lambda f: cs["shapley"][f]["share"])
    labels = [config.FACTOR_LABELS[f] for f in order]
    y = np.arange(len(order))

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(12, 4.8), sharey=True, gridspec_kw={"width_ratios": [1.4, 1]}
    )
    offsets = [0.26, 0.0, -0.26]
    for (key, name), off, color in zip(MODEL_SERIES, offsets, config.PALETTE, strict=False):
        rows = {r["term"]: r for r in summary[key]["standardized"]}
        est = np.array([rows[f]["coef"] for f in order])
        lo = est - np.array([rows[f]["ci_low"] for f in order])
        hi = np.array([rows[f]["ci_high"] for f in order]) - est
        ax1.errorbar(
            est,
            y + off,
            xerr=[lo, hi],
            fmt="o",
            ms=6,
            color=color,
            ecolor=color,
            elinewidth=1.4,
            capsize=0,
            label=name,
        )
    ax1.axvline(0, color=config.BASELINE, lw=1)
    ax1.set_yticks(y, labels)
    ax1.grid(axis="y", visible=False)
    ax1.set_xlabel("Standardized beta (SD change in life evaluation per 1 SD of factor)")
    ax1.set_title("Standardized coefficients with 95% CIs")
    ax1.legend(loc="lower right", fontsize=8)

    shares_cs = [cs["shapley"][f]["share"] * 100 for f in order]
    shares_pp = [summary["panel_pooled"]["shapley"][f]["share"] * 100 for f in order]
    ax2.barh(y + 0.19, shares_cs, height=0.36, color=config.PALETTE[0], label="Cross-section")
    ax2.barh(y - 0.19, shares_pp, height=0.36, color=config.PALETTE[1], label="Pooled panel")
    for yy, v in zip(y + 0.19, shares_cs, strict=True):
        ax2.text(v + 0.8, yy, f"{v:.0f}%", va="center", fontsize=8, color=config.INK)
    ax2.set_xlabel("Share of explained variance (Shapley R², %)")
    ax2.set_title(f"Relative importance (R² = {cs['r2']:.2f}, N = {cs['n']})")
    ax2.grid(axis="y", visible=False)
    ax2.legend(loc="lower right", fontsize=8)
    fig.tight_layout()
    _save(fig, "importance.png")


def residuals_figure(data: pd.DataFrame, n_labels: int = 5) -> None:
    """Residual vs fitted for the cross-section model, extremes labelled."""
    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.axhline(0, color=config.BASELINE, lw=1)
    ax.scatter(
        data["predicted"],
        data["residual"],
        s=24,
        color=config.PALETTE[0],
        edgecolors="white",
        linewidths=0.6,
    )
    ranked = data.sort_values("residual")
    for _, row in pd.concat([ranked.head(n_labels), ranked.tail(n_labels)]).iterrows():
        ax.annotate(
            row["country"],
            (row["predicted"], row["residual"]),
            xytext=(5, 0),
            textcoords="offset points",
            fontsize=8,
            va="center",
            color=config.INK,
        )
    ax.set_xlabel("Predicted life evaluation")
    ax.set_ylabel("Residual (actual - predicted)")
    ax.set_title("Who is happier (or less happy) than the model predicts?")
    _save(fig, "residuals.png")
