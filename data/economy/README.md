# Economic series for the economic-voting test

These tables feed [section 16](../../research/01_hypotheses.md) (pre-registered) and `analysis/economic_voting.py`. All three are built by `tools/fetch_econ.py`. Raw responses are cached in `data/cache/econ/` and `data/cache/wiki/`, which are gitignored; only the derived tables are committed. Source ids refer to `data/provenance/sources.csv`.

| File | Rows | Columns | Source |
|---|---|---|---|
| `state_monsoon_rain.csv` | state × year, 1971–2026 | `jjas_mm` (mean June–September total over the state's points), `normal_mm` (1971–2020 mean), `departure_pct`, `points` | S16: ERA5 via Open-Meteo |
| `gsdp_nominal.csv` | state × financial year, 2011-12 to 2022-23 | `gsdp_bn_inr` (current prices, ₹ billion), `growth_pct` (from levels), `growth_pct_article` (the article's own growth table), `fy_end_year` | S17: PRS via Wikipedia |
| `india_cpi_inflation.csv` | year, 1995–2025 | `cpi_inflation_pct` | S18: World Bank WDI |

**Points.** Each state's points are listed in `tools/fetch_econ.py`. The first fifteen states use CURIOSITY-LAB's points, so the two repos' monsoon series can be compared. Andhra Pradesh has two series: "Andhra Pradesh (undivided)" (Hyderabad and Ongole, used for polls before 2014) and "Andhra Pradesh" (Vijayawada and Ongole, from 2014).

**Known limits.**
- Two reanalysis points stand in for a whole state.
- GSDP is nominal and revised, so it is not the figure voters saw at the time. The test uses growth relative to the same year's all-state median, which removes national inflation but not state price differences.
- CPI is national only.

**Joining.** `state` uses the same names as `data/elections/state_assembly_2004_2026.csv`.
