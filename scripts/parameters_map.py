import pandas as pd
import geopandas as gpd
import folium
from branca.colormap import LinearColormap
import numpy as np
from folium.plugins import Search

# -----------------------------
# 1) Load and Aggressive Cleaning
# -----------------------------
gdf = gpd.read_file("../data/raw/plz.geojson")
df_min = pd.read_csv("../data/results/Berlin_Mineralization_Final.csv")
df_comp = pd.read_csv("../data/results/Berlin_Compliance_Index_PLZ.csv")

# Clean headers and PLZ strings
df_min.columns = df_min.columns.str.strip()
df_comp.columns = df_comp.columns.str.strip()

if "plz" in gdf.columns: gdf = gdf.rename(columns={"plz": "PLZ"})
gdf["PLZ"] = gdf["PLZ"].astype(str).str.strip()

for d in [df_min, df_comp]:
    d["PLZ"] = d["PLZ"].astype(str).str.split(".").str[0].str.strip()

df_combined = pd.merge(df_min, df_comp, on="PLZ", how="outer", suffixes=('', '_drop'))
df_combined = df_combined.loc[:, ~df_combined.columns.str.contains('_drop')]

# -----------------------------
# 2) Data Cleaning Logic
# -----------------------------
def clean_numeric(x):
    if pd.isna(x): return np.nan
    s = str(x).strip().replace(',', '.')
    if s.startswith('<'):
        try: return float(s[1:]) / 2.0
        except: return np.nan
    try: return float(s)
    except: return np.nan

target_cols = [
    "Blei", "Hardness_dH", "Calcium_Overall_Mean", "Magnesium_Overall_Mean", 
    "Natrium_Overall_Mean", "Nitrat_Overall_Mean", "Sulfat_Overall_Mean", 
    "Chlorid_Overall_Mean", "pH_Werta_Overall_Mean", "el_Leitfahigkeit_25_C_a_Overall_Mean"
]

for col in target_cols:
    if col in df_combined.columns:
        df_combined[col] = df_combined[col].apply(clean_numeric)

gdf_merged = gdf.merge(df_combined, on="PLZ", how="left")

# -----------------------------
# 3) Build Map
# -----------------------------
# We use a dark background to make the white text pop
m = folium.Map(location=[52.52, 13.40], zoom_start=11, tiles="CartoDB dark_matter")

params = {
    "Blei":                   {"name": "⚠️ Lead (Blei)",      "colors": ["#1a9641", "#ffffbf", "#d7191c"]},
    "Hardness_dH":            {"name": "🧼 Hardness (°dH)",   "colors": ["#1a9641", "#ffffbf", "#d7191c"]},
    "Calcium_Overall_Mean":   {"name": "🦴 Calcium",          "colors": ["#1a9641", "#ffffbf", "#d7191c"]},
    "Magnesium_Overall_Mean": {"name": "🧠 Magnesium",        "colors": ["#1a9641", "#ffffbf", "#d7191c"]},
    "Natrium_Overall_Mean":   {"name": "🧂 Sodium",           "colors": ["#1a9641", "#ffffbf", "#d7191c"]},
    "Nitrat_Overall_Mean":    {"name": "🧪 Nitrate",          "colors": ["#1a9641", "#ffffbf", "#d7191c"]},
    "Sulfat_Overall_Mean":    {"name": "⚗️ Sulphate",         "colors": ["#1a9641", "#ffffbf", "#d7191c"]},
    "Chlorid_Overall_Mean":   {"name": "🌊 Chloride",         "colors": ["#1a9641", "#ffffbf", "#d7191c"]},
    "pH_Werta_Overall_Mean":  {"name": "🧪 pH Level",         "colors": ["#d7191c", "#1a9641", "#d7191c"]},
    "el_Leitfahigkeit_25_C_a_Overall_Mean": {"name": "⚡ Conductivity", "colors": ["#1a9641", "#ffffbf", "#d7191c"]}
}

# Add parameter layers
for col, info in params.items():
    if col not in gdf_merged.columns: continue
    clean_series = gdf_merged[col].dropna()
    if clean_series.empty: continue
    
    color_scale = LinearColormap(colors=info["colors"], vmin=float(clean_series.min()), vmax=float(clean_series.max()))
    fg = folium.FeatureGroup(name=info["name"], show=False, overlay=True)
    
    folium.GeoJson(
        gdf_merged,
        style_function=lambda feature, col=col, color_scale=color_scale: {
            "fillOpacity": 0.6, "weight": 1, "color": "white",
            "fillColor": "#333333" if pd.isna(feature["properties"].get(col)) else color_scale(float(feature["properties"].get(col)))
        },
        tooltip=folium.features.GeoJsonTooltip(fields=["PLZ", col], aliases=["📍 PLZ:", f"{info['name']}:"])
    ).add_to(fg)
    fg.add_to(m)

# -----------------------------
# 4) PERMANENT PLZ LABELS (Overlay)
# -----------------------------
# Placing this AFTER the parameter layers ensures it stays on top
labels_fg = folium.FeatureGroup(name="📍 PLZ Labels", show=True, control=True)
for _, row in gdf_merged.iterrows():
    centroid = row.geometry.centroid
    if not pd.isna(row['PLZ']):
        folium.Marker(
            location=[centroid.y, centroid.x],
            icon=folium.DivIcon(
                # Text is now 6pt for a cleaner look
                html=f'''<div style="font-size: 6pt; color: white; font-family: sans-serif; 
                        font-weight: bold; text-align: center; pointer-events: none;
                        text-shadow: 1px 1px 2px black;">{row["PLZ"]}</div>''',
                icon_size=(30,10),
                icon_anchor=(15,5)
            )
        ).add_to(labels_fg)
labels_fg.add_to(m)

# -----------------------------
# 5) Search & UI
# -----------------------------
folium.LayerControl(collapsed=False).add_to(m)

# Enable Search on the GeoJSON structure
Search(
    layer=fg, # Searches based on the last added data layer
    geom_type='Polygon',
    placeholder='Search PLZ (e.g. 10115)',
    collapsed=False,
    search_label='PLZ'
).add_to(m)

m.save("../outputs/visualizations/Berlin_Master_Final_v3.html")
print("✅ Map ready! PLZ labels are now permanent and smaller.")