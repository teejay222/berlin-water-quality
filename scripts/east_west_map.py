import geopandas as gpd
import pandas as pd
import numpy as np
import folium

# -------------------------
# Load GeoJSON
# -------------------------
gdf = gpd.read_file("../data/raw/plz.geojson")
if "plz" in gdf.columns and "PLZ" not in gdf.columns:
    gdf = gdf.rename(columns={"plz": "PLZ"})
gdf["PLZ"] = gdf["PLZ"].astype(str).str.strip()

if gdf.crs is None:
    gdf = gdf.set_crs(epsg=4326)
gdf = gdf.to_crs(epsg=4326)

# -------------------------
# Compute East/West by centroid longitude (median split)
# -------------------------
centroids = gdf.geometry.centroid
gdf["centroid_lon"] = centroids.x
lon_split = gdf["centroid_lon"].median()
gdf["Region_EW"] = np.where(gdf["centroid_lon"] >= lon_split, "East", "West")

# -------------------------
# Create Folium map
# -------------------------
m = folium.Map(location=[52.52, 13.40], zoom_start=11, tiles="CartoDB positron")

# Fixed colors for categories
region_colors = {"East": "#1f77b4", "West": "#ff7f0e"}

def style_region(feature):
    reg = feature["properties"].get("Region_EW")
    return {
        "fillOpacity": 0.7,
        "weight": 0.6,
        "color": "#444444",
        "fillColor": region_colors.get(reg, "#cccccc"),
    }

folium.GeoJson(
    gdf,
    style_function=style_region,
    tooltip=folium.GeoJsonTooltip(
        fields=["PLZ", "Region_EW"],
        aliases=["PLZ:", "Region (E/W):"]
    )
).add_to(m)

# Simple legend (HTML)
legend_html = """
<div style="position: fixed; bottom: 40px; left: 40px; z-index:9999;
background: white; padding: 10px; border: 1px solid #ccc; border-radius: 6px;">
<b>East vs West (centroid split)</b><br>
<span style="display:inline-block;width:12px;height:12px;background:#1f77b4;"></span> East<br>
<span style="display:inline-block;width:12px;height:12px;background:#ff7f0e;"></span> West
</div>
"""
m.get_root().html.add_child(folium.Element(legend_html))

m.save("../outputs/visualizations/Berlin_PLZ_East_West.html")
print("Saved: Berlin_PLZ_East_West.html")
