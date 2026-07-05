import pandas as pd
import numpy as np

# ============================================================
# CONFIG
# ============================================================

INPUT_CSV  = "../data/raw/city_comparison.xlsx"          # <- save your city table as this CSV
OUTPUT_CSV = "../data/results/City_Master_With_Indices.csv"

# Columns we will use for the two indices
MINERAL_PARAMS = ["Calcium", "Magnesium", "Sodium", "Sulphate"]            # mineralization
CWQI_PARAMS    = ["Calcium", "Magnesium", "Sodium", "Sulphate", "Nitrate", "pH"]  # overall cWQI (no hardness)

# ------------------------------------------------------------
# Reference values ("Si") for cWQI in mg/L (and pH)
# These are guideline anchors for *comparative deviation*.
# If you want to swap to EU/WHO exact values later, edit here only.
# ------------------------------------------------------------
CWQI_STANDARDS = {
    "Calcium":   {"Si": 200.0, "C0": 0.0},   # mg/L (anchor, not a health limit)
    "Magnesium": {"Si": 50.0,  "C0": 0.0},   # mg/L (anchor)
    "Sodium":    {"Si": 200.0, "C0": 0.0},   # mg/L (EU indicator value commonly used)
    "Nitrate":   {"Si": 50.0,  "C0": 0.0},   # mg/L (EU/WHO guideline)
    "Sulphate":  {"Si": 250.0, "C0": 0.0},   # mg/L (EU indicator value commonly used)
    "pH":        {"Si": 9.5,   "C0": 7.0},   # unitless; use ideal 7.0 and upper bound 9.5
}

# ------------------------------------------------------------
# Mineralization index normalization anchors (Si) in mg/L
# These are just scaling constants (not limits).
# Use "max across cities" so the score is stable and interpretable.
# ------------------------------------------------------------
def build_mineral_si(df: pd.DataFrame) -> dict:
    si = {}
    for p in MINERAL_PARAMS:
        vmax = pd.to_numeric(df[p], errors="coerce").max()
        # avoid division by zero
        si[p] = {"Si": float(vmax) if pd.notna(vmax) and vmax > 0 else 1.0, "C0": 0.0}
    return si


# ============================================================
# HELPERS
# ============================================================

def coerce_numeric(series: pd.Series) -> pd.Series:
    """
    Convert values like '<1' or '2.5*' to numeric.
    Strategy:
      - if '<x' -> take x/2 (conservative midpoint)
      - strip trailing non-numeric chars like '*'
    """
    s = series.astype(str).str.strip()

    # handle "<x" as x/2
    mask_lt = s.str.match(r"^<\s*\d+(\.\d+)?$")
    if mask_lt.any():
        x = s[mask_lt].str.replace("<", "", regex=False).str.strip().astype(float)
        s.loc[mask_lt] = (x / 2).astype(str)

    # remove any trailing footnote markers like "*"
    s = s.str.replace(r"[^\d\.\-]+$", "", regex=True)

    return pd.to_numeric(s, errors="coerce")


def weighted_index(row: pd.Series, standards: dict) -> float:
    """
    Weighted Arithmetic Index:
      Qi = ((Ci - C0) / (Si - C0)) * 100
      Wi = 1/Si
      Index = sum(Qi*Wi)/sum(Wi)
    Missing params are skipped.
    """
    w_sum = 0.0
    qw_sum = 0.0

    for p, std in standards.items():
        if p not in row or pd.isna(row[p]):
            continue
        Ci = float(row[p])
        Si = float(std["Si"])
        C0 = float(std["C0"])

        # guard
        if Si == C0:
            continue

        Qi = ((Ci - C0) / (Si - C0)) * 100.0
        Wi = 1.0 / Si if Si != 0 else 0.0

        qw_sum += Qi * Wi
        w_sum += Wi

    return (qw_sum / w_sum) if w_sum > 0 else np.nan


def classify_cwqi(x: float) -> str:
    if pd.isna(x):
        return "No Data"
    if x <= 25:
        return "Excellent"
    if x <= 50:
        return "Good"
    if x <= 75:
        return "Poor"
    if x <= 100:
        return "Very Poor"
    return "Unsuitable"


# ============================================================
# MAIN
# ============================================================

# 1) Load
df = pd.read_excel(INPUT_CSV)
df.columns = df.columns.str.strip()

# 2) Clean numeric columns
for col in ["Calcium", "Magnesium", "Sodium", "Sulphate", "Nitrate", "pH"]:
    if col not in df.columns:
        raise ValueError(f"Missing required column: {col}")
    df[col] = coerce_numeric(df[col])

# 3) Mineralization Index (relative, cross-city)
MINERAL_STANDARDS = build_mineral_si(df)
df["Mineral_Index"] = df.apply(lambda r: weighted_index(r, MINERAL_STANDARDS), axis=1)

# Rank: higher mineralization = higher index
df["Mineral_Rank"] = df["Mineral_Index"].rank(method="dense", ascending=False)

# Percentile: higher = more mineral-rich
df["Mineral_Percentile"] = df["Mineral_Index"].rank(pct=True) * 100
df["Mineral_Percentile"] = df["Mineral_Percentile"].round(1)

# 4) City cWQI (comparative, no hardness)
# Ensure we only use the columns we said we would use (no double counting)
cwqi_stds = {k: v for k, v in CWQI_STANDARDS.items() if k in CWQI_PARAMS}
df["cWQI"] = df.apply(lambda r: weighted_index(r, cwqi_stds), axis=1)

# Rank: lower cWQI = closer to references = "better"
df["cWQI_Rank"] = df["cWQI"].rank(method="dense", ascending=True)

# Percentile: higher = better
df["cWQI_Percentile"] = (1 - df["cWQI"].rank(pct=True)) * 100
df["cWQI_Percentile"] = df["cWQI_Percentile"].round(1)

df["cWQI_Class"] = df["cWQI"].apply(classify_cwqi)

# 5) Format + save
df["Mineral_Index"] = df["Mineral_Index"].round(2)
df["cWQI"] = df["cWQI"].round(2)

# Keep your original columns, but also create a clean output view
out_cols = [
    "City", "Country", "Year",
    "Calcium", "Magnesium", "Sodium", "Sulphate", "Nitrate", "pH",
    "Mineral_Index", "Mineral_Rank", "Mineral_Percentile",
    "cWQI", "cWQI_Class", "cWQI_Rank", "cWQI_Percentile",
]

# Some files might have slightly different year column name; handle it
if "Year" not in df.columns and "Year_Period" in df.columns:
    df = df.rename(columns={"Year_Period": "Year"})
elif "Year" not in df.columns and "Year/Period" in df.columns:
    df = df.rename(columns={"Year/Period": "Year"})

# Ensure out_cols exist
missing_out = [c for c in out_cols if c not in df.columns]
if missing_out:
    # If Year column name differed and rename didn't catch, just drop it from view
    missing_out_no_year = [c for c in missing_out if c != "Year"]
    if missing_out_no_year:
        raise ValueError(f"Output columns missing: {missing_out_no_year}")
    out_cols = [c for c in out_cols if c != "Year"]

df[out_cols].to_csv(OUTPUT_CSV, index=False)

print("✅ Done.")
print(f"Saved: {OUTPUT_CSV}")
print("\nPreview:")
print(df[out_cols].sort_values("cWQI_Rank").to_string(index=False))
