import pandas as pd

# ============================================================
# CONFIG
# ============================================================

H2OWERTE_FILE = "../data/processed/BWB_Water_Data_h2owerte_CLEAN.csv"
H2OANA_WIDE_FILE = "../data/processed/BWB_Water_Data_h2oAna_WIDE.csv"

OUTPUT_CSV = "../data/processed/BWB_Master_Merged.csv"
#OUTPUT_XLSX = "BWB_Master_Merged.xlsx"

# ============================================================
# LOAD BOTH TABLES
# ============================================================

h2owerte = pd.read_csv(H2OWERTE_FILE, encoding="utf-8")
h2oana_wide = pd.read_csv(H2OANA_WIDE_FILE, encoding="utf-8")

print("Loaded:")
print(" - h2owerte rows:", len(h2owerte))
print(" - h2oAna wide rows:", len(h2oana_wide))

# ============================================================
# MERGE ON PLZ
# ============================================================

merged = pd.merge(
    h2owerte,
    h2oana_wide,
    on="PLZ",
    how="outer",     # Keep ALL PLZs from both tables
    suffixes=("_phys", "_chem")
)

print("Merged dataset shape:", merged.shape)

# ============================================================
# SAVE RESULTS
# ============================================================

merged.to_csv(OUTPUT_CSV, index=False, encoding="utf-8")
#merged.to_excel(OUTPUT_XLSX, index=False)

print("\n==========================================")
print("✅ MERGE COMPLETE — MASTER DATASET READY")
print(f"Saved CSV:  {OUTPUT_CSV}")
#print(f"Saved XLSX: {OUTPUT_XLSX}")
print("==========================================")
