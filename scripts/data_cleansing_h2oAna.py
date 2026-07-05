import pandas as pd
import numpy as np

# ============================================================
# CONFIGURATION
# ============================================================

INPUT_FILE = "../data/raw/BWB_Water_Data_Consolidated-L.csv" 
OUTPUT_CSV = "../data/processed/BWB_Water_Data_h2oAna_CLEAN_WITH_ZONE.csv" # New file name

# ============================================================
# LOAD DATA
# ============================================================

# Use latin-1 encoding and semicolon separator
df = pd.read_csv(INPUT_FILE, encoding="latin-1", sep=";")

# Keep only the h2oAna table
FILTER_TABLE_NAME = "h2oAna"
df = df[df["Table_Source"].astype(str).str.strip().str.lower() == FILTER_TABLE_NAME.lower()].reset_index(drop=True)

print(f"Loaded {len(df)} total rows from {FILTER_TABLE_NAME}.")

if df.empty:
    print(f"ERROR: DataFrame is empty after filtering for 'Table_Source' == '{FILTER_TABLE_NAME}'. Exiting.")
    exit()

# ============================================================
# NEW STRATEGY: EXTRACT & FORWARD-FILL VERSORGUNGSZONE
# ============================================================

# 1. Identify rows that contain the Versorgungszone information (e.g., 'Versorgungszone 1')
zone_mask = df['Parameter'].astype(str).str.startswith('Versorgungszone')

# 2. Create the new column and populate only the rows that have the zone name
# We strip the text to keep just the zone name clean
df['Versorgungszone'] = np.where(zone_mask, df['Parameter'].astype(str).str.strip(), np.nan)

# 3. Use forward-fill (ffill) to propagate the zone name down to all rows until the next zone starts
df['Versorgungszone'] = df['Versorgungszone'].ffill()

# 4. Drop the rows that were only used to identify the zone
df = df[~zone_mask].reset_index(drop=True)

# ============================================================
# REMOVE REMAINING METADATA ROWS
# ============================================================

# These are the top-level headers and other non-data rows (like 'Zusammenfassung')
UNWANTED_PHRASES = [
    "Zusammengestellt", 
    "Analysezeitraum",
    "Trinkwasseranalyse",
    "Messwerte",
    "Stand:",
    "©",
    "Zusammen", # Matches "Zusammenfassung", "Minimalwert", etc.
    "Wasserart",
    "Parameter" # Matches the header row itself
    "a Messung vor Ort",
    "b Bei zentraler Dosierung von Phosphat" # Use a recognizable part of the long phrase
]

def is_metadata_row(row):
    """Returns True if row is a header or non-measurement metadata row."""
    cell_text = " ".join([str(v) for v in row.iloc[:3].dropna().values]).lower()
    return any(phrase.lower() in cell_text for phrase in UNWANTED_PHRASES)

metadata_mask = df.apply(is_metadata_row, axis=1)
num_metadata = metadata_mask.sum()
print(f"Found {num_metadata} remaining metadata/header rows to remove.")

clean_df = df[~metadata_mask].copy().reset_index(drop=True)

# ============================================================
# FINAL STRUCTURE AND SAVING
# ============================================================

print(f"Remaining real data rows: {len(clean_df)}")

# Define the final column order, placing the new Versorgungszone column first
initial_cols = [col for col in clean_df.columns if col not in ['Versorgungszone']]
new_column_order = ['PLZ', 'Versorgungszone'] + [col for col in initial_cols if col not in ['PLZ']]

clean_df = clean_df[new_column_order]

# Save outputs
clean_df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8")

print("\n==========================================")
print("✅ h2oAna CLEANING COMPLETE (Zone Retained)")
print(f"Saved clean CSV: {OUTPUT_CSV}")
print("==========================================")