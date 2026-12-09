# Download ERA5-Land daily weather for mainland Spain with one NetCDF file per year. This reduces download time and processing

# Output: data/raw/era5land_spain/era5land_spain_<year>.nc


import ee
import requests
import pathlib
import pandas as pd
import xarray as xr
import rioxarray

#Initialize project so that Google can link my bp account to their servers before data downloading
PROJECT = "project-wildfire-516715"
ee.Initialize(project=PROJECT)

OUT = pathlib.Path("data/raw/era5land_spain")

TMP = OUT / "tmp"

OUT.mkdir(parents=True, exist_ok=True)

TMP.mkdir(exist_ok=True)

COLLECTION = "ECMWF/ERA5_LAND/DAILY_AGGR"

box = ee.Geometry.Rectangle([-9.5, 35.9, 3.4, 43.9])     # mainland Spain + Balearics [W, S, E, N] --> got from online
bands = ["temperature_2m", "temperature_2m_max",                     #  added max temperature
         "dewpoint_temperature_2m",
         "u_component_of_wind_10m", "v_component_of_wind_10m",
         "total_precipitation_sum",
         "volumetric_soil_water_layer_1", "volumetric_soil_water_layer_2"]   #  added deep soil moisture

YEARS = range(2012, 2025)                                    # CHANGED: all years 2012–2024

# ERA5-Land's own grid (the transform your test printed), so nothing is resampled
TRANSFORM = ee.ImageCollection(COLLECTION).first().projection().getInfo()["transform"]


def download_month(yr, m):
    # Download one month over Spain and return it as a labelled xarray Dataset
    start = f"{yr}-{m:02d}-01"
    end = f"{yr + 1}-01-01" if m == 12 else f"{yr}-{m + 1:02d}-01"
    img = ee.ImageCollection(COLLECTION).filterDate(start, end).select(bands).toBands()
    names = img.bandNames().getInfo()                    # e.g. "20170715_temperature_2m"
    url = img.getDownloadURL({"region": box, "crs": "EPSG:4326",
                              "crs_transform": TRANSFORM, "format": "GEO_TIFF"})
    r = requests.get(url, timeout=600)
    r.raise_for_status()
    tif = TMP / f"{yr}_{m:02d}.tif"
    tif.write_bytes(r.content)

    da = rioxarray.open_rasterio(tif).load()
    tif.unlink()
    dates = pd.to_datetime([n.split("_", 1)[0] for n in names])
    varnames = [n.split("_", 1)[1] for n in names]
    return (da.assign_coords(time=("band", dates), variable=("band", varnames))
              .set_index(band=["time", "variable"])
              .unstack("band")
              .to_dataset(dim="variable")
              .rename({"x": "lon", "y": "lat"}))


for yr in YEARS:
    outfile = OUT / f"era5land_spain_{yr}.nc"
    if outfile.exists():
        print(yr, "already saved, skipping")
        continue
    months = []                                          # changed from [2017] which was bugging 
    for m in range(1, 13):
        months.append(download_month(yr, m))
        print(f"  {yr}-{m:02d} done", flush=True)
    ds = xr.concat(months, dim="time").astype("float32")
    ds.attrs["source"] = f"ERA5-Land daily aggregates ({COLLECTION}) via Google Earth Engine"
    ds.attrs["units"] = ("temperatures and dewpoint K; precipitation m/day; "     # CHANGED: covers all 8 bands
                         "soil water layers 1-2 m3/m3; wind u/v m/s")
    ds.to_netcdf(outfile)
    print(yr, "saved:", dict(ds.sizes), flush=True)