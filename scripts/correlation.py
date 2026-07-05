import os
import pandas as pd

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# -------------------------
# Config
# -------------------------
INPUT_FILE = "../data/results/PLZ_WQI_Results2.csv"   # <-- your file
OUT_DIR = "../outputs/plots"
os.makedirs(OUT_DIR, exist_ok=True)

corr_cols = [
    "WQI",
    "Calcium",
    "Magnesium",
    "Sodium",
    "Nitrate",
    "Sulphate",
    "pH_Value",
    "Hardness_dH"
]

# -------------------------
# Load + numeric coercion
# -------------------------
df = pd.read_csv(INPUT_FILE)

# Ensure these columns exist
missing = [c for c in corr_cols if c not in df.columns]
if missing:
    raise ValueError(f"Missing expected columns in {INPUT_FILE}: {missing}")

df[corr_cols] = df[corr_cols].apply(pd.to_numeric, errors="coerce")
df_corr = df.dropna(subset=["WQI"])

# -------------------------
# Correlations
# -------------------------
corr_matrix = df_corr[corr_cols].corr(method="pearson")

# Extract and save correlation with WQI
wqi_corr = corr_matrix["WQI"].sort_values(ascending=False)
wqi_corr.to_csv("../data/results/WQI_correlations.csv", header=["Correlation_with_WQI"])

print("Correlation with WQI:")
print(wqi_corr)

# -------------------------
# Heatmap (matplotlib only)
# -------------------------
fig, ax = plt.subplots(figsize=(8, 6))

im = ax.imshow(corr_matrix.values)  # default colormap (no custom colors)

# Ticks + labels
ax.set_xticks(range(len(corr_cols)))
ax.set_yticks(range(len(corr_cols)))
ax.set_xticklabels(corr_cols, rotation=45, ha="right")
ax.set_yticklabels(corr_cols)

# Annotate values inside cells
for i in range(len(corr_cols)):
    for j in range(len(corr_cols)):
        ax.text(j, i, f"{corr_matrix.values[i, j]:.2f}", ha="center", va="center", fontsize=8)

ax.set_title("Correlation Matrix (PLZ-level)")
fig.colorbar(im, ax=ax, shrink=0.8)

plt.tight_layout()
out_path = os.path.join(OUT_DIR, "correlation_heatmap.png")
plt.savefig(out_path, dpi=300, bbox_inches="tight")
plt.close()

print(f"Saved heatmap to: {out_path}")
