# Hotspot map of severe crashes (Yaswin Chebrolu)
import pandas as pd
import folium
from folium.plugins import HeatMap
from pathlib import Path

DATA = "data/cleaned_crashes.csv.gz"
OUT = Path("maps/severe_crash_hotspots.html")
OUT.parent.mkdir(exist_ok=True)

df = pd.read_csv(DATA, usecols=["latitude", "longitude", "severe"], low_memory=False)
df = df.dropna(subset=["latitude", "longitude"])
# keep points inside Chicago's rough bounding box
df = df[df["latitude"].between(41.6, 42.1) & df["longitude"].between(-87.95, -87.5)]

# Top 10 hotspots: split the city into ~500 m grid squares (0.005 degrees)
GRID = 0.005
df["lat_cell"] = (df["latitude"] // GRID).astype(int)
df["lon_cell"] = (df["longitude"] // GRID).astype(int)
cells = (df.groupby(["lat_cell", "lon_cell"])
           .agg(crashes=("severe", "size"), severe=("severe", "sum"),
                lat=("latitude", "mean"), lon=("longitude", "mean"))
           .reset_index())
cells["severe_rate"] = cells["severe"] / cells["crashes"] * 100
top = cells.sort_values("severe", ascending=False).head(10)
print(top[["severe", "crashes", "severe_rate", "lat", "lon"]].round(2))

# Map: heat map of every severe crash + red markers on the top 10 squares
sev = df[df["severe"] == 1]
m = folium.Map(location=[41.8781, -87.6298], zoom_start=11,
               tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
               attr="Esri")
HeatMap(sev[["latitude", "longitude"]].values.tolist(),
        radius=8, blur=12, min_opacity=0.3, name="Severe crash heat map").add_to(m)

group = folium.FeatureGroup(name="Top 10 hotspots")
for rank, r in enumerate(top.itertuples(), 1):
    folium.CircleMarker(
        [r.lat, r.lon], radius=10, color="black", weight=1,
        fill=True, fill_color="red", fill_opacity=0.8,
        popup=folium.Popup(f"<b>Hotspot #{rank}</b><br>{r.severe} severe crashes"
                           f"<br>{r.crashes:,} total crashes<br>{r.severe_rate:.1f}% severe",
                           max_width=220)).add_to(group)
group.add_to(m)
folium.LayerControl().add_to(m)

m.save(OUT)
print("Saved", OUT)