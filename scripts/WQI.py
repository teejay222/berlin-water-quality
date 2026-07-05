import pandas as pd
import numpy as np

# -------------------------------------------------
# 1. Load PLZ-level data (mmol/L, pH, °dH)
# -------------------------------------------------
df = pd.read_csv("../data/processed/Berlin_PLZ_Analytical_Table.csv")

# -------------------------------------------------
# 2. Standards converted to mmol/L
# -------------------------------------------------
STANDARDS = {
    
    "Sodium":      {"Si": 8.70, "C0": 0},
    "Nitrate":     {"Si": 0.81, "C0": 0},
    "Sulphate":    {"Si": 2.60, "C0": 0},
    "pH_Value":    {"Si": 8.5,  "C0": 7.0},
    "Hardness_dH": {"Si": 16.8, "C0": 0}
}

# -------------------------------------------------
# 3. WQI calculation
# -------------------------------------------------
def compute_wqi(row):
    weighted_sum = 0
    weight_sum = 0

    for param, std in STANDARDS.items():
        Ci = row[param]
        Si = std["Si"]
        C0 = std["C0"]

        if pd.isna(Ci):
            continue

        Qi = ((Ci - C0) / (Si - C0)) * 100
        Wi = 1 / Si

        weighted_sum += Qi * Wi
        weight_sum += Wi

    return weighted_sum / weight_sum if weight_sum > 0 else np.nan

df["WQI"] = df.apply(compute_wqi, axis=1)

# -------------------------------------------------
# 4. Classification
# -------------------------------------------------
def classify_wqi(wqi):
    if wqi <= 25:
        return "Excellent"
    elif wqi <= 50:
        return "Good"
    elif wqi <= 75:
        return "Poor"
    elif wqi <= 100:
        return "Very Poor"
    else:
        return "Unsuitable"

df["WQI_Class"] = df["WQI"].apply(classify_wqi)


# -------------------------------------------------
# 5. Ranking PLZs by WQI (lower = better)
# -------------------------------------------------

# Absolute rank
# We remove .astype(int) here because NaN values cannot be integers.
# This will keep the rank as 1.0, 2.0, etc., and leave NaNs for empty rows.
df["WQI_Rank"] = df["WQI"].rank(method="dense", ascending=True)

# Percentile rank (0–100, higher = better quality)
df["WQI_Percentile"] = (1 - df["WQI"].rank(pct=True)) * 100

# Optional: rounded for presentation
df["WQI_Percentile"] = df["WQI_Percentile"].round(1)
df["WQI"] = df["WQI"].round(2)

# -------------------------------------------------
# 6. Save output
# -------------------------------------------------
df.to_csv("../data/results/PLZ_WQI_Results_Updated.csv", index=False)

print("WQI calculated with unit-consistent standards (mmol/L).")
