import pandas as pd
import geopandas as gpd
import folium
from branca.colormap import LinearColormap
import numpy as np
from folium.plugins import Search

# -----------------------------
# 1) Load and Merge Data
# -----------------------------
gdf = gpd.read_file("../data/raw/plz.geojson")
df_min = pd.read_csv("../data/results/Berlin_Mineralization_Final.csv")
df_comp = pd.read_csv("../data/results/Berlin_Compliance_Index_PLZ.csv")

# Aggressive Cleaning of Headers and PLZ
df_min.columns = df_min.columns.str.strip()
df_comp.columns = df_comp.columns.str.strip()

if "plz" in gdf.columns: gdf = gdf.rename(columns={"plz": "PLZ"})
gdf["PLZ"] = gdf["PLZ"].astype(str).str.strip()

for d in [df_min, df_comp]:
    d["PLZ"] = d["PLZ"].astype(str).str.split(".").str[0].str.strip()

# Merge both dataframes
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

# Clean all ranking columns
for col in ["CDI_Percentile", "Purity_Percentile", "CDI", "Mineral_Score"]:
    if col in df_combined.columns:
        df_combined[col] = df_combined[col].apply(clean_numeric)

gdf_merged = gdf.merge(df_combined, on="PLZ", how="left")

# -----------------------------
# 3) Build Map & Setup Colormaps
# -----------------------------
m = folium.Map(location=[52.52, 13.40], zoom_start=11, tiles="CartoDB dark_matter")

tooltip_style = "background-color:#222; color:#fff; font-family:sans-serif; border-radius:5px; padding:10px;"

# CDI Categorical Colors
cdi_colors = {
    "Very High Compliance": "#1a9641", "High Compliance": "#a6d96a", 
    "Good Compliance": "#ffffbf", "Moderate Compliance": "#fdae61", 
    "Acceptable Compliance": "#d7191c"
}

# Continuous Percentile Colormap (Shared for both rankings)
pct_colormap = LinearColormap(
    colors=["#d7191c", "#fdae61", "#ffffbf", "#a6d96a", "#1a9641"],
    vmin=0, vmax=100
)

# --- VIEW 1: Absolute Safety (CDI Status) ---
fg_status = folium.FeatureGroup(name="🛡️ View 1: Compliance Status (CDI)", show=True)
folium.GeoJson(
    gdf_merged,
    style_function=lambda f: {
        "fillOpacity": 0.6, "weight": 1, "color": "white",
        "fillColor": cdi_colors.get(f["properties"].get("CDI_Class"), "#333333")
    },
    tooltip=folium.features.GeoJsonTooltip(
        fields=["PLZ", "CDI", "CDI_Class"],
        aliases=["📍 PLZ:", "🛡️ Score:", "🏷️ Status:"], style=tooltip_style
    )
).add_to(fg_status)
fg_status.add_to(m)

# --- VIEW 2: Compliance Percentile (Relative Safety) ---
fg_comp_pct = folium.FeatureGroup(name="📈 View 2: Compliance Ranking (%)", show=False)
folium.GeoJson(
    gdf_merged,
    style_function=lambda f: {
        "fillOpacity": 0.6, "weight": 1, "color": "white",
        "fillColor": "#333333" if pd.isna(f["properties"].get("CDI_Percentile")) 
                     else pct_colormap(f["properties"].get("CDI_Percentile"))
    },
    tooltip=folium.features.GeoJsonTooltip(
        fields=["PLZ", "CDI_Percentile"],
        aliases=["📍 PLZ:", "📊 Safety Percentile:"], style=tooltip_style
    )
).add_to(fg_comp_pct)
fg_comp_pct.add_to(m)

# --- VIEW 3: Mineral Purity (Mineralization Percentile) ---
fg_purity = folium.FeatureGroup(name="🧂 View 3: Mineralization Purity (%)", show=False)
folium.GeoJson(
    gdf_merged,
    style_function=lambda f: {
        "fillOpacity": 0.6, "weight": 1, "color": "white",
        "fillColor": "#333333" if pd.isna(f["properties"].get("Purity_Percentile")) 
                     else pct_colormap(f["properties"].get("Purity_Percentile"))
    },
    tooltip=folium.features.GeoJsonTooltip(
        fields=["PLZ", "Purity_Percentile"],
        aliases=["📍 PLZ:", "📈 Purity Percentile:"], style=tooltip_style
    )
).add_to(fg_purity)
fg_purity.add_to(m)

# -----------------------------
# 4) Permanent Labels & Search
# -----------------------------
labels_fg = folium.FeatureGroup(name="📍 PLZ Labels", show=True)
for _, row in gdf_merged.iterrows():
    centroid = row.geometry.centroid
    if not pd.isna(row['PLZ']):
        folium.Marker(
            location=[centroid.y, centroid.x],
            icon=folium.DivIcon(
                html=f'<div style="font-size: 7pt; color: white; font-weight: bold; text-shadow: 1px 1px #000; pointer-events: none;">{row["PLZ"]}</div>',
                icon_size=(30,10), icon_anchor=(15,5)
            )
        ).add_to(labels_fg)
labels_fg.add_to(m)

# Attach Search to the first visible layer
Search(layer=fg_status, geom_type='Polygon', placeholder='Search PLZ...', collapsed=False, search_label='PLZ').add_to(m)
folium.LayerControl(collapsed=False).add_to(m)

# -----------------------------
# 5) Full Legend
# -----------------------------
legend_html = f'''
<div style="position: fixed; bottom: 30px; left: 30px; width: 280px; 
     background-color: rgba(34,34,34,0.95); color: white; z-index:9999; font-size:12px;
     border:1px solid #555; border-radius:8px; padding: 15px; font-family: sans-serif; line-height: 1.5;">
     <b style="font-size: 14px; color: #fff; display: block; margin-bottom: 8px;">🏙️ Berlin Water Master Dashboard</b>
     
     <div style="margin-bottom: 10px; padding-bottom: 5px; border-bottom: 1px solid #444;">
         <b>🛡️ View 1: CDI Status</b><br>
         <i style="background:#1a9641;width:10px;height:10px;display:inline-block"></i> Very High | 
         <i style="background:#d7191c;width:10px;height:10px;display:inline-block"></i> Acceptable
     </div>

     <div>
         <b>📈 Views 2 & 3: Ranking Gradient</b><br>
         <div style="background: linear-gradient(to right, #d7191c, #ffffbf, #1a9641); width:100%; height:10px; border-radius:5px; margin: 5px 0;"></div>
         <span style="float:left">Lower Ranking</span><span style="float:right">Highest Ranking</span><br style="clear:both">
         <span style="font-size:10px; color:#aaa;">(Ranking relative to other Berlin districts)</span>
     </div>
</div>
'''
m.get_root().html.add_child(folium.Element(legend_html))

m.save("../outputs/visualizations/Berlin_Total_Water_Quality_Dashboard.html")
print("✅ Dashboard with 3 Views, Labels, and Search is ready.")