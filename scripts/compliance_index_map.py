import pandas as pd
import geopandas as gpd
import folium
from branca.colormap import LinearColormap

# -----------------------------
# 1) Load and Clean Data
# -----------------------------
# Load GeoJSON
gdf = gpd.read_file("../data/raw/plz.geojson")
if "plz" in gdf.columns:
    gdf = gdf.rename(columns={"plz": "PLZ"})
gdf["PLZ"] = gdf["PLZ"].astype(str).str.strip()

# Load CDI Results
df = pd.read_csv("../data/results/Berlin_Compliance_Index_PLZ.csv")
df["PLZ"] = df["PLZ"].astype(str).str.split(".").str[0].str.strip()

# Merge
gdf_merged = gdf.merge(df, on="PLZ", how="left")

# -----------------------------
# 2) Define Color & Zone Logic
# -----------------------------
# CDI Status Colors
cdi_colors = {
    "Very High Compliance": "#1a9641", 
    "High Compliance": "#a6d96a",      
    "Good Compliance": "#ffffbf",  
    "Moderate Compliance": "#fdae61",       
    "Acceptable Compliance": "#d7191c",    
    "No Data": "#333333"
}

# Continuous Percentile Gradient
pct_colormap = LinearColormap(
    colors=["#d7191c", "#fdae61", "#ffffbf", "#a6d96a", "#1a9641"],
    vmin=0, vmax=100,
    caption="Relative Purity (Percentile)"
)

# Water Source Regions for Legend
water_zones = [
    {"color": "#1a9641", "name": "NW: Tegel & Spandau"},
    {"color": "#fdae61", "name": "NE: Stolpe & Buch"},
    {"color": "#d7191c", "name": "SE: Friedrichshagen"},
    {"color": "#ffffbf", "name": "SW: Beelitzhof & Kladow"}
]

# -----------------------------
# 3) Build Map
# -----------------------------
m = folium.Map(location=[52.52, 13.40], zoom_start=11, tiles="CartoDB dark_matter")

tooltip_style = (
    "background-color:#222222; color:#ffffff; font-family:sans-serif;"
    "font-size:14px; border:1px solid #555555; padding:10px; border-radius:6px;"
)

# --- LAYER 1: Absolute Safety (CDI Class) ---
def style_cdi(feature):
    val = feature["properties"].get("CDI_Class")
    return {
        "fillOpacity": 0.7, "weight": 1, "color": "white",
        "fillColor": cdi_colors.get(val, "#333333")
    }

folium.GeoJson(
    gdf_merged,
    name="🛡️ View 1: Absolute Safety (CDI Status)",
    style_function=style_cdi,
    highlight_function=lambda x: {"fillOpacity": 0.9, "weight": 2, "color": "white"},
    tooltip=folium.features.GeoJsonTooltip(
        fields=["PLZ", "CDI", "CDI_Class", "CDI_Percentile"],
        aliases=["📍 PLZ:", "🛡️ Compliance Score:", "🏷️ Status:", "📈 Purity Percentile:"],
        localize=True, sticky=False, style=tooltip_style
    )
).add_to(m)

# --- LAYER 2: Relative Ranking (Percentiles) ---
def style_pct(feature):
    val = feature["properties"].get("CDI_Percentile")
    return {
        "fillOpacity": 0.7, "weight": 1, "color": "white",
        "fillColor": "#333333" if pd.isna(val) else pct_colormap(val)
    }

folium.GeoJson(
    gdf_merged,
    name="📈 View 2: Relative Ranking (Percentiles)",
    style_function=style_pct,
    show=False, 
    highlight_function=lambda x: {"fillOpacity": 0.9, "weight": 2, "color": "white"},
    tooltip=folium.features.GeoJsonTooltip(
        fields=["PLZ", "CDI", "CDI_Class", "CDI_Percentile"],
        aliases=["📍 PLZ:", "🛡️ Compliance Score:", "🏷️ Status:", "📈 Purity Percentile:"],
        localize=True, sticky=False, style=tooltip_style
    )
).add_to(m)

# -----------------------------
# 4) Add Controls & Legend
# -----------------------------
folium.LayerControl(collapsed=False).add_to(m)
pct_colormap.add_to(m)

legend_html = f'''
<div style="position: fixed; bottom: 30px; left: 30px; width: 260px; 
     background-color: rgba(34,34,34,0.9); color: white; z-index:9999; font-size:12px;
     border:1px solid #555; border-radius:8px; padding: 15px; font-family: sans-serif; line-height: 1.6;">
     
     <b style="font-size: 14px; color: #fff; display: block; margin-bottom: 8px;">📊 Berlin Water Guide</b>
     
     <div style="margin-bottom: 12px; padding-bottom: 10px; border-bottom: 1px solid #444;">
         <b>🛡️ CDI Compliance Status</b><br>
         <i style="background:#1a9641;width:12px;height:12px;display:inline-block"></i> Very High Compliance<br>
         <i style="background:#a6d96a;width:12px;height:12px;display:inline-block"></i> High Compliance<br>
         <i style="background:#ffffbf;width:12px;height:12px;display:inline-block"></i> Good Compliance<br>
         <i style="background:#fdae61;width:12px;height:12px;display:inline-block"></i> Moderate Compliance<br>
         <i style="background:#d7191c;width:12px;height:12px;display:inline-block"></i> Acceptable Compliance<br>
     </div>

     <div>
         <b>🏗️ Water Source Regions</b><br>
         <span style="font-size: 11px; color: #aaa;">(Directions & Main Waterworks)</span><br>
         <span style="color:{water_zones[0]['color']}">●</span> <b>{water_zones[0]['name']}</b><br>
         <span style="color:{water_zones[1]['color']}">●</span> <b>{water_zones[1]['name']}</b><br>
         <span style="color:{water_zones[2]['color']}">●</span> <b>{water_zones[2]['name']}</b><br>
         <span style="color:{water_zones[3]['color']}">●</span> <b>{water_zones[3]['name']}</b>
     </div>
</div>
'''
m.get_root().html.add_child(folium.Element(legend_html))

# Save
m.save("../outputs/visualizations/Berlin_Final_Compliance_Map.html")
print("Saved: Berlin_Final_Compliance_Map.html")