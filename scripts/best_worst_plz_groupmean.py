import pandas as pd

# Load final PLZ-level dataset
df = pd.read_csv("../data/results/PLZ_WQI_Results2.csv")

# Ensure numeric columns
chem_cols = [
    "Calcium",
    "Magnesium",
    "Sodium",
    "Nitrate",
    "Sulphate",
    "pH_Value",
    "Hardness_dH"
]

df[chem_cols] = df[chem_cols].apply(pd.to_numeric, errors="coerce")

# Select Top 10 and Bottom 10 by WQI
top10 = df.sort_values("WQI", ascending=True).head(10)
bottom10 = df.sort_values("WQI", ascending=False).head(10)

# Compute means
top_means = top10[chem_cols].mean()
bottom_means = bottom10[chem_cols].mean()

# Combine into one comparison table
comparison = pd.DataFrame({
    "Top 10 PLZs (Mean)": top_means,
    "Bottom 10 PLZs (Mean)": bottom_means,
    "Difference (Bottom - Top)": bottom_means - top_means
})

# Clean formatting
comparison = comparison.round(3)

print(comparison)

# Optional: save
comparison.to_csv("../data/results/Top_vs_Bottom_PLZ_Chemistry.csv")
