import pandas as pd
import numpy as np

# 1. Load the file
df = pd.read_csv("../data/processed/Berlin_PLZ_Analytical_Table.csv")
df.columns = df.columns.str.strip()

# ---- Convert text to numbers to prevent TypeError (Comma fix) ----
for col in ["Sodium", "Sulphate", "Hardness_dH", "Electrical_Conductivity"]:
    if col in df.columns:
        df[col] = pd.to_numeric(df[col].astype(str).str.replace(',', '.'), errors='coerce')

# ---- Standards (Formula Inputs) ----
STANDARDS = {
    "Sodium":                  {"Si": 8.70,   "C0": 0.0}, 
    "Sulphate":                {"Si": 2.60,   "C0": 0.0}, 
    "Hardness_dH":             {"Si": 14.0,   "C0": 0.0}, 
    "Electrical_Conductivity": {"Si": 1000.0, "C0": 0.0}, 
}

# ---- Calculation Engine ----
def mineral_score(row):
    # STRICT CHECK: If any required column is missing data for this row, return NaN
    if row[list(STANDARDS.keys())].isna().any(): 
        return np.nan 
        
    weighted_sum, weight_sum = 0.0, 0.0
    for p, std in STANDARDS.items():
        ci = row[p]
        qi = ((ci - std["C0"]) / (std["Si"] - std["C0"])) * 100.0
        wi = 1.0 / std["Si"]
        weighted_sum += qi * wi
        weight_sum += wi
        
    return weighted_sum / weight_sum if weight_sum else np.nan

# ---- Apply Calculations ----
df["Mineral_Score"] = df.apply(mineral_score, axis=1)

# ---- Ranking and Percentiles ----
df["Mineral_Rank"] = df["Mineral_Score"].rank(method="dense", ascending=True)
df["Purity_Percentile"] = (1 - df["Mineral_Score"].rank(pct=True)) * 100

def cls(p):
    if pd.isna(p): return "No Data"
    if p >= 80: return "Low Mineralization"
    if p >= 50: return "Moderate Mineralization"
    if p >= 20: return "Elevated Mineralization"
    return "High Mineralization"

df["Mineralization_Class"] = df["Purity_Percentile"].apply(cls)

# ---- Sort and Save ----
df = df.sort_values("Mineral_Rank")
df.to_csv("../data/results/Berlin_Mineralization_Final.csv", index=False)

# ---- Quick Check ----
print("\n--- DATA PROCESSED ---")
print(df[["PLZ", "Electrical_Conductivity", "Mineral_Score", "Mineral_Rank", "Purity_Percentile"]].head(10))