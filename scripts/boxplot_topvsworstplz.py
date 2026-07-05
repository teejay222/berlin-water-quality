import os
import matplotlib
matplotlib.use("Agg")

import pandas as pd
import matplotlib.pyplot as plt

INPUT_FILE = "../data/results/PLZ_WQI_Results2.csv"
OUT_DIR = "../outputs/plots"
os.makedirs(OUT_DIR, exist_ok=True)

df = pd.read_csv(INPUT_FILE)

chem_cols = ["Calcium", "Magnesium", "Sodium", "Nitrate", "Sulphate", "pH_Value", "Hardness_dH", "WQI"]
for c in chem_cols:
    df[c] = pd.to_numeric(df[c], errors="coerce")

top10 = df.sort_values("WQI", ascending=True).head(10)        # best (lower WQI)
bottom10 = df.sort_values("WQI", ascending=False).head(10)   # lower-ranked (higher WQI)

vars_focus = ["Hardness_dH", "Calcium", "Sulphate", "Nitrate", "WQI"]

for var in vars_focus:
    a = top10[var].dropna()
    b = bottom10[var].dropna()
    if a.empty or b.empty:
        continue

    plt.figure(figsize=(6, 4))
    plt.boxplot([a, b], labels=["Top 10", "Bottom 10"], showfliers=True)
    plt.title(f"{var}: Top 10 vs Bottom 10 PLZs")
    plt.ylabel(var)
    plt.tight_layout()

    out_path = os.path.join(OUT_DIR, f"boxplot_top_vs_bottom_{var}.png")
    plt.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close()

print(f"Saved Top vs Bottom boxplots to: {OUT_DIR}/")
