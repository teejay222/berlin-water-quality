import pandas as pd
import matplotlib.pyplot as plt

# 1. Load the data - Trying both comma and semicolon just in case
try:
    df = pd.read_csv('Berlin_Compliance_Index_PLZ.csv', sep=None, engine='python')
    df.columns = df.columns.str.strip().str.replace(r'[^\w\s]', '', regex=True)
    print(f"✅ Columns found in your file: \n{list(df.columns)}")
except Exception as e:
    print(f"❌ Load Error: {e}")
    exit()

# 2. Automatically find the best matches for your columns
def find_col(targets, current_cols):
    for t in targets:
        for c in current_cols:
            if t.lower() in c.lower():
                return c
    return None

col_mineral_score = find_col(['MineralScore', 'Mineral_Score'], df.columns)
col_compliance_score = find_col(['CDI', 'Compliance_Score'], df.columns)
col_mineral_rank = find_col(['MineralRank', 'Mineral_Rank'], df.columns)
col_compliance_rank = find_col(['CDIRank', 'CDI_Rank'], df.columns)

# 3. Run Math if matches found
print("\n--- Correlation Results ---")
if col_mineral_score and col_compliance_score:
    df[col_mineral_score] = pd.to_numeric(df[col_mineral_score], errors='coerce')
    df[col_compliance_score] = pd.to_numeric(df[col_compliance_score], errors='coerce')
    
    score_corr = df[col_mineral_score].corr(df[col_compliance_score])
    print(f"📈 Score Correlation ({col_mineral_score} vs {col_compliance_score}): {score_corr:.4f}")
    
    # Plotting
    plt.figure(figsize=(6, 5))
    plt.scatter(df[col_mineral_score], df[col_compliance_score], alpha=0.6, color='blue')
    plt.title(f"Score Correlation: {score_corr:.2f}")
    plt.xlabel("Mineral Score")
    plt.ylabel("Compliance (CDI)")
    plt.grid(True)
    plt.show()
else:
    print(f"❌ Still missing columns. I found {col_mineral_score} and {col_compliance_score}")

if col_mineral_rank and col_compliance_rank:
    df[col_mineral_rank] = pd.to_numeric(df[col_mineral_rank], errors='coerce')
    df[col_compliance_rank] = pd.to_numeric(df[col_compliance_rank], errors='coerce')
    
    rank_corr = df[col_mineral_rank].corr(df[col_compliance_rank], method='spearman')
    print(f"📊 Rank Correlation ({col_mineral_rank} vs {col_compliance_rank}): {rank_corr:.4f}")