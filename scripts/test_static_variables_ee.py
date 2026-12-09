"""
Explore the static datasets in Earth Engine before downloading
"""

import os
os.environ["CPL_LOG"] = "/dev/null"
import pathlib
import ee
import numpy as np
import rasterio
import requests

ee.Initialize(project="project-wildfire-516715") # my project ID
madrid = ee.Geometry.Point([-3.7, 40.4])


def describe(name, img):
    """Print names, resolution and the value at Madrid."""
    bands = img.bandNames().getInfo()
    scale = img.select(0).projection().nominalScale().getInfo()
    value = img.reduceRegion(ee.Reducer.first(), madrid, scale).getInfo()
    print(f"\n{name}\n bands: {bands}\n resolution: {scale:.0f} m\n  value at Madrid: {value}")


# CORINE
corine = ee.ImageCollection("COPERNICUS/CORINE/V20/100m")
print("CORINE images available:", corine.aggregate_array("system:index").getInfo())
for yr in [2012, 2018]:
    describe(f"CORINE {yr}", ee.Image(f"COPERNICUS/CORINE/V20/100m/{yr}"))
lc = ee.Image("COPERNICUS/CORINE/V20/100m/2018")
values = lc.get("landcover_class_values").getInfo()
names = lc.get("landcover_class_names").getInfo()
print("  class codes:")

for v, n in zip(values, names):
    print(f"{v}, {n}")

# SRTM 
describe("SRTM", ee.Image("CGIAR/SRTM90_V4"))

# GPW population 
gpw = ee.ImageCollection("CIESIN/GPWv411/GPW_Population_Density")
print("\nGPW images available:", gpw.aggregate_array("system:index").getInfo())
describe("GPW 2020", gpw.filterDate("2020-01-01", "2021-01-01").first())

# Spain boundary 
lsib = ee.FeatureCollection("USDOS/LSIB_SIMPLE/2017")
countries = lsib.aggregate_array("country_na").getInfo()
print("\nLSIB country names containing 'Spa' or 'Port':",
      [c for c in countries if "Spa" in c or "Port" in c])

# Trial
TRANSFORM = [0.1, 0, -180.05, 0, -0.1, 90.05]
box = ee.Geometry.Rectangle([-4.5, 40.0, -3.5, 41.0])           # Madrid coordinates

forest = lc.select("landcover").remap([311, 312, 313], [1, 1, 1], 0).toFloat()

grid = (forest.reduceResolution(ee.Reducer.mean(), maxPixels=65536)
              .reproject(crs="EPSG:4326", crsTransform=TRANSFORM))
url = grid.getDownloadURL({"region": box, "crs": "EPSG:4326",
                           "crs_transform": TRANSFORM, "format": "GEO_TIFF"})
out = pathlib.Path("data/raw/test")
out.mkdir(parents=True, exist_ok=True)

(out / "forest_trial.tif").write_bytes(requests.get(url, timeout=1000).content)
with rasterio.open(out / "forest_trial.tif") as src:
    a = src.read(1)
    print("\nTrial forest fraction on 9 km grid:")
    print("  shape:", a.shape, " nodata:", src.nodata, " transform:", src.transform)
    print("  min/max:", a.min(), a.max())
    print(np.round(a, 2))