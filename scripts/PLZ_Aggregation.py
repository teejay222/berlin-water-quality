import pandas as pd
import numpy as np

# 1. Load data
df = pd.read_csv("../data/processed/BWB_Cleaned_Final.csv")
df["PLZ"] = df["PLZ"].astype(str)

# 2. Define exactly what we are looking for
ph_cols = ["pH_Werta_V1_Mittelwert", "pH_Werta_V2_Mittelwert", "pH_Werta_V3_Mittelwert", 
           "pH_Werta_V4_Mittelwert", "pH_Werta_V5_Mittelwert", "pH_Werta_V6_Mittelwert", 
           "pH_Werta_V7_Mittelwert"]

params = {
    "Calcium": "Calcium_V",
    "Magnesium": "Magnesium_V",
    "Sodium": "Natrium_V",
    "Nitrate": "Nitrat_V",
    "Sulphate": "Sulfat_V"
}

hardness_col = "Gesamt_harte"

# 3. CLEANING FUNCTION: Force text to actual numbers
def force_numeric(val):
    if pd.isna(val): return np.nan
    # Remove German commas and symbols
    v = str(val).replace(',', '.').replace('<', '').strip()
    # Handle the mid-point if it's a range like "14-21"
    if '-' in v:
        try:
            parts = v.split('-')
            return (float(parts[0]) + float(parts[1])) / 2
        except: return np.nan
    return pd.to_numeric(v, errors='coerce')

# 4. Process the Columns
# This step prevents the "gluing" of numbers by converting to float first
all_target_cols = ph_cols + [hardness_col]
for p_base in params.values():
    for i in range(1, 8):
        all_target_cols.append(f"{p_base}{i}_Mittelwert")

for col in all_target_cols:
    if col in df.columns:
        df[col] = df[col].apply(force_numeric)

# 5. CALCULATE AVERAGES
# pH Average (Strictly the 7 columns)
existing_ph = [c for c in ph_cols if c in df.columns]
df["pH_Value"] = df[existing_ph].mean(axis=1)

# Other Parameter Averages
for clean_name, raw_prefix in params.items():
    cols = [f"{raw_prefix}{i}_Mittelwert" for i in range(1, 8) if f"{raw_prefix}{i}_Mittelwert" in df.columns]
    df[clean_name] = df[cols].mean(axis=1)

# 6. ASSEMBLE FINAL TABLE
final_cols = ["PLZ", "Calcium", "Magnesium", "Sodium", "Nitrate", "Sulphate", "pH_Value", hardness_col]
# Ensure we only pick columns that exist to avoid errors
existing_final = [c for c in final_cols if c in df.columns]
plz_output = df[existing_final].copy()

# Rename the hardness column at the end
if hardness_col in plz_output.columns:
    plz_output = plz_output.rename(columns={hardness_col: "Hardness_dH"})

# 7. COLLAPSE TO PLZ LEVEL AND ROUND
# This ensures that 17.5499999 becomes 17.55 and fixes the giant integer
plz_final = plz_output.groupby("PLZ", as_index=False).mean()
plz_final = plz_final.round(2)

# 8. Save
plz_final.to_csv("../data/processed/Berlin_PLZ_Analytical_Table.csv", index=False)

print("--- PROCESS COMPLETE ---")
print(f"Final columns: {list(plz_final.columns)}")