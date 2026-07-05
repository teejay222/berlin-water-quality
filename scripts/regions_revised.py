import pandas as pd
import geopandas as gpd
import numpy as np
import matplotlib.pyplot as plt

# =========================
# 1) LOAD DATA
# =========================
DATA_CSV = "../data/processed/PLZ_Parameter_Means.csv"
GEOJSON  = "../data/raw/plz.geojson"

df = pd.read_csv(DATA_CSV)
df.columns = df.columns.str.strip()

# Ensure PLZ is string
df["PLZ"] = df["PLZ"].astype(str).str.split(".").str[0].str.strip()

# Load geo + align key
gdf = gpd.read_file(GEOJSON)
gdf.columns = gdf.columns.str.strip()
if "plz" in gdf.columns and "PLZ" not in gdf.columns:
    gdf = gdf.rename(columns={"plz": "PLZ"})
gdf["PLZ"] = gdf["PLZ"].astype(str).str.strip()

# Merge geometry into main df for region assignment
gdfm = gdf[["PLZ", "geometry"]].merge(df, on="PLZ", how="left")

# Work in projected CRS for centroid distances (meters). If geojson is WGS84, project it.
if gdfm.crs is None:
    # assume WGS84 if missing
    gdfm = gdfm.set_crs(epsg=4326)
gdfm = gdfm.to_crs(epsg=25833)  # UTM 33N, good for Berlin

# =========================
# 2) DEFINE REGIONS FROM GEOMETRY
# =========================
centroids = gdfm.geometry.centroid
gdfm["cx"] = centroids.x
gdfm["cy"] = centroids.y

# East/West split by median longitude (x in projected CRS)
x_median = gdfm["cx"].median()
gdfm["Region_EW"] = np.where(gdfm["cx"] >= x_median, "East", "West")

# Inner/Outer by distance from Berlin "center" (median centroid)
center_x = gdfm["cx"].median()
center_y = gdfm["cy"].median()
gdfm["dist_to_center_m"] = np.sqrt((gdfm["cx"] - center_x)**2 + (gdfm["cy"] - center_y)**2)

# Choose inner = closest ~50% (change quantile if you want stricter inner core)
cut = gdfm["dist_to_center_m"].quantile(0.50)
gdfm["Region_IO"] = np.where(gdfm["dist_to_center_m"] <= cut, "Inner", "Outer")

# =========================
# 3) CHOOSE IMPORTANT VARIABLES
# =========================
# Use your final score columns + a few key chemistry variables you already used in narratives.
# Edit this list based on what you want to present.
IMPORTANT_COLS = [
    "CDI", "Mineral_Score",
    "Nitrat_Overall_Mean",
    "Chlorid_Overall_Mean",
    "Sulfat_Overall_Mean",
    "TOC_Overall_Mean",
    "el_Leitfahigkeit_25_C_a_Overall_Mean",
    "pH_Werta_Overall_Mean",
    "Hardness_dH"
]

# Keep only columns that exist
IMPORTANT_COLS = [c for c in IMPORTANT_COLS if c in gdfm.columns]
if not IMPORTANT_COLS:
    raise ValueError("None of the IMPORTANT_COLS exist in your file. Check column names.")

# Make sure numeric
for c in IMPORTANT_COLS:
    gdfm[c] = pd.to_numeric(gdfm[c], errors="coerce")

# =========================
# 4) SUMMARY TABLE FUNCTION
# =========================
def summary_table(df_in, group_col, vars_list):
    out = df_in.groupby(group_col)[vars_list].agg(["mean", "median", "count"])
    # flatten columns
    out.columns = [f"{v}_{stat}" for (v, stat) in out.columns]
    return out.reset_index()

tab_io = summary_table(gdfm, "Region_IO", IMPORTANT_COLS)
tab_ew = summary_table(gdfm, "Region_EW", IMPORTANT_COLS)

print("\n=== Inner vs Outer summary ===")
print(tab_io.to_string(index=False))

print("\n=== East vs West summary ===")
print(tab_ew.to_string(index=False))

# Save tables (optional)
tab_io.to_csv("../data/results/Berlin_InnerOuter_Summary.csv", index=False)
tab_ew.to_csv("../data/results/Berlin_EastWest_Summary.csv", index=False)

# =========================
# 5) GROUPED BARPLOT FUNCTION (MEANS ONLY)
# =========================
def grouped_barplot_means(df_in, group_col, vars_list, title, outfile):
    means = df_in.groupby(group_col)[vars_list].mean()

    # Plot
    ax = means.plot(kind="bar", figsize=(12, 5))
    ax.set_title(title)
    ax.set_xlabel("")
    ax.set_ylabel("Mean value")
    plt.xticks(rotation=0)
    plt.tight_layout()
    plt.savefig(outfile, dpi=200)
    plt.close()

grouped_barplot_means(
    gdfm, "Region_IO", IMPORTANT_COLS,
    "Inner vs Outer Berlin — Mean values of key parameters",
    "../outputs/plots/InnerOuter_Barplot.png"
)

grouped_barplot_means(
    gdfm, "Region_EW", IMPORTANT_COLS,
    "East vs West Berlin — Mean values of key parameters",
    "../outputs/plots/EastWest_Barplot.png"
)

print("\n✅ Saved:")
print("- Berlin_InnerOuter_Summary.csv")
print("- Berlin_EastWest_Summary.csv")
print("- InnerOuter_Barplot.png")
print("- EastWest_Barplot.png")
