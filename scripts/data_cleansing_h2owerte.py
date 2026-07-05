import pandas as pd

# ============================================================
# CONFIGURATION
# ============================================================

INPUT_FILE = "../data/raw/BWB_Water_Data_Consolidated.csv"
OUTPUT_CSV = "../data/processed/BWB_Water_Data_h2owerte_CLEAN.csv"
#OUTPUT_XLSX = "BWB_Water_Data_h2owerte_CLEAN.xlsx"

# ============================================================
# LOAD DATA
# ============================================================

df = pd.read_csv(INPUT_FILE, encoding="latin-1", sep=";")

# Keep only the h2owerte table
df = df[df["Table_Source"] == "h2owerte"].reset_index(drop=True)

# ============================================================
# CLEANING LOGIC
# ============================================================

# Confirm expected structure (3 rows per PLZ)
print(f"Total rows: {len(df)} — expected rows per PLZ: 3")

# Extract the first PLZ block (first 3 rows)
units_row = df.iloc[0]      # row 1 = units
limits_row = df.iloc[1]     # row 2 = legal limits

# Extract measurement rows (every 3rd row starting from index 2)
measured_rows = df.iloc[2::3].copy()

# Create the cleaned DataFrame:
clean_df = pd.DataFrame([units_row, limits_row])
clean_df = pd.concat([clean_df, measured_rows], ignore_index=True)

# ============================================================
# FINAL TOUCHES
# ============================================================

# Keep the same column order as original
clean_df = clean_df[df.columns]

# Save outputs
clean_df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8")
#clean_df.to_excel(OUTPUT_XLSX, index=False)

print("\n==========================================")
print("✅ CLEANING COMPLETE")
print(f"Saved clean CSV:  {OUTPUT_CSV}")
# print(f"Saved clean XLSX: {OUTPUT_XLSX}")
print("==========================================")
