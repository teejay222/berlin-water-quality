import pandas as pd

# Load source datasets
h2owerte = pd.read_csv("../data/processed/BWB_Water_Data_h2owerte_CLEAN.csv", encoding="utf-8")
h2oana = pd.read_csv("../data/processed/BWB_Water_Data_h2oAna_WIDE.csv", encoding="utf-8")

# Load merged dataset
merged = pd.read_csv("../data/processed/BWB_Master_Merged.csv", encoding="utf-8")

print("Files loaded.")

# ============================================================
# ALIGN COLUMN NAMES
# (Merged columns have suffixes like "_phys" and "_chem")
# ============================================================

# Physical columns
phys_source_cols = [c for c in h2owerte.columns if c != "PLZ"]
phys_merged_cols = {c.replace("_phys", ""): c for c in merged.columns if c.endswith("_phys")}

# Chemical columns
chem_source_cols = [c for c in h2oana.columns if c != "PLZ"]
chem_merged_cols = {c.replace("_chem", ""): c for c in merged.columns if c.endswith("_chem") or "_V" in c}

# ============================================================
# CHECK VALUES FOR PHYSICAL DATA
# ============================================================

phys_mismatches = []

for _, row in h2owerte.iterrows():
    plz = row["PLZ"]
    merged_row = merged[merged["PLZ"] == plz]

    if merged_row.empty:
        continue

    merged_row = merged_row.iloc[0]

    for col in phys_source_cols:
        merged_col_name = phys_merged_cols.get(col)
        if merged_col_name is None:
            continue

        original_val = row[col]
        merged_val = merged_row[merged_col_name]

        # Compare allowing NaN correctly
        if pd.isna(original_val) and pd.isna(merged_val):
            continue

        if original_val != merged_val:
            phys_mismatches.append({
                "PLZ": plz,
                "column": col,
                "source_value": original_val,
                "merged_value": merged_val
            })

# ============================================================
# CHECK VALUES FOR CHEMICAL DATA
# ============================================================

chem_mismatches = []

for _, row in h2oana.iterrows():
    plz = row["PLZ"]
    merged_row = merged[merged["PLZ"] == plz]

    if merged_row.empty:
        continue

    merged_row = merged_row.iloc[0]

    for col in chem_source_cols:
        merged_col_name = chem_merged_cols.get(col)
        if merged_col_name is None:
            continue

        original_val = row[col]
        merged_val = merged_row[merged_col_name]

        if pd.isna(original_val) and pd.isna(merged_val):
            continue

        if original_val != merged_val:
            chem_mismatches.append({
                "PLZ": plz,
                "column": col,
                "source_value": original_val,
                "merged_value": merged_val
            })

# ============================================================
# REPORT RESULTS
# ============================================================

print("\n==========================")
print("PHYSICAL DATA MISMATCHES:")
print("==========================")

if len(phys_mismatches) == 0:
    print("✔ No mismatches in physical data!")
else:
    df_phys = pd.DataFrame(phys_mismatches)
    print(df_phys)

print("\n==========================")
print("CHEMICAL DATA MISMATCHES:")
print("==========================")

if len(chem_mismatches) == 0:
    print("✔ No mismatches in chemical data!")
else:
    df_chem = pd.DataFrame(chem_mismatches)
    print(df_chem)
