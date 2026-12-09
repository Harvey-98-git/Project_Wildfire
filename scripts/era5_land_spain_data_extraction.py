"""
Download ERA5-Land daily weather for a box around mainland Spain, 2012-2024,
from Google Earth Engine. Saves one compressed NetCDF file per year.

Requests are made per half-month (smaller downloads), retried if Earth Engine
fails, and kept in tmp/ so a rerun carries on where it stopped.

Run from the project folder:
    cd ~/Project_Wildfire
    nohup python -u scripts/era5_land_spain_data_extraction.py > logs/download_era5.log 2>&1 &
"""
import os
os.environ["CPL_LOG"] = "/dev/null"      # hide harmless GDAL TIFF warnings

import calendar
import datetime as dt
import pathlib
import time

import ee
import numpy as np
import pandas as pd
import rasterio
import requests
import xarray as xr

ee.Initialize(project="project-wildfire-516715")

OUT = pathlib.Path("data/raw/era5land_spain")
TMP = OUT / "tmp"
OUT.mkdir(parents=True, exist_ok=True)
TMP.mkdir(parents=True, exist_ok=True)

BANDS = ["temperature_2m", "temperature_2m_max", "dewpoint_temperature_2m",
         "u_component_of_wind_10m", "v_component_of_wind_10m",
         "total_precipitation_sum",
         "volumetric_soil_water_layer_1", "volumetric_soil_water_layer_2"]
YEARS = range(2012, 2025)
TRANSFORM = [0.1, 0, -180.05, 0, -0.1, 90.05]      # native ERA5-Land 0.1 deg grid
box = ee.Geometry.Rectangle([-9.5, 35.9, 3.4, 43.9])  # smallest box containing mainland Spain
NODATA = -9999                                        # marks sea / missing cells
TRIES = 6

col = ee.ImageCollection("ECMWF/ERA5_LAND/DAILY_AGGR").select(BANDS)


def download_chunk(start, end, label):
    """Download days start..end-1 as one GeoTIFF. Skips if already downloaded."""
    tif = TMP / f"{label}.tif"
    names_file = TMP / f"{label}.names"
    if tif.exists() and names_file.exists():
        print(f"  {label} already downloaded", flush=True)
        return tif

    img = col.filterDate(str(start), str(end)).toBands().unmask(NODATA)
    for attempt in range(1, TRIES + 1):
        try:
            names = img.bandNames().getInfo()          
            url = img.getDownloadURL({"region": box, "crs": "EPSG:4326",
                                      "crs_transform": TRANSFORM, "format": "GEO_TIFF"})
            r = requests.get(url, timeout=600)
            r.raise_for_status()
            break                                      # success
        except Exception as e:
            print(f"  {label} attempt {attempt} failed: {e}", flush=True)
            if attempt == TRIES:
                raise                                  # give up then rerun resumes from here
            time.sleep(60 * attempt)                   # wait 1, 2, 3, 4, 5 min

    names_file.write_text("\n".join(names))
    part = TMP / f"{label}.part"
    part.write_bytes(r.content)
    part.rename(tif)                                   # only complete files get the .tif name
    print(f"  {label} done", flush=True)
    return tif


def read_chunk(tif):
    """Turn one GeoTIFF into an xarray Dataset with dims (time, lat, lon)."""
    names = tif.with_suffix(".names").read_text().split("\n")
    with rasterio.open(tif) as src:
        data = src.read().astype("float32")            # (bands, rows, cols)
        t = src.transform
    data[data == NODATA] = np.nan

    ny, nx = data.shape[1:]
    lon = t.c + t.a * (np.arange(nx) + 0.5)            # cell centres
    lat = t.f + t.e * (np.arange(ny) + 0.5)
    dates = sorted({n.split("_", 1)[0] for n in names})

    ds = xr.Dataset(coords={"time": pd.to_datetime(dates, format="%Y%m%d"),
                            "lat": np.round(lat, 2), "lon": np.round(lon, 2)})
    for b in BANDS:
        idx = [names.index(f"{d}_{b}") for d in dates]
        ds[b] = (("time", "lat", "lon"), data[idx])
    return ds


for yr in YEARS:
    out = OUT / f"era5land_spain_{yr}.nc"
    if out.exists():
        print(f"{yr} already saved, skipping", flush=True)
        continue

    chunks = []
    for m in range(1, 13):
        last = calendar.monthrange(yr, m)[1]
        halves = [(dt.date(yr, m, 1), dt.date(yr, m, 16), f"{yr}-{m:02d}a"),
                  (dt.date(yr, m, 16), dt.date(yr, m, last) + dt.timedelta(days=1), f"{yr}-{m:02d}b")]
        for start, end, label in halves:
            chunks.append(read_chunk(download_chunk(start, end, label)))

    ds = xr.concat(chunks, dim="time")
    ds.attrs["source"] = "ECMWF/ERA5_LAND/DAILY_AGGR via Google Earth Engine"
    ds.attrs["units"] = ("temperatures and dewpoint K; precipitation m/day; "
                         "soil water layers 1-2 m3/m3; wind u/v m/s")

    tmp_out = OUT / f"era5land_spain_{yr}.tmp.nc"
    ds.to_netcdf(tmp_out, encoding={b: {"zlib": True, "complevel": 4} for b in BANDS})
    tmp_out.rename(out)                                # only complete years get the final name
    print(f"{yr} saved: {dict(ds.sizes)}", flush=True)

    for f in TMP.glob(f"{yr}-*"):                      # tidy up that year's pieces
        f.unlink()

print("All years done.", flush=True)