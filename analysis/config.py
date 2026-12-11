"""Project-wide constants: paths, column names and analysis settings."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
RAW_FILE = RAW_DIR / "whr_table_2_1.xlsx"
PROCESSED_DIR = ROOT / "data" / "processed"
PROCESSED_FILE = PROCESSED_DIR / "whr_clean.csv"
FIGURES_DIR = ROOT / "reports" / "figures"
REPORTS_DIR = ROOT / "reports"
SITE_DATA_DIR = ROOT / "site" / "public" / "data"

DATA_HELP = (
    "Download it from https://worldhappiness.report/data/ -> World Happiness Report 2024 -> "
    '"Data for Table 2.1" and save it as data/raw/whr_table_2_1.xlsx.'
)

TARGET = "life_ladder"
FACTORS: list[str] = [
    "log_gdp_per_capita",
    "social_support",
    "healthy_life_expectancy",
    "freedom_to_make_life_choices",
    "generosity",
    "perceptions_of_corruption",
]
FACTOR_LABELS: dict[str, str] = {
    "log_gdp_per_capita": "GDP per capita (log)",
    "social_support": "Social support",
    "healthy_life_expectancy": "Healthy life expectancy",
    "freedom_to_make_life_choices": "Freedom",
    "generosity": "Generosity",
    "perceptions_of_corruption": "Perceived corruption",
}
# The three headline factors of the "money vs health vs freedom" question.
KEY_FACTORS: list[str] = [
    "log_gdp_per_capita",
    "healthy_life_expectancy",
    "freedom_to_make_life_choices",
]

# Header aliases, compared after normalisation to snake_case. Anything not listed
# is still snake_cased, so small naming differences between editions are tolerated.
COLUMN_ALIASES: dict[str, str] = {
    "country_name": "country",
    "country": "country",
    "year": "year",
    "life_ladder": "life_ladder",
    "life_evaluation": "life_ladder",
    "life_evaluation_3_year_average": "life_ladder",
    "ladder_score": "life_ladder",
    "log_gdp_per_capita": "log_gdp_per_capita",
    "logged_gdp_per_capita": "log_gdp_per_capita",
    "social_support": "social_support",
    "healthy_life_expectancy": "healthy_life_expectancy",
    "healthy_life_expectancy_at_birth": "healthy_life_expectancy",
    "freedom_to_make_life_choices": "freedom_to_make_life_choices",
    "generosity": "generosity",
    "perceptions_of_corruption": "perceptions_of_corruption",
}
# Prefix used by WHR ranking files ("Explained by: Log GDP per capita").
CONTRIBUTION_PREFIX = "explained_by_"

# A year counts as "good coverage" if at least this share of the largest per-year
# country count has complete data on all six factors.
COVERAGE_THRESHOLD = 0.80

FOCUS_ISO3 = "TUR"  # country highlighted against the world average
FLOAT_DECIMALS = 3
SEED = 42

# Reference data-viz palette (validated categorical order; see README "Design").
PALETTE: list[str] = [
    "#257de0",
    "#f47230",
    "#00b894",
    "#f2a600",
    "#ee7fac",
    "#008a17",
    "#6a4ce2",
    "#ec4647",
]
INK = "#191919"
INK_MUTED = "#666666"
GRID = "#e7e7e7"
BASELINE = "#c2c2c2"
NEUTRAL = "#9c9c9c"
DIVERGING = ("#1757ac", "#efefef", "#c4302f")  # blue <-> gray <-> red
MARKERS: list[str] = ["o", "s", "D", "^", "v", "P", "X", "*"]

REPO_URL = "https://github.com/alitalhagezgin/world-happiness-analysis"
SITE_URL = "https://alitalhagezgin.github.io/world-happiness-analysis/"
DATA_URL = "https://worldhappiness.report/data/"
DEFAULT_EDITION = "World Happiness Report 2024"
