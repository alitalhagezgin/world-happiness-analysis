"""Single entry point: `python -m analysis.pipeline`."""

from __future__ import annotations

import logging
import sys

import pandas as pd

from analysis import clean, config, eda, load

log = logging.getLogger("analysis")


def setup_logging() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    logging.basicConfig(level=logging.INFO, format="%(levelname)-7s %(message)s", stream=sys.stdout)


def prepare_data() -> tuple[pd.DataFrame, clean.Units, load.RawData]:
    path = load.find_raw_file()
    raw = load.read_raw(path)
    print("\n=== Raw data summary ===\n" + load.summarize_raw(raw) + "\n")

    df, units = clean.normalize_columns(raw.frame)
    df = clean.clean(df)
    log.info("Factor units: %s", units)
    if units == "contribution":
        df = clean.orient_contributions(clean.mask_placeholders(df))
        log.warning(
            "Factors are WHR 'Explained by' contributions, not raw values. Cross-section "
            "results are unaffected (affine transform); panel models use within-year "
            "z-scores. Corruption contribution is sign-flipped (higher = more corruption)."
        )
    log.info(
        "Clean panel: %d rows, %d countries, years %d-%d",
        len(df),
        df["country"].nunique(),
        df["year"].min(),
        df["year"].max(),
    )
    print("\n=== Missingness ===\n" + clean.missingness_report(df).to_string())
    print("\n=== Coverage by year ===\n" + clean.coverage_by_year(df).to_string() + "\n")

    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(config.PROCESSED_FILE, index=False, float_format="%.4f")
    log.info("Wrote %s", config.PROCESSED_FILE.relative_to(config.ROOT))
    return df, units, raw


def main() -> int:
    setup_logging()
    try:
        df, units, raw = prepare_data()
    except load.RawDataNotFoundError as exc:
        log.error("%s", exc)
        return 1
    latest = clean.select_latest_year(df)
    log.info(
        "Latest year with good coverage: %d (N=%d complete of max %d countries/year, "
        "threshold %.0f%%)",
        latest.year,
        latest.n_complete,
        latest.max_countries,
        latest.threshold * 100,
    )

    latest_df = df[df["year"] == latest.year]
    eda.apply_style()
    rankings = eda.latest_rankings(latest_df)
    regions = eda.region_distribution(latest_df)
    corr = eda.correlation_matrix(latest_df)
    trend = eda.world_trend(df)
    bivar = eda.bivariate(latest_df, units)
    print("\n=== Top 3 ===", [r["country"] for r in rankings["top"][:3]])
    print("=== Region medians ===\n" + pd.Series(regions).to_string())
    print("=== Correlation with life_ladder ===\n" + corr[config.TARGET].round(3).to_string())
    print(f"=== {trend['focus_country']} ===", trend["focus"])
    print("=== Bivariate ===\n" + pd.DataFrame(bivar).T.round(3).to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
