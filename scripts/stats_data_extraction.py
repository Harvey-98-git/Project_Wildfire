"""
Download static layers for mainland Spain from Google Earth Engine, averaged onto
the ERA5-Land 0.1 deg (9 km) grid, and save them in one NetCDF file.


Checked with scripts/test_static_variables_ee.py

where variables are from: 
- land cover fractions: CORINE 2012 and 2018 (100 m)
- elevation and slope: SRTM (90 m)
- population density: GPW v4.11, 2020 /1km
- fraction of each cell inside Spain: LSIB borders
"""
import os
os.environ["CPL_LOG"] = "/dev/null"      # hides the harmless GeoTIFF warning

import time
import ee
import numpy as np
import rasterio
import requests
import xarray as xr

ee.Initialize(project="project-wildfire-516715")   # my project ID on EE

os.makedirs("data/raw/static/tmp", exist_ok=True)

grid = [0.1, 0, -180.05, 0, -0.1, 90.05]                # same grid as ERA5-Land
box = ee.Geometry.Rectangle([-9.5, 35.9, 3.4, 43.9])    # same box as the ERA5 download


def to_9km(img):
    # average all the small pixels inside each 9 km cell
    return (img.toFloat()
            .reduceResolution(ee.Reducer.mean(), maxPixels=65536)
            .reproject(crs="EPSG:4326", crsTransform=grid))


# ---- Make a 1 km / 100 m / 90 m image for each layer ----
layers = {}

# Land cover: 1 if the pixel is that type, 0 if not -> averaging gives the fraction
fuel = {
    "forest_frac": [311, 312, 313],
    "shrub_frac": [322, 323, 324],
    "grass_frac": [321, 231],
    "crop_frac": [211, 212, 213, 221, 222, 223, 241, 242, 243, 244],
    "built_frac": [111, 112, 121, 122, 123, 124, 131, 132, 133, 141, 142],
}
for year in [2012, 2018]:
    lc = ee.Image(f"COPERNICUS/CORINE/V20/100m/{year}").select("landcover")
    for group in fuel:
        codes = fuel[group]
        layers[f"{group}_{year}"] = lc.remap(codes, [1] * len(codes), 0)

# Terrain (slope worked out at 90 m before averaging)
dem = ee.Image("CGIAR/SRTM90_V4").select("elevation")
layers["elevation_m"] = dem
layers["slope_deg"] = ee.Terrain.slope(dem)

# Population density
layers["pop_density"] = ee.Image(
    "CIESIN/GPWv411/GPW_Population_Density/gpw_v4_population_density_rev11_2020_30_sec"
).select("population_density")

# Spain: 1 inside, 0 outside, drawn at 1 km
spain = ee.FeatureCollection("USDOS/LSIB_SIMPLE/2017").filter(ee.Filter.eq("country_na", "Spain"))
layers["spain_frac"] = (ee.Image.constant(1).clip(spain).unmask(0)
                        .reproject(crs="EPSG:4326", scale=1000))


# ---- Download each layer on the 9 km grid ----
ds = xr.Dataset()

for name in layers:
    img = to_9km(layers[name]).unmask(-9999)          # mark sea / missing cells as -9999
    url = img.getDownloadURL({"region": box, "crs": "EPSG:4326",
                              "crs_transform": grid, "format": "GEO_TIFF"})

    # Earth Engine sometimes gives 503 errors, so try a few times
    # Earth Engine sometimes fails, so try a few times and print why
    for attempt in range(5):
        r = requests.get(url, timeout=600)
        if r.ok:                                       # True if the download worked
            break
        print(f"{name} failed: {r.text[:300]}")        # Earth Engine's reason (first 300 characters)
        time.sleep(60)
    r.raise_for_status()

    path = f"data/raw/static/tmp/{name}.tif"
    with open(path, "wb") as f:
        f.write(r.content)

    with rasterio.open(path) as src:
        data = src.read(1).astype("float32")
        t = src.transform
    data[data == -9999] = np.nan                       # -9999 -> NaN (no data)

    # lat/lon of each cell centre: edge + cell size x (index + half a cell)
    lats = np.round(t.f + t.e * (np.arange(data.shape[0]) + 0.5), 2)
    lons = np.round(t.c + t.a * (np.arange(data.shape[1]) + 0.5), 2)

    ds[name] = xr.DataArray(data, coords={"lat": lats, "lon": lons}, dims=["lat", "lon"])
    print(name, "done")


# ---- Save ----
ds.attrs["source"] = "CORINE 2012/2018, SRTM 90 m, GPW v4.11 2020, LSIB 2017; averaged to ERA5-Land grid in Earth Engine"
ds.to_netcdf("data/raw/static/static_spain_9km.nc")
print(ds)

for name in ds.data_vars:
    print(name, "min", float(ds[name].min()), "max", float(ds[name].max()))