import os
import numpy as np
import pandas as pd

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ============================================================
# OUTPUT FOLDER
# ============================================================
OUT_DIR = "../outputs/plots"
os.makedirs(OUT_DIR, exist_ok=True)

# ============================================================
# 1) BUILD THE FINAL STANDARDIZED 5-CITY TABLE (REPRODUCIBLE)
# ============================================================
# IMPORTANT: Stockholm nitrate is "<1" -> we store a numeric plotting value (1.0)
# and keep a label column for display.
data = [
    ["Berlin", "Germany", 77.08, 11.83, 26.69, 15.68, 14.99, 7.97, 12.89, "2023 Avg"],
    ["Paris", "France", 108.50, 6.00, 11.20, 16.60, 15.00, 8.10, 20.51, "2024 Annual Avg."],
    ["Rome", "Italy", 87.20, 17.10, 10.30, 5.80, 14.90, 7.40, 16.11, "2023 Annual Avg."],
    ["Bern", "Switzerland", 71.00, 7.20, 3.90, 5.60, 17.55, 7.65, 11.52, "2019–2023 Avg."],
    ["Stockholm", "Sweden", 30.95, 4.75, 13.50, 1.00, 45.50, 8.40, 5.44, "2024 Annual Avg. (NO3 <1)"],
]

cols = [
    "City", "Country",
    "Calcium_mgL", "Magnesium_mgL", "Sodium_mgL",
    "Nitrate_mgL", "Sulphate_mgL", "pH_Value",
    "Hardness_dH", "Year_Period"
]

df = pd.DataFrame(data, columns=cols)

# Add a display label for nitrate (so table can show "<1" for Stockholm)
df["Nitrate_display"] = df["Nitrate_mgL"].astype(str)
df.loc[df["City"] == "Stockholm", "Nitrate_display"] = "<1"

# Save the final table (clean)
table_cols = [
    "City", "Country",
    "Calcium_mgL", "Magnesium_mgL", "Sodium_mgL",
    "Nitrate_display", "Sulphate_mgL", "pH_Value",
    "Hardness_dH", "Year_Period"
]
table_path = "../data/results/Final_5City_Standardized_Table.csv"
df[table_cols].to_csv(table_path, index=False)
print("Saved table:", table_path)

# ============================================================
# 2) GRAPH OPTION 1: GROUPED BAR CHART (Hardness, Calcium, Nitrate)
# ============================================================
plot_params = ["Hardness_dH", "Calcium_mgL", "Nitrate_mgL"]
x = np.arange(len(df["City"]))
width = 0.25

fig, ax = plt.subplots(figsize=(10, 5.2))
start = -width * (len(plot_params) - 1) / 2
offsets = [start + i * width for i in range(len(plot_params))]

for i, p in enumerate(plot_params):
    ax.bar(x + offsets[i], df[p].values, width=width, label=p)

ax.set_xticks(x)
ax.set_xticklabels(df["City"].values)
ax.set_title("Berlin vs European Cities: Key Parameters (Standardized Means)")
ax.set_ylabel("Value (Hardness in °dH, chemicals in mg/L)")
ax.legend()

# Annotate Stockholm nitrate as "<1"
stock_idx = df.index[df["City"] == "Stockholm"][0]
ax.text(stock_idx + offsets[2], df.loc[stock_idx, "Nitrate_mgL"] + 0.6, "<1", ha="center", fontsize=9)

plt.tight_layout()
bar_path = os.path.join(OUT_DIR, "Graph1_GroupedBars_Hardness_Ca_NO3.png")
plt.savefig(bar_path, dpi=300, bbox_inches="tight")
plt.close()
print("Saved graph:", bar_path)

# ============================================================
# 3) GRAPH OPTION 2: STANDARDIZED HEATMAP (Z-SCORES)
#    Shows relative positioning across multiple parameters.
# ============================================================
heat_params = ["Hardness_dH", "Calcium_mgL", "Magnesium_mgL", "Sodium_mgL", "Nitrate_mgL", "Sulphate_mgL", "pH_Value"]
M = df[heat_params].copy()

# Z-score standardization per column
Z = (M - M.mean()) / M.std(ddof=0)

fig, ax = plt.subplots(figsize=(9.5, 4.8))
im = ax.imshow(Z.values)

ax.set_xticks(range(len(heat_params)))
ax.set_xticklabels(heat_params, rotation=45, ha="right")
ax.set_yticks(range(len(df)))
ax.set_yticklabels(df["City"].values)

# annotate z-scores (2 decimals)
for i in range(Z.shape[0]):
    for j in range(Z.shape[1]):
        ax.text(j, i, f"{Z.values[i, j]:.2f}", ha="center", va="center", fontsize=8)

ax.set_title("Standardized City Comparison (Z-scores, by parameter)")
fig.colorbar(im, ax=ax, shrink=0.85, label="Relative level (z-score)")

plt.tight_layout()
heat_path = os.path.join(OUT_DIR, "Graph2_Heatmap_Zscores.png")
plt.savefig(heat_path, dpi=300, bbox_inches="tight")
plt.close()
print("Saved graph:", heat_path)

# ============================================================
# 4) GRAPH OPTION 3: RADAR CHART (Normalized 0–1 profile)
# ============================================================
radar_params = ["Hardness_dH", "Calcium_mgL", "Nitrate_mgL", "Sulphate_mgL"]
R = df[radar_params].copy()

# Min-max normalize per parameter
for p in radar_params:
    mn, mx = R[p].min(), R[p].max()
    R[p] = (R[p] - mn) / (mx - mn) if mx > mn else 0.0

angles = np.linspace(0, 2*np.pi, len(radar_params), endpoint=False).tolist()
angles += angles[:1]

fig = plt.figure(figsize=(7.2, 7.2))
ax = plt.subplot(111, polar=True)

for i, row in R.iterrows():
    values = row[radar_params].tolist()
    values += values[:1]
    ax.plot(angles, values, linewidth=2, label=df.loc[i, "City"])

ax.set_thetagrids(np.degrees(angles[:-1]), radar_params)
ax.set_title("Normalized Water Profile (Radar Chart)")
ax.legend(loc="upper right", bbox_to_anchor=(1.35, 1.15))

plt.tight_layout()
radar_path = os.path.join(OUT_DIR, "Graph3_Radar_Normalized.png")
plt.savefig(radar_path, dpi=300, bbox_inches="tight")
plt.close()
print("Saved graph:", radar_path)

# ============================================================
# 5) OPTIONAL: SAVE A PRESENTATION-FRIENDLY TABLE IMAGE (PNG)
# ============================================================
# This makes it easy to paste directly into slides.
fig, ax = plt.subplots(figsize=(12, 2.2))
ax.axis("off")

table_df = df[table_cols].copy()
table_df = table_df.rename(columns={
    "Calcium_mgL":"Calcium (mg/L)",
    "Magnesium_mgL":"Magnesium (mg/L)",
    "Sodium_mgL":"Sodium (mg/L)",
    "Nitrate_display":"Nitrate (mg/L)",
    "Sulphate_mgL":"Sulphate (mg/L)",
    "pH_Value":"pH",
    "Hardness_dH":"Hardness (°dH)",
    "Year_Period":"Year/Period"
})

tbl = ax.table(cellText=table_df.values, colLabels=table_df.columns, loc="center")
tbl.auto_set_font_size(False)
tbl.set_fontsize(8)
tbl.scale(1, 1.35)

plt.tight_layout()
table_png = os.path.join(OUT_DIR, "Final_5City_Table.png")
plt.savefig(table_png, dpi=300, bbox_inches="tight")
plt.close()
print("Saved table image:", table_png)
