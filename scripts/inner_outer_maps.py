import geopandas as gpd
import numpy as np
import folium

# Load GeoJSON
gdf = gpd.read_file("../data/raw/plz.geojson")
if "plz" in gdf.columns and "PLZ" not in gdf.columns:
    gdf = gdf.rename(columns={"plz": "PLZ"})
gdf["PLZ"] = gdf["PLZ"].astype(str).str.strip()

if gdf.crs is None:
    gdf = gdf.set_crs(epsg=4326)
gdf = gdf.to_crs(epsg=4326)

# Center point (Brandenburger Tor)
CENTER_LON, CENTER_LAT = 13.3777, 52.5163

# Compute distances in meters (EPSG:3857)
gdf_m = gdf.to_crs(epsg=3857)
center_point = gpd.GeoSeries(
    gpd.points_from_xy([CENTER_LON], [CENTER_LAT]),
    crs="EPSG:4326"
).to_crs(epsg=3857).iloc[0]

gdf_m["dist_m"] = gdf_m.geometry.centroid.distance(center_point)

# Split Inner/Outer by median distance
dist_split = gdf_m["dist_m"].median()
gdf["Region_IO"] = np.where(gdf_m["dist_m"] <= dist_split, "Inner", "Outer")

# Folium map
m = folium.Map(location=[52.52, 13.40], zoom_start=11, tiles="CartoDB positron")

colors = {"Inner": "#2ca02c", "Outer": "#d62728"}

def style_io(feature):
    reg = feature["properties"].get("Region_IO")
    return {
        "fillOpacity": 0.7,
        "weight": 0.6,
        "color": "#444444",
        "fillColor": colors.get(reg, "#cccccc"),
    }

folium.GeoJson(
    gdf,
    style_function=style_io,
    tooltip=folium.GeoJsonTooltip(
        fields=["PLZ", "Region_IO"],
        aliases=["PLZ:", "Region (Inner/Outer):"]
    )
).add_to(m)

legend_html = """
<div style="position: fixed; bottom: 40px; left: 40px; z-index:9999;
background: white; padding: 10px; border: 1px solid #ccc; border-radius: 6px;">
<b>Inner vs Outer (distance split)</b><br>
<span style="display:inline-block;width:12px;height:12px;background:#2ca02c;"></span> Inner<br>
<span style="display:inline-block;width:12px;height:12px;background:#d62728;"></span> Outer
</div>
"""
m.get_root().html.add_child(folium.Element(legend_html))

m.save("../outputs/visualizations/Berlin_PLZ_Inner_Outer.html")
print("Saved: Berlin_PLZ_Inner_Outer.html")
