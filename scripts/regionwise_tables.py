import os
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ============================================================
# CONFIG
# ============================================================
INPUT_FILE = "../data/results/PLZ_WQI_Results2.csv"
OUT_DIR = "../outputs/plots"
os.makedirs(OUT_DIR, exist_ok=True)

# Added Magnesium and pH_Value to your list
METRICS = ["WQI", "Hardness_dH", "Calcium", "Magnesium", "pH_Value"]

# ============================================================
# 1) LOAD + CLEAN
# ============================================================
if not os.path.exists(INPUT_FILE):
    print(f"Error: {INPUT_FILE} not found.")
    exit()

df = pd.read_csv(INPUT_FILE, dtype={"PLZ": str})
df["PLZ"] = df["PLZ"].astype(str).str.split(".").str[0].str.strip()

for c in METRICS:
    df[c] = pd.to_numeric(df[c], errors="coerce")

df = df.dropna(subset=["PLZ", "WQI"]).copy()

# ============================================================
# 2) DEFINE REGIONAL GROUPS
# ============================================================
plz_prefix2 = df["PLZ"].str[:2]

df["Region_EW"] = plz_prefix2.map({
    "10": "East",
    "11": "East",
    "12": "East",
    "13": "East",
    "14": "West"
}).fillna("Unknown")

df["Region_IO"] = plz_prefix2.map({
    "10": "Inner",
    "11": "Inner",
    "12": "Inner",
    "13": "Outer",
    "14": "Outer",
    "15": "Outer"
}).fillna("Unknown")

# ============================================================
# 3) COMPUTE GROUP MEANS
# ============================================================
def get_summary(dataframe, group_col):
    summary = dataframe[dataframe[group_col] != "Unknown"].groupby(group_col)[METRICS].agg(["mean", "median", "count"])
    summary.columns = [f"{a}_{b}" for a, b in summary.columns]
    return summary.reset_index()

ew_summary_flat = get_summary(df, "Region_EW")
io_summary_flat = get_summary(df, "Region_IO")

ew_summary_flat.to_csv("../data/results/east_west_summary.csv", index=False)
io_summary_flat.to_csv("../data/results/inner_outer_summary.csv", index=False)

# ============================================================
# 4) FIXED GROUPED BAR CHART FUNCTION
# ============================================================
def grouped_bar_means(summary_df_flat, group_col, title, out_png):
    # Filter out metrics that have been flattened
    mean_cols = [f"{m}_mean" for m in METRICS]
    groups = summary_df_flat[group_col].tolist()
    
    x = np.arange(len(groups))
    # Reduced width to 0.15 so 5 bars fit side-by-side within 1.0 unit
    width = 0.15 
    
    fig, ax1 = plt.subplots(figsize=(12, 7))

    # Calculate offsets to center the group of bars
    n_metrics = len(METRICS)
    total_width = n_metrics * width
    offsets = np.linspace(-total_width/2 + width/2, total_width/2 - width/2, n_metrics)

    colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd']

    for i, metric in enumerate(METRICS):
        vals = summary_df_flat[f"{metric}_mean"].values
        ax1.bar(x + offsets[i], vals, width=width, label=f"{metric} (mean)", color=colors[i])

    # Aesthetics
    ax1.set_xlabel('Region', fontsize=12, fontweight='bold')
    ax1.set_ylabel('Concentration / Value', fontsize=12, fontweight='bold')
    ax1.set_xticks(x)
    ax1.set_xticklabels(groups, fontsize=11)
    ax1.set_title(title, fontsize=14, pad=20, fontweight='bold')
    
    # Grid and Legend
    ax1.grid(axis='y', linestyle='--', alpha=0.7)
    ax1.legend(loc='upper left', bbox_to_anchor=(1, 1), frameon=False)

    plt.tight_layout()
    plt.savefig(out_png, dpi=300, bbox_inches="tight")
    plt.close()

# --- RUN PLOTTING ---
grouped_bar_means(
    ew_summary_flat,
    group_col="Region_EW",
    title="Berlin Regional Analysis: East vs West (Mean Values)",
    out_png=os.path.join(OUT_DIR, "east_west_grouped_means.png")
)

grouped_bar_means(
    io_summary_flat,
    group_col="Region_IO",
    title="Berlin Regional Analysis: Inner vs Outer (Mean Values)",
    out_png=os.path.join(OUT_DIR, "inner_outer_grouped_means.png")
)

print(f"Successfully saved tables and 5-metric charts to {OUT_DIR}")