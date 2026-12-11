# World Happiness Report: What Actually Makes Countries Happy?

**Live demo:** <https://alitalhagezgin.github.io/world-happiness-analysis/> _(available once GitHub Pages is enabled, see [Deployment](#deployment))_

Why do people in Finland rate their lives about 7.8 out of 10, while people in Afghanistan rate theirs about 1.4? This project uses World Happiness Report data to compare the three explanations people reach for first: **money** (GDP per capita), **health** (healthy life expectancy) and **freedom** (freedom to make life choices), alongside social support, generosity and perceived corruption. It fits regressions to measure **which factor matters most**. It also asks a harder question: does a country get happier when its *own* economy grows?

![Money vs health vs freedom](reports/figures/bivariate.png)

## Key findings

All numbers come from the latest-year cross-section (2025, **N = 144 countries**, R² = 0.83) unless stated otherwise.

1. **On their own, all three predict happiness, and money predicts it best.** Bivariate correlations with life evaluation are r = 0.80 for GDP (R² = 0.64), 0.68 for healthy life expectancy (R² = 0.46) and 0.64 for freedom (R² = 0.41).
2. **Holding the other factors fixed, social support matters most, and freedom beats money and health.** Standardized betas: social support **0.40**, freedom **0.29**, GDP **0.23**, healthy life expectancy **0.17**. Generosity (−0.01) and perceived corruption (−0.05) add little once the others are in the model.
3. **Splitting the explained variance fairly (Shapley R²) puts social support at 32%, GDP 27%, freedom 20% and health 17%.** GDP's large share but smaller beta reflects the variance it shares with health and social support.
4. **GDP and health overlap.** They correlate at r = 0.74 (VIF for GDP 3.9). Drop health from the model and GDP's beta rises from 0.23 to 0.35. Drop GDP and health's beta rises from 0.17 to 0.27. Either way R² barely moves (0.83 → 0.82), so the data cannot cleanly tell the two apart.
5. **Rich countries are happier, but getting richer barely registers within a country.** In the pooled 2019–2025 panel with year fixed effects (1,008 country-years), the ranking holds: social support 0.36, GDP 0.26, freedom 0.25, health 0.15. Add country fixed effects, which compare each country only with itself over time, and GDP's beta falls to **0.03 [−0.19, 0.25]**. Social support stays strong at **0.46**.

The ranking itself: Finland (7.76), Iceland (7.54) and Denmark (7.54) top the 2025 list, and Afghanistan (1.45) is last. Türkiye fell from 5.50 (2016) to 4.61 (2022), then recovered to 5.30 in 2025, still below the world mean of 5.65.

![What matters most](reports/figures/importance.png)

### Model summary

| Factor | Cross-section β [95% CI] | Shapley share of R² | VIF | Pooled panel β [95% CI] | Within-country β [95% CI] |
|---|---|---|---|---|---|
| Social support | 0.40*** [0.28, 0.52] | 32% | 2.60 | 0.36*** [0.24, 0.48] | 0.46*** [0.32, 0.60] |
| GDP per capita (log) | 0.23** [0.06, 0.40] | 27% | 3.90 | 0.26** [0.10, 0.42] | 0.03 [-0.19, 0.25] |
| Freedom | 0.29*** [0.20, 0.37] | 20% | 1.35 | 0.25*** [0.16, 0.33] | 0.11* [0.03, 0.19] |
| Healthy life expectancy | 0.17* [0.04, 0.31] | 17% | 2.50 | 0.15* [0.00, 0.30] | -0.08* [-0.15, -0.02] |
| Perceived corruption | -0.05 [-0.12, 0.03] | 5% | 1.44 | -0.09* [-0.16, -0.01] | -0.11 [-0.25, 0.02] |
| Generosity | -0.01 [-0.08, 0.05] | 0% | 1.09 | 0.03 [-0.04, 0.11] | 0.03 [-0.05, 0.11] |
| **R²** | 0.832 | | | 0.795 (within-year) | 0.356 (within) |
| **N** | 144 countries (2025) | | | 1008 country-years, 156 countries | 1005 country-years, 153 countries |

Standardized betas: SD change in life evaluation per 1 SD change in the factor. \* p<0.05, \*\* p<0.01, \*\*\* p<0.001. Cross-section SEs are HC1-robust; panel SEs are clustered by country. Regenerated on every run in [reports/models_summary.md](reports/models_summary.md).

![Residuals](reports/figures/residuals.png)

The model over-predicts Botswana (−1.44), Sri Lanka (−1.41) and Hong Kong (−1.12). It under-predicts Pakistan (+1.02), Guatemala (+0.90) and Costa Rica (+0.82): these countries are happier than their factors suggest.

## Correlation is not causation

These are associations between countries. Happier populations may be healthier and more productive as much as the reverse, and culture, institutions and conflict drive several factors at once. The within-country result (finding 5) is a reminder: the cross-country GDP gap does **not** tell you what a given country gains by growing. The site's what-if simulator carries the same warning.

## Methodology

- **Latest year.** The pipeline picks the most recent year in which at least 80% of the largest per-year country count has complete data on all six factors. That is **2025**: 144 complete of a maximum of 158 countries per year.
- **Missing data.** Nothing is dropped globally. Each analysis drops rows missing the columns it uses and logs how many it keeps.
- **Standardization.** Variables are z-scored, so betas read as "SD of happiness per SD of factor" and can be compared across factors measured in different units.
- **Collinearity.** Variance inflation factors for every predictor (all below 4), plus a leave-one-out check on GDP vs healthy life expectancy.
- **Dominance analysis (Shapley R²).** The R² is computed for all 2⁶ = 64 subsets of predictors. Each factor's share is its average marginal R² gain over every order of entry, and the shares sum exactly to the full R² (tested).
- **Panel models.** A pooled panel with year fixed effects, and a two-way fixed-effects model (country + year). Standard errors are clustered by country in both.
- **Diagnostics.** A residual-vs-fitted plot, and the largest over- and under-performers.

### About the data file used in this run

The pipeline was designed for the **WHR 2024 "Data for Table 2.1"** panel, which has raw factor values. This run used the newer **WHR 2026 "Data for Figure 2.1"** file. It differs in three ways, which the code detects and handles:

- **Factors are WHR's "Explained by" contributions.** Each one is that edition's coefficient × (factor − lowest country's value), a linear rescaling of the raw factor within a year. Standardized betas, R², Shapley shares, VIFs and correlations are therefore identical to using raw values; a unit test checks this invariance.
- **The scale changes between editions.** Panel models therefore z-score each factor within each year first, which recovers the within-year z-scores of the raw factors. They measure a country's *relative position*. The corruption contribution is sign-flipped so that higher means more corruption.
- **Factors cover 2019–2025 only**, and happiness is a three-year rolling average. Within-country estimates rely on slow, overlapping variation and should be read with caution. One data artifact is also handled: from 2021, Venezuela's GDP contribution is a placeholder zero, so it is treated as missing.

Drop the Table 2.1 file into `data/raw/` and everything reruns on raw values with no code changes.

## Reproduce it

Requires Python 3.11+, Node 22+ and `make`.

1. Download the data: <https://worldhappiness.report/data/> → **World Happiness Report 2024** → **"Data for Table 2.1"**. Save it as `data/raw/whr_table_2_1.xlsx`. If that name is missing, the pipeline uses the single `.xlsx` in `data/raw/`.
2. Set up and run:

```bash
make setup      # virtualenv + Python deps + site deps
make analyze    # python -m analysis.pipeline: figures, models, JSON for the site
make test       # pytest
make site-dev   # local site at http://localhost:5173/world-happiness-analysis/
make site-build # production build in site/dist
```

The single entry point is `python -m analysis.pipeline`. It prints a raw-data summary, the missingness report, coverage per year, the chosen year and N for every model.

## Tech stack

- **Analysis:** Python, pandas, statsmodels (OLS, robust and clustered SEs, VIF), NumPy (Shapley R²), matplotlib, pycountry
- **Quality:** pytest, ruff
- **Site:** React, TypeScript, Vite, plotly.js (light/dark aware, no backend)
- **CI/CD:** GitHub Actions → GitHub Pages

## Project structure

```
world-happiness-analysis/
├── analysis/                 # Python package
│   ├── config.py             # paths, column names, settings
│   ├── load.py               # find + inspect the workbook
│   ├── clean.py              # normalise columns, latest-year rule, missingness
│   ├── countries.py          # WHR names -> ISO3 + region (fails loudly)
│   ├── eda.py                # rankings, trends, correlations, figures
│   ├── models.py             # OLS, VIF, Shapley R², panel + fixed effects
│   ├── export.py             # JSON for the site, model summary tables
│   └── pipeline.py           # single entry point
├── data/raw/                 # input workbook (gitignored)
├── data/processed/           # whr_clean.csv
├── reports/                  # figures/ + model and EDA summaries
├── site/                     # React app; reads site/public/data/*.json
├── tests/                    # pytest
├── .github/workflows/deploy.yml
├── Makefile, requirements.txt, pyproject.toml, LICENSE
```

## Deployment

The workflow in `.github/workflows/deploy.yml` runs the tests, builds `site/` and deploys it to GitHub Pages on every push to `main`. The analysis JSON is committed, so CI never needs the raw data. In the repository, set **Settings → Pages → Source: GitHub Actions** once.

## Data source & citation

Data: World Happiness Report, based on the Gallup World Poll. Life evaluations use the Cantril ladder (0–10).

> Helliwell, J. F., Layard, R., Sachs, J. D., De Neve, J.-E., Aknin, L. B., & Wang, S. (Eds.). (2024). *World Happiness Report 2024*. University of Oxford: Wellbeing Research Centre.

The raw data is not redistributed here; download it from [worldhappiness.report/data](https://worldhappiness.report/data/). Code is released under the [MIT License](LICENSE).
