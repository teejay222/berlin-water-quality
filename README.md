# Berlin Drinking Water Quality — A Spatial Analysis by Postal Code (PLZ)

**Author:** Tajamal Hussain

*Creating a Spatial Drinking Water Quality Dataset for Berlin — with a benchmark against Paris, Rome,
Bern, and Stockholm.*

> Full slide-by-slide narrative: `docs/Berlin Water Quality.pptx`. Full methodology/QA log:
> `docs/DataCleansing.docx`. Everything below is drawn from those two documents plus the actual data in
> `data/results/`.

---

## 1. Motivation

Berlin's drinking water is heavily regulated: it is legally classified as a food product under the
German Drinking Water Ordinance (TrinkwV), abstracted from regional groundwater, and continuously
monitored from groundwater through the distribution network to the tap. Around a quarter of Berlin's
area sits inside designated groundwater protection zones (Zones I–III), which restrict contamination
risk near wells but do **not** homogenize mineral content — so some natural spatial variation in water
chemistry is expected and is not, by itself, a problem.

Despite that regulation and monitoring, a 2023 tapwater.co survey found meaningful public skepticism
about tap water safety in several countries, Germany included. The gap this project addresses is not a
safety gap — it's an **evidence gap**: the underlying compliance data exists, but the public version of
it cannot be downloaded, mapped, or compared across neighborhoods. This project converts that
regulatory data into a usable, PLZ-indexed spatial dataset so the "is my water fine, and why does it
taste different in Spandau vs. Mitte" question can be answered with evidence instead of guesswork.

## 2. The problems, and how each one was solved

The BWB (Berliner Wasserbetriebe) publishes water-quality data per postal code (PLZ) at
`bwb.de/de/analysedaten-nach-postleitzahlen.php`, but the data is structured for regulatory compliance
reporting, not analysis. Every problem below was hit during this project and solved by a specific
script or step in the pipeline.

| # | Problem | Why it happened | How it was solved |
|---|---------|------------------|--------------------|
| 1 | **No downloadable dataset** — data only exists behind a dynamic, per-PLZ web form | BWB's site requires typing in one PLZ at a time; no bulk export or API | `scripts/scraping.py` — Playwright automates the form: types each PLZ, submits, extracts the two result tables (`h2owerte`, `h2oAna`), and repeats across all Berlin PLZs. Cookie banners, dynamic JS field updates, and rate-limiting were all handled explicitly (randomized delays, headless retries); the site banned the scraper at least once for too-frequent requests during development. |
| 2 | **German number formatting** (comma decimals, e.g. `11,9`) breaks numeric parsing | Data is published for a German audience | Regex-based comma→period conversion during scraping and in `data_cleansing_h2owerte.py` / `data_cleansing_h2oAna.py`. |
| 3 | **Mixed languages, inconsistent headers, extra whitespace** across PLZs | Each PLZ page is rendered independently server-side | Column-name standardization in `data_cleansing_h2owerte.py`, `data_cleansing_h2oAna.py`, and `columns_and_germanumlaus_cleansing.py` (also fixes German umlaut column names). |
| 4 | **Values split across rows** (unit / reference-limit / measured value are three separate rows per parameter) instead of one row per PLZ | Table is built for compliance display, not tabular analysis | Cleansing scripts identify and drop placeholder/metadata rows, keeping only the actual measured values. |
| 5 | **Multiple supply zones per PLZ** (`V1`–`V6`, inconsistently named, some zones empty) — a single PLZ can be served by 1 to 6 zones with different chemistry, ~50 rows of data per PLZ | Berlin's physical supply network doesn't align 1:1 with postal codes | `data_cleansing_h2oAna.py` extracts and standardizes zone labels; empty zone rows (`Versorgungszone X` with no data) are identified and dropped. |
| 6 | **Long format, not analysis-ready** — one row per PLZ × Zone × Parameter | Same root cause as #5 | `h2oAna_wide_table.py` pivots to wide format, creating columns like `Calcium_V1_Mittelwert`, `pH-Wert_V2_Mittelwert` — **462 structured variable columns** in total. |
| 7 | **Two separate cleaned tables** (physical `h2owerte` vs. chemical `h2oAna`) need to become one PLZ-level table | Site publishes them as separate tables | `merge_tables.py` outer-merges both on PLZ → `BWB_Master_Merged.csv`. |
| 8 | **Merge correctness is not obvious** with this much reshaping | Risk of PLZ/parameter misalignment after a long→wide pivot and merge | `data_validation_after_merging.py` — a cell-by-cell validation: every value in the cleaned `h2owerte` and wide `h2oAna` tables is compared against the merged table, NaNs are handled explicitly, and mismatches are logged. **Result: no mismatches found across any PLZ.** |
| 9 | **Zone-level replicate rows still need collapsing to one row per PLZ** | A PLZ with 3 supply zones still has 3 sets of values after merging | `PLZ_Aggregation.py` averages zone-level replicates into one analytical row per PLZ → `Berlin_PLZ_Analytical_Table.csv`, the final "one row = one PLZ" dataset. |
| 10 | **462 raw variables aren't intuitive to compare at city scale** | Parameter-wise comparison across ~190 PLZs isn't readable as raw numbers | Two composite indices were built on top of the clean dataset (Section 3) instead of presenting raw chemistry. |
| 11 | **Comparing Berlin to other cities** required 5 differently-formatted official reports (different units, aggregation logic, time windows, hardness scales) | No European city publishes a ready-to-use analytical table either | Manual standardization documented in `docs/DataCleansing.docx`: all values converted to mg/L (chemicals) and °dH (hardness); Paris/Bern hardness converted from °fH (`×0.56`); Stockholm's certificate already used °dH. See Section 5. |

## 3. Methodology — three indices, not one

Berlin's water dataset ended up with dozens of chemical parameters per PLZ. Rather than presenting raw
chemistry, three purpose-built indices summarize it — each answering a different question. Parameters
were selected using three criteria: they had to vary meaningfully across PLZs, have a defined
regulatory/guideline reference value, and be consistently reportable across all five cities. That left
Calcium, Magnesium, Hardness (mineralization), Sodium, Nitrate, Sulphate (compliance-relevant), and pH
(general envelope).

**Compliance Deviation Index (CDI)** — *"How close is this water to guideline reference values?"*
For each PLZ and parameter, the deviation from a guideline reference value is normalized (0% = at the
reference value, 100%+ = at or beyond the guideline limit — still legal, not a toxicity threshold), then
weighted by the inverse of each parameter's guideline value (stricter-limit parameters like nitrate
carry more weight than looser-limit ones like hardness), then summed into one score. **Lower CDI = closer
to reference conditions. This is a compliance/positioning index, not a health-risk score** — a higher
CDI does not mean unsafe water.

**Mineralization Index** — captures natural groundwater mineral content (calcium, magnesium, sulphate,
hardness), independent of compliance. It explains taste and scaling potential, not safety. Mineral-rich
water is not worse water — it's chemically different water, reflecting the local hydrogeology (geological
source variation), e.g. why water may taste different in Spandau vs. Mitte.

**Water Quality Index (WQI)** — a classic multi-parameter index (Sodium, Nitrate, Sulphate, pH, Hardness)
computed in `WQI.py`, classifying each PLZ from *Excellent* to *Unsuitable*, used for the top/bottom-PLZ
and regional-comparison analyses.

An important, counter-intuitive methodological point carried over directly from the project's own
analysis notes (`docs/DataCleansing.docx`): **because these indices measure deviation from a reference
point, mineral-rich areas score *worse* on CDI/WQI even though the water remains fully compliant and
safe.** Higher hardness/calcium pushes a PLZ further from the guideline reference, which lowers its WQI
and raises its CDI — that's a deliberate design consequence of the index, not a data error, and it is
explicitly *not* the same as saying that water is unsafe.

## 4. Results — Berlin

### 4.1 Compliance Deviation Index

![Berlin CDI choropleth](outputs/plots/berlin_cdi_choropleth.png)

- **All 190 PLZs with usable data are classified "Very High Compliance."** CDI ranges narrowly from
  **2.80** (best) to **2.94** (worst) — moderate, gradual spatial variation with no extreme outliers.
- Lowest CDI (closest to reference): PLZs in central Mitte, e.g. **10551–10559**.
- Highest CDI (most deviation, still fully compliant): PLZs in the outer south-east, e.g.
  **12527, 12557, 12559, 12587, 12589**.
- 5 PLZs (11011, 12529, 12625, 13047, 14131) have no usable measurements at all and are labeled "No
  Data" — these are **not** contaminated areas, they simply have no reported values in the source data.
- Drivers of CDI (correlation with the index): **Sulphate (0.93) and Nitrate (0.92)** are the strongest
  positive contributors; **pH and TOC correlate negatively** with CDI deviation.

### 4.2 Mineralization Index

![Berlin Mineralization Index choropleth](outputs/plots/mineralization_map.png)

- Mineral Score ranges from **35.97** (lowest, e.g. PLZ **13467**, north Berlin) to **65.33** (highest,
  e.g. PLZs **12527, 12557, 12559, 12587, 12589**, south-east Berlin).
- The same south-eastern PLZs that show the highest CDI deviation are also the most mineral-rich —
  confirming the project's central finding: **spatial variation in Berlin's water is driven by natural
  groundwater mineralization, not by contamination or regulatory failure.**
- Drivers of the Mineralization Index: **Sulphate (0.99) and Hardness (0.93)** dominate the profile.

### 4.3 What drives the Water Quality Index

![Correlation matrix](outputs/plots/correlation_heatmap.png)

WQI correlates very strongly with Sulphate (0.98), Calcium (0.95), Magnesium (0.94), and Hardness (0.89),
moderately with Nitrate (0.89), weakly with Sodium (0.19), and **negatively** with pH (‑0.81) — i.e.
higher pH is associated with a lower (better) WQI in this dataset.

### 4.4 Distribution and top/bottom PLZs

![WQI distribution boxplot](outputs/plots/boxplot_WQI.png)

- WQI across the 190 scored PLZs: **mean 18.38, median 18.42, range 14.18–25.12, no extreme outliers**
  — a moderate, well-behaved distribution.
- Classification: **185 PLZs "Excellent"**, 5 "Good", plus the 5 no-data PLZs labeled "Unsuitable" by
  default (not because the water is unsuitable — because there's no data to classify).
- Best-scoring (lowest WQI) PLZs: **10555, 10557, 10559, 10585, 10587** (all 14.18).
- Worst-scoring (highest WQI, still "Good") PLZs: **12527, 12557, 12559, 12587, 12589** (all 25.12) —
  the same cluster identified above as most mineralized.

### 4.5 Regional comparison within Berlin

Two independent regional splits were computed, using different methods:

**Geometric split** (`regions_revised.py` — PLZ polygon centroids, projected to UTM 33N, split by
median longitude / distance to the city center):

| Region | Nitrate (mean) | Chloride (mean) | Sulphate (mean) | TOC (mean) | Conductivity (mean) | pH (mean) | n |
|---|---|---|---|---|---|---|---|
| East | 0.057 | 1.663 | 1.216 | 4.16 | 799.7 | 7.47 | 94 |
| West | 0.040 | 1.563 | 0.906 | 4.53 | 734.9 | 7.50 | 97 |

**PLZ-prefix split** (`regionwise_tables.py` — a simpler heuristic: PLZ prefixes 10–13 ≈ East/Inner,
14(-15) ≈ West/Outer; this is intentionally a rough split, and it shows in the PLZ counts below):

| Region | WQI (mean) | Hardness °dH (mean) | Calcium (mean) | n |
|---|---|---|---|---|
| East | 21.63 | 17.34 | 2.66 | 173 |
| West | 20.79 | 16.93 | 2.66 | 17 |
| Inner | 22.37 | 17.80 | 2.73 | 124 |
| Outer | 20.04 | 16.37 | 2.54 | 66 |
| **Berlin-wide overview** | Full compliance | Moderate, well-controlled variation | Natural diversity across the city | — |

The prefix-based East/West split is heavily imbalanced (173 vs. 17 PLZs) because most Berlin postal
codes start with 10–13 — the geometric split above is the more balanced and defensible of the two, but
both are kept since they answer slightly different questions and both are genuine script outputs.

## 5. Berlin in a European context — 5-city benchmark

Standardized data was manually built from five official reports (documented in full, including every
conversion formula, in `docs/DataCleansing.docx`):

![5-city standardized comparison table](outputs/plots/Final_5City_Table.png)

*(Hardness for Paris, Rome, and Bern was converted from French degrees, °fH → °dH, using ×0.56; Stockholm's
certificate already reported °dH directly; Stockholm's nitrate is reported as "<1 mg/L" and represented
numerically as 1.0 for plotting only.)*

Cities were ranked two ways — by mineral richness, and by comparative WQI (cWQI, a re-derived weighted
index using Ca, Mg, Na, SO₄, NO₃, pH so cities can be compared on the same footing as Berlin's PLZs):

![City ranking by comparative WQI](outputs/plots/City_cWQI_Ranking_DotPlot.png)

**Compliance-efficiency ranking (lower cWQI = closer to reference anchors): 1. Stockholm, 2. Bern,
3. Rome, 4. Berlin, 5. Paris.** Berlin sits mid-to-lower on this particular ranking — again, this
reflects *positioning relative to reference values*, not a safety judgment; all five cities' data
represents compliant, regulated drinking water.

By raw hardness/mineral content, Paris and Rome are the most mineral-rich (highest °dH), while Stockholm
is by far the softest (~4–5.4 °dH, roughly a tenth of Paris's ~20.5 °dH) — consistent with Stockholm's
surface-water source (Lake Mälaren) versus the others' harder groundwater/limestone-influenced sources.

## 6. Interactive maps

The static images above are previews generated directly from the result data for this README. The
project's real deliverables are interactive (pan/zoom/hover/toggle-able) and live in
`outputs/visualizations/`:

- `Berlin_Total_Water_Quality_Dashboard.html` — combined dashboard: CDI status, CDI ranking, and
  Mineralization purity, toggleable as separate map layers, with PLZ search.
- `Berlin_Master_Final_v3.html` — per-parameter layers (Calcium, Magnesium, Sodium, Nitrate, Sulphate,
  Hardness, pH, Conductivity, Lead) over the same PLZ boundaries.
- `Berlin_Final_Compliance_Map.html` — CDI-only choropleth with status classes and percentile rank.
- `Berlin_Mineralization_Map.html` — Mineralization Index choropleth.
- `Berlin_PLZ_East_West.html`, `Berlin_PLZ_Inner_Outer.html` — the geometric regional splits.
- `City_KPI_Dashboard.html`, `radar_chart.html`, `parallel_coordinates.html`, and other `City_*.html` /
  `*_CHART.html` files — 5-city comparison visuals (interactive counterparts to Section 5's charts).

Open any of these directly in a browser (double-click, or drag into an open browser window) — no
server required.

## 7. Folder structure

```
WaterProj/
├── data/
│   ├── raw/         Original source inputs (zip code lists, scraped BWB export, plz.geojson,
│   │                city reference reports/tables for Paris/Rome/Bern/Stockholm)
│   ├── processed/   Intermediate pipeline tables (cleaned, merged, PLZ-aggregated)
│   └── results/     Final analytical outputs (indices, correlations, regional/city summaries)
├── scripts/         All analysis scripts (see "Pipeline order" below)
├── outputs/
│   ├── visualizations/   Interactive HTML maps & dashboards (Folium/Plotly)
│   └── plots/            Static PNG charts (boxplots, heatmaps, bar charts, radar charts, choropleths)
├── docs/            Final presentation (.pptx), methodology write-up (.docx), project notes
├── archive/         Superseded/duplicate material, kept for reference (see below) — not part of
│                    the active pipeline
├── urbantech_env/   Python virtual environment (NOT committed to git — see Setup below)
├── requirements.txt
└── .gitignore
```

## 8. Pipeline order

Scripts are flat in `scripts/` and read/write relative paths into `../data/...` and `../outputs/...`,
so **run them from inside the `scripts/` folder**. Execution order, matching Sections 2–4 above:

1. `scraping.py` — scrapes BWB's per-PLZ water quality pages (Playwright) → `data/raw/`
2. `data_cleansing_h2owerte.py`, `data_cleansing_h2oAna.py` — clean the two raw tables
3. `h2oAna_wide_table.py` — pivots the chemical table to wide format (462 columns)
4. `merge_tables.py` — merges physical + chemical tables on PLZ
5. `data_validation_after_merging.py` — QA check on the merge (no output file, console report)
6. `columns_and_germanumlaus_cleansing.py` — normalizes German column names/umlauts
7. `PLZ_Aggregation.py` / `zone_aggregation.py` — collapse zone-level rows to one row per PLZ
8. `compliance_index.py`, `mineral_ranking.py`, `WQI.py` — compute the three core indices
9. `regions_revised.py`, `regionwise_tables.py` — East/West and Inner/Outer regional grouping
10. `correlation.py`, `boxplots_plzwise.py`, `boxplot_topvsworstplz.py`, `best_worst_plz_groupmean.py` — statistical analysis
11. `parameters_map.py`, `compliance_index_map.py`, `mineralization_map.py`, `final_wqi_map.py`, `east_west_map.py`, `inner_outer_maps.py` — interactive maps
12. `city_comparison.py` / `city_comparison_new.py` — 5-city benchmark tables and charts

`testing.py` and `testing2.py` are ad-hoc diagnostic scripts, not part of the numbered pipeline.

## 9. Setup

The project was developed with Python 3.12 in a local virtual environment (`urbantech_env/`), which is
excluded from git. To recreate it:

```bash
python -m venv urbantech_env
urbantech_env\Scripts\activate      # Windows
pip install -r requirements.txt
playwright install                  # only needed if re-running scraping.py
```

## 10. Known data-pipeline notes (not fixed automatically)

These were found while verifying the reorganization still works, and are left for the project author to
decide on, since fixing them would change analysis results or required renaming — not something to do
silently:

- Five scripts (`correlation.py`, `boxplot_topvsworstplz.py`, `boxplots_plzwise.py`,
  `best_worst_plz_groupmean.py`, `regionwise_tables.py`) read `data/results/PLZ_WQI_Results2.csv`, which
  predates the current `WQI.py` and has different WQI values than the script's current output,
  `data/results/PLZ_WQI_Results_Updated.csv`. Both files are kept as-is, so no script logic changed
  during this reorganization, but this means those five scripts are currently analyzing an older WQI run.
- `data_cleansing_h2oAna.py` writes `BWB_Water_Data_h2oAna_CLEAN_WITH_ZONE.csv`, but
  `h2oAna_wide_table.py` reads `BWB_Water_Data_h2oAna_CLEAN.csv` — a pre-existing filename mismatch
  (both files now live in `data/processed/`, unchanged in content).
- The 5 "No Data" / "Unsuitable"-labeled PLZs (11011, 12529, 12625, 13047, 14131) have no underlying
  measurements at all in the merged dataset — this is a data-availability gap, not a finding about water
  quality in those areas.

## 11. What's in `archive/`

Kept for reference, not part of the active pipeline:

- `draft_docs/Berlin Water.pptx` — an earlier, shorter (44-slide) draft of the final presentation;
  `docs/Berlin Water Quality.pptx` (49 slides) is the current/complete version.
- `duplicate_scripts/correlation_cdi_minerals.py` — byte-for-byte duplicate of `scripts/testing.py`.
- `legacy_data/PLZ_WQI_Results.csv` and `PLZ_WQI_Results - Copy.csv` — identical to each other,
  older than and superseded by `PLZ_WQI_Results2.csv` / `PLZ_WQI_Results_Updated.csv`, and not read
  by any current script.
- `old_dashboards/` — earlier draft HTML maps/dashboards with no script that currently regenerates
  them, plus a few one-off test tables.
- `misc/` — an unlabeled leftover chart image and an unrelated downloaded image found during cleanup.

## 12. Data sources

- Berlin: [BWB analysis data by postal code](https://www.bwb.de/de/analysedaten-nach-postleitzahlen.php)
- Reference: [berlin.de Umweltatlas — Water](https://www.berlin.de/umweltatlas/en/water),
  [waterhardness.net Berlin](https://www.waterhardness.net/deutschland/berlin/10178-berlin.html)
- Paris: Agence Régionale de Santé Île-de-France, 2024 Annual Report (UDI Centre)
- Rome: Acea Ato 2, 2023 Annual Sustainability Report
- Bern: Trinkwasseranalysen Mittelwerte 2019–2023 (Emmental Res. Mannenberg & Aaretal Res. Gurten)
- Stockholm: [Stockholm Vatten och Avfall — Drinking Water Certificate of Quality 2024](https://www.stockholmvattenochavfall.se/globalassets/pdfer/rapporter/dricksvatten/dricksvattenkvalitet/drinking-water-in-stockholm-certification-of-quality.pdf)
  (Lovö & Norsborg water works)

Full source documents, extraction methods, and every unit-conversion calculation are logged in
`docs/DataCleansing.docx`.
