import pandas as pd
import unicodedata
import re

# ============================================
# Helper function: Clean column names
# ============================================
def clean_column(col):
    # 1. Normalize unicode (fix hidden characters)
    col = unicodedata.normalize("NFKD", col)

    # 2. Replace German umlauts
    col = col.replace("ä", "ae").replace("ö", "oe").replace("ü", "ue")
    col = col.replace("Ä", "Ae").replace("Ö", "Oe").replace("Ü", "Ue")
    col = col.replace("ß", "ss")

    # 3. Remove any remaining accents/diacritics
    col = "".join(c for c in col if not unicodedata.combining(c))

    # 4. Replace non-alphanumeric with underscores
    col = re.sub(r"[^A-Za-z0-9]+", "_", col)

    # 5. Remove double underscores
    col = re.sub(r"_+", "_", col)

    # 6. Remove trailing underscores
    col = col.strip("_")

    return col


# ============================================
# 1. Load merged dataset
# ============================================
df = pd.read_csv("../data/processed/BWB_Master_Merged.csv")

# ============================================
# 2. Clean ALL column names first
# ============================================
df.columns = [clean_column(c) for c in df.columns]

# ============================================
# 3. Identify Mittelwert columns
# ============================================
mittelwert_cols = [c for c in df.columns if "Mittelwert" in c]

# ============================================
# 4. Identify first-table columns (non-Min/Max)
# ============================================
drop_patterns = ["Minimalwert", "Maximalwert", "Einheit", "Verfahren"]

first_table_cols = [
    c for c in df.columns
    if not any(pattern in c for pattern in drop_patterns)
    and "Mittelwert" not in c
]

# Always keep these if they exist
always_keep = [col for col in ["PLZ", "Versorgungszone", "Table_Source"] if col in df.columns]

# ============================================
# 5. Combine final columns
# ============================================
final_cols = list(dict.fromkeys(always_keep + first_table_cols + mittelwert_cols))

clean_df = df[final_cols]

# ============================================
# 6. Save cleaned file
# ============================================
clean_df.to_csv("../data/processed/BWB_Cleaned_Mittelwert_Only.csv", index=False)

print("===================================")
print("CLEANING COMPLETE")
print("Original columns:", len(df.columns))
print("Final columns:", len(clean_df.columns))
print("Saved file: BWB_Cleaned_Mittelwert_Only.csv")
print("Column names now safe for Excel/Python/GIS.")
print("===================================")
