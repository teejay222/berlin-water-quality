import pandas as pd
import geopandas as gpd
import folium
from branca.colormap import LinearColormap

# -----------------------------
# 1) Load GeoJSON
# -----------------------------
gdf = gpd.read_file("../data/raw/plz.geojson")

# Make sure PLZ column is named "PLZ"
if "plz" in gdf.columns:
    gdf = gdf.rename(columns={"plz": "PLZ"})
gdf["PLZ"] = gdf["PLZ"].astype(str).str.strip()

# -----------------------------
# 2) Load your mineralization results
# -----------------------------
df = pd.read_csv("../data/results/Berlin_Mineralization_Final.csv")
df.columns = df.columns.str.strip()
df["PLZ"] = df["PLZ"].astype(str).str.split(".").str[0].str.strip()

# -----------------------------
# 3) Merge
# -----------------------------
gdf_merged = gdf.merge(df, on="PLZ", how="left")

# -----------------------------
# 4) Choose what to map
# -----------------------------
VALUE_COL = "Purity_Percentile"   # best for interpretation
# VALUE_COL = "Mineral_Score"     # also possible

vmin = df[VALUE_COL].min()
vmax = df[VALUE_COL].max()

# Color: red = high mineralization (low purity), green = low mineralization (high purity)
colormap = LinearColormap(
    colors=["#d7191c", "#fdae61", "#ffffbf", "#a6d96a", "#1a9641"],
    vmin=vmin,
    vmax=vmax,
    caption="Purity Percentile (Green = Lower mineralization, Red = Higher mineralization)"
)

# -----------------------------
# 5) Build map
# -----------------------------
m = folium.Map(location=[52.52, 13.40], zoom_start=11, tiles="CartoDB dark_matter")

def style_function(feature):
    val = feature["properties"].get(VALUE_COL)
    return {
        "fillOpacity": 0.7,
        "weight": 0.8,
        "color": "#444444",
        "fillColor": "#333333" if val is None else colormap(val),
    }

highlight_function = lambda x: {"fillOpacity": 0.9, "weight": 2, "color": "white"}

folium.GeoJson(
    gdf_merged,
    style_function=style_function,
    highlight_function=highlight_function,
    tooltip=folium.features.GeoJsonTooltip(
        fields=["PLZ", "Mineral_Score", "Mineralization_Class", "Purity_Percentile"],
        aliases=["📍 PLZ:", "🧂 Mineral Score:", "🏷️ Class:", "📈 Purity Percentile:"],
        localize=True,
        sticky=False,
        style=(
            "background-color:#222222; color:#ffffff; font-family:sans-serif;"
            "font-size:14px; border:1px solid #555555; padding:10px; border-radius:6px;"
        ),
    ),
).add_to(m)

colormap.add_to(m)

# Title
title_html = f"""
<h3 align="center" style="
    font-size:18px; font-family:sans-serif; color:white;
    background-color: rgba(0,0,0,0.6);
    padding:12px; border-radius:8px;
    position: fixed; top: 20px; left: 50%; transform: translateX(-50%);
    z-index:9999; pointer-events:none; border:1px solid #555;">
Berlin Drinking Water Mineralization (Purity Percentile) by PLZ
</h3>
"""
m.get_root().html.add_child(folium.Element(title_html))

# -----------------------------
# 6) Save
# -----------------------------
m.save("../outputs/visualizations/Berlin_Mineralization_Map.html")
print("Saved: Berlin_Mineralization_Map.html")
