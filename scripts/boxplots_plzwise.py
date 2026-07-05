import os
import matplotlib
matplotlib.use("Agg")

import pandas as pd
import matplotlib.pyplot as plt

# -------------------------
# Config
# -------------------------
INPUT_FILE = "../data/results/PLZ_WQI_Results2.csv"
OUT_DIR = "../outputs/plots"
vars_to_plot = ["Calcium", "Magnesium", "Sodium", "Nitrate", "Sulphate", "pH_Value", "Hardness_dH", "WQI"]

os.makedirs(OUT_DIR, exist_ok=True)

# -------------------------
# Load + coerce numeric
# -------------------------
df = pd.read_csv(INPUT_FILE)

for c in vars_to_plot:
    df[c] = pd.to_numeric(df[c], errors="coerce")

df_plot = df.dropna(subset=vars_to_plot, how="all")

# -------------------------
# Make plots
# -------------------------
for var in vars_to_plot:
    data = df_plot[var].dropna()
    if data.empty:
        continue

    plt.figure(figsize=(6, 4))
    plt.boxplot(data, vert=True, showfliers=True)
    plt.title(f"Distribution of {var} across Berlin PLZs")
    plt.ylabel(var)
    plt.xticks([1], [var])
    plt.tight_layout()

    out_path = os.path.join(OUT_DIR, f"boxplot_{var}.png")
    plt.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close()

print(f"Saved boxplots to: {OUT_DIR}/")
