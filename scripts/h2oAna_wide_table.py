import pandas as pd

# ============================================================
# CONFIG
# ============================================================

INPUT_FILE = "../data/processed/BWB_Water_Data_h2oAna_CLEAN.csv"
OUTPUT_CSV = "../data/processed/BWB_Water_Data_h2oAna_WIDE.csv"
#OUTPUT_XLSX = "BWB_Water_Data_h2oAna_WIDE.xlsx"

# ============================================================
# LOAD CLEAN h2oAna
# ============================================================

df = pd.read_csv(INPUT_FILE, encoding="utf-8")

print("Loaded rows:", len(df))

# ============================================================
# REMOVE JUNK COLUMNS
# (Anything starting with 'Für diese Postleitzahl...' is dropped)
# ============================================================

junk_cols = [c for c in df.columns if "Für diese" in c]
df = df.drop(columns=junk_cols)

# ============================================================
# REMOVE EMPTY ROWS (rows that only contain zone title)
# ============================================================

df = df[df["Parameter"].notna()].copy()
df = df[df["Parameter"].str.strip() != ""].copy()

print("Rows after removing placeholders:", len(df))

# ============================================================
# BUILD WIDE COLUMN NAMES
# ============================================================

# Shorten the zone name (Versorgungszone 1 → V1)
df["ZoneShort"] = df["Versorgungszone"].str.replace("Versorgungszone ", "V", regex=False)

# Create names like: Calcium_V1_Minimalwert
df["Col_Min"] = df["Parameter"].str.strip() + "_" + df["ZoneShort"] + "_Minimalwert"
df["Col_Max"] = df["Parameter"].str.strip() + "_" + df["ZoneShort"] + "_Maximalwert"
df["Col_Mean"] = df["Parameter"].str.strip() + "_" + df["ZoneShort"] + "_Mittelwert"

# ============================================================
# CREATE WIDE TABLE (PIVOT)
# ============================================================

# 1 pivot per type (Min, Max, Mean)
# FIX: Using pivot_table with aggfunc='first' to handle duplicates
wide_min = df.pivot_table(index="PLZ", columns="Col_Min", values="Minimalwert", aggfunc='first')
wide_max = df.pivot_table(index="PLZ", columns="Col_Max", values="Maximalwert", aggfunc='first')
wide_mean = df.pivot_table(index="PLZ", columns="Col_Mean", values="Mittelwert", aggfunc='first')

# Concatenate side-by-side
wide = pd.concat([wide_min, wide_max, wide_mean], axis=1)

# Sort columns alphabetically for neatness
wide = wide.sort_index(axis=1)

# Reset index so PLZ is a normal column
wide = wide.reset_index()

print("Final wide dataframe shape:", wide.shape)

# ============================================================
# SAVE FILES
# ============================================================

wide.to_csv(OUTPUT_CSV, index=False, encoding="utf-8")
#wide.to_excel(OUTPUT_XLSX, index=False)

print("\n==========================================")
print("✅ h2oAna WIDE conversion completed!")
print(f"Saved CSV: {OUTPUT_CSV}")
#print(f"Saved XLSX: {OUTPUT_XLSX}")
print("==========================================")