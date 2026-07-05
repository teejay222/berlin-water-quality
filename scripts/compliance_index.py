import pandas as pd
import numpy as np

INPUT  = "../data/processed/PLZ_Parameter_Means.csv"
OUTPUT = "../data/results/Berlin_Compliance_Index_PLZ.csv"

# -----------------------------
# Helpers
# -----------------------------
def parse_val(x):
    if pd.isna(x): 
        return np.nan
    s = str(x).strip().replace(",", ".")
    if s == "" or s.lower() in {"nan", "none"}:
        return np.nan

    if s.startswith("<"):
        try:
            return float(s[1:].strip()) / 2.0
        except:
            return np.nan

    if " - " in s:
        a, b = s.split(" - ", 1)
        try:
            return (float(a.strip()) + float(b.strip())) / 2.0
        except:
            return np.nan

    try:
        return float(s)
    except:
        return np.nan

def mgL_to_mmolL(mgL, molar_mass_g_mol):
    # mmol/L = mg/L / (g/mol)
    return mgL / molar_mass_g_mol

# -----------------------------
# Load + clean headers
# -----------------------------
df = pd.read_csv(INPUT)
df.columns = df.columns.str.strip()
df["PLZ"] = df["PLZ"].astype(str).str.strip()

# keep real PLZ rows only
df = df[df["PLZ"].str.match(r"^\d{5}$")].copy()

# -----------------------------
# WHO/EU limits (DEFINE in mg/L)
# then convert to mmol/L to match your h2oAna ion columns
# -----------------------------
# EU/WHO typical values:
# Nitrate 50 mg/L, Chloride 250 mg/L, Sulphate 250 mg/L, pH 6.5-9.5
# Lead 10 µg/L = 0.01 mg/L
# TOC often treated as indicator; you can keep 5 mg/L as a pragmatic threshold (document as "indicator")
NO3_LIMIT_mmol = mgL_to_mmolL(50, 62.0049)      # ≈ 0.806
CL_LIMIT_mmol  = mgL_to_mmolL(250, 35.453)      # ≈ 7.05
SO4_LIMIT_mmol = mgL_to_mmolL(250, 96.06)       # ≈ 2.60

STANDARDS = {
    # mmol/L columns (match your dataset)
    "Nitrat_Overall_Mean":   {"type": "upper", "Si": NO3_LIMIT_mmol},
    "Chlorid_Overall_Mean":  {"type": "upper", "Si": CL_LIMIT_mmol},
    "Sulfat_Overall_Mean":   {"type": "upper", "Si": SO4_LIMIT_mmol},

    # mg/L columns
    "TOC_Overall_Mean":      {"type": "upper", "Si": 5.0},

    # lead is mg/L in your table (even if extremely small)
    "Blei":                  {"type": "upper", "Si": 0.01},

    # pH
    "pH_Werta_Overall_Mean": {"type": "range", "lo": 6.5, "hi": 9.5},
}

# sanity: confirm columns exist
missing = [c for c in STANDARDS if c not in df.columns]
if missing:
    raise ValueError(f"Missing required columns in file: {missing}")

# -----------------------------
# Compute CDI (lower = better compliance)
# qi = 100*(Ci/Si) for upper limits
# pH: 0 penalty if inside range; else penalty proportional to distance
# weights: 1/Si for upper limits, 1 for pH
# -----------------------------
def compute_cdi(row):
    wsum = 0.0
    wtot = 0.0

    for col, rule in STANDARDS.items():
        Ci = parse_val(row[col])
        if np.isnan(Ci):
            continue

        if rule["type"] == "upper":
            Si = rule["Si"]
            qi = 100.0 * (Ci / Si)
            wi = 1.0 / Si
        else:
            lo, hi = rule["lo"], rule["hi"]
            if lo <= Ci <= hi:
                qi = 0.0
            else:
                dist = (lo - Ci) if Ci < lo else (Ci - hi)
                qi = 100.0 * (dist / (hi - lo))
            wi = 1.0

        wsum += qi * wi
        wtot += wi

    return (wsum / wtot) if wtot else np.nan

df["CDI"] = df.apply(compute_cdi, axis=1)

# ranks / percentiles
df["CDI_Rank"] = df["CDI"].rank(method="dense", ascending=True)
df["CDI_Percentile"] = (1 - df["CDI"].rank(pct=True)) * 100
df["CDI"] = df["CDI"].round(2)
df["CDI_Percentile"] = df["CDI_Percentile"].round(1)

def classify(x):
    if pd.isna(x): return "No Data"
    if x <= 10: return "Very High Compliance"
    if x <= 25: return "High Compliance"
    if x <= 50: return "Moderate Compliance"
    if x <= 100: return "Low Compliance"
    return "Potential Concern"

df["CDI_Class"] = df["CDI"].apply(classify)

# save
df.to_csv(OUTPUT, index=False)

print("Saved:", OUTPUT)
print("Limits used (converted where needed):")
print("NO3 (mmol/L):", round(NO3_LIMIT_mmol, 3), "| Cl (mmol/L):", round(CL_LIMIT_mmol, 2), "| SO4 (mmol/L):", round(SO4_LIMIT_mmol, 2))
print(df[["PLZ","CDI","CDI_Class"]].sort_values("CDI").head(10))
print(df[["PLZ","CDI","CDI_Class"]].sort_values("CDI", ascending=False).head(10))
