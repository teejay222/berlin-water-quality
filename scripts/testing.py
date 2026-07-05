import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import numpy as np

# 1. Load your final mineralization file
df = pd.read_csv("../data/results/Berlin_Mineralization_Final.csv")
df.columns = df.columns.str.strip()

# 2. Select ONLY the parameters used in your formula
# This ensures the heatmap matches your calculation logic perfectly
target_cols = [
    "Sodium", 
    "Sulphate", 
    "Hardness_dH", 
    "Electrical_Conductivity", 
    "Mineral_Score"
]

# Filter and calculate correlation
corr_df = df[target_cols]
corr_matrix = corr_df.corr()

# 3. Create "Upper Triangle" Mask (removes the mirrored bottom half)
mask = np.triu(np.ones_like(corr_matrix, dtype=bool))

# 4. Generate the Heatmap
plt.figure(figsize=(10, 8))
sns.heatmap(corr_matrix, 
            mask=mask, 
            annot=True, 
            cmap='coolwarm', 
            fmt=".2f", 
            linewidths=0.5,
            square=True,
            cbar_kws={"shrink": .8})

plt.title('Correlation: Specific Mineralization Drivers vs. Score', fontsize=16, pad=20)
plt.xticks(rotation=45, ha='right')
plt.yticks(rotation=0)
plt.tight_layout()

# Save the visualization
plt.savefig('../outputs/plots/mineralization_correlation_heatmap.png')
plt.show()