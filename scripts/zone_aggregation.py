import pandas as pd
import numpy as np

# ============================================
# Load Mittelwert-only cleaned dataset
# ============================================
df = pd.read_csv("../data/processed/BWB_Cleaned_Final.csv")

# ============================================
# Select only Mittelwert columns
# ============================================
value_cols = [c for c in df.columns if "Mittelwert" in c]

# --- NEW: CLEAN AND CONVERT TO NUMERIC ---
for col in value_cols:
    # 1. Ensure column is string to use string methods
    df[col] = df[col].astype(str)
    # 2. Replace German comma with decimal dot
    df[col] = df[col].str.replace(',', '.')
    # 3. Remove "less than" signs or other non-numeric markers
    df[col] = df[col].str.replace('<', '')
    # 4. Convert to numeric, turning text like "n.n." into NaN (not a number)
    df[col] = pd.to_numeric(df[col], errors='coerce')

# ============================================
# Compute descriptive statistics across PLZ
# ============================================
# Added numeric_only=True to ensure pandas only processes numbers
desc = pd.DataFrame({
    "mean_PLZ": df[value_cols].mean(numeric_only=True),
    "median_PLZ": df[value_cols].median(numeric_only=True),
    "std_PLZ": df[value_cols].std(numeric_only=True),
    "cv_PLZ": df[value_cols].std(numeric_only=True) / df[value_cols].mean(numeric_only=True),
    "q1_PLZ": df[value_cols].quantile(0.25, numeric_only=True),
    "q3_PLZ": df[value_cols].quantile(0.75, numeric_only=True),
    "iqr_PLZ": df[value_cols].quantile(0.75, numeric_only=True) - df[value_cols].quantile(0.25, numeric_only=True),
    "count_PLZ": df[value_cols].count() # Count works on non-null values
})

# Reset index for readability
desc = desc.reset_index().rename(columns={"index": "Parameter"})

# ============================================
# Save results
# ============================================
desc.to_csv("../data/processed/Berlin_Descriptive_Stats_PLZ_Level.csv", index=False)

print("===================================")
print("Descriptive statistics completed.")
print("Parameters analyzed:", len(desc))
print("Saved to: Berlin_Descriptive_Stats_PLZ_Level.csv")
print("===================================")