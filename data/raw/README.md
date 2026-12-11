# Raw data (not committed)

Download the World Happiness Report data yourself and place it here:

1. Go to <https://worldhappiness.report/data/>.
2. Open **World Happiness Report 2024** and download **"Data for Table 2.1"**.
3. Save it as `data/raw/whr_table_2_1.xlsx`.

If `whr_table_2_1.xlsx` is missing, the pipeline falls back to the single `.xlsx`
file found in this folder. It understands two layouts:

- **Table 2.1 panel** (raw factor values, one row per country-year). This is the
  layout the project was designed for.
- **Figure 2.1 ranking data** (e.g. `WHR26_Data_Figure_2.1.xlsx`), where factors are
  WHR's "Explained by: ..." contributions. See the README for how the analysis
  adapts to this layout.
