
# Puts together ERA5 Land weather, static layers and FIRMS fires for mainland Spain.
# 1 row = 0.1 degree cell on one day, labelled if there was a fire there the next day.
# saves one .parquet table per year and the same data as maps through time in a zarr cube.


# We wil measure time and memoery per usage aswell as peak memory usage through measure function giving an
# idea of what requirements I need to give and for my learning 
import os

# limit threads to the cores slurm gave the job 
cores = os.environ.get("SLURM_CPUS_PER_TASK", "1")
os.environ["MKL_NUM_THREADS"] = cores        # from the course notes
os.environ["NUMEXPR_NUM_THREADS"] = cores
os.environ["OMP_NUM_THREADS"] = cores
os.environ["POLARS_MAX_THREADS"] = cores     # polars uses all cores also

import sys
import time
import datetime
import numpy as np
import xarray as xr
import polars as pl
from scipy import ndimage

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.append("src")
from measure import measure, folder_size_mb, peak_memory_mb # function scripts in src folder

YEARS = list(range(2012, 2025))

# paths are from the project folder so have to make sure in Project_Wildfire before running
ERA5_FOLDER = "data/raw/era5land_spain"
STATIC_FILE = "data/raw/static/static_spain_9km.nc"
FIRES_RAW = "data/raw/Fiirms/fire_archive_SV-C2_860902.csv"
FIRES_CLEAN = "data/processed/VIIRS_clean.parquet"
TABLE_FOLDER = "data/processed/Table"
CUBE_FILE = "data/processed/cube.zarr"

print("Cores:", cores)
print(" years:", YEARS[0], "to", YEARS[-1])
start = time.time()

# ========================================================================================
# 1. clean the fires VIIRS dataset
# ========================================================================================
print("\n1. Cleaning fires")
t0 = time.time()

fires = pl.read_csv(FIRES_RAW, try_parse_dates=True)
# Polars eager loading as memory or fire dataset is not too large
# try_parse_date turn acq_time from a string into a numerical date column that we can filter using 
# datetime.date() and is the same as str.to_date() 
print("raw fires:", fires.height)
fires = fires.filter(pl.col("confidence").is_in(["n", "h", "l"]))       # keeping all confidence levels
fires = fires.filter(pl.col("type") == 0)                               # 0 = vegetation fires and excludes factores, volcanoes etc
fires = fires.filter(pl.col("acq_date") <= datetime.date(2024, 12, 31))  # 2025 kept out for assignment 2
fires = fires.unique(subset=["latitude", "longitude", "acq_date", "acq_time"])  # remove repeats 
fires.write_parquet(FIRES_CLEAN)

print("cleaned fires:", fires.height)
measure("Loading fire datsaet", t0)



# ========================================================================================
# 2. mainland mask
# ========================================================================================
print("\n2. Extracting a mainland mask for spain to apply to datasets")
t0 = time.time()

static = xr.open_dataset(STATIC_FILE)
era = xr.open_dataset(ERA5_FOLDER + "/era5land_spain_2012.nc") # format of downloaded yearly era 5.nc files 
lat = era["lat"].values
lon = era["lon"].values

static_layers = ["forest_frac_2012", "shrub_frac_2012", "grass_frac_2012", "crop_frac_2012", "built_frac_2012",
                 "forest_frac_2018", "shrub_frac_2018", "grass_frac_2018", "crop_frac_2018", "built_frac_2018",
                 "elevation_m", "slope_deg", "pop_density"]

keep = static["spain_frac"].values >= 0.5      # fraction of 9km cell if less than 0.5 is classed as either sea or another country
print("mostly Spain:", keep.sum())

first_map = era["temperature_2m"].transpose("time", "lat", "lon").values[0] # turns first row into column values we can read off 
print(first_map)   # temperature on first day
#quit()

keep = keep & ~np.isnan(first_map)          # filters out era 5 NaNs and static < 0.5 cells to create a combined true grid of spain
print("and contains weather cells:", keep.sum())

for layer in static_layers:
    keep = keep & ~np.isnan(static[layer].values)      # and removes NaNs from spain dataset if present in static 

print("combined mainaland spain values across era 5 and static:", keep.sum())
era.close()

# keep = complete spain true cells with era5 and static available data

# ndimge labels joined regions and we use this to filter out anything but mainland spain
labels, n_areas = ndimage.label(keep)       # numbers each separate patch of cells 1,2,3

sizes = []
for area in range(1, n_areas + 1):
    sizes.append((labels == area).sum())    # number of cells in each patch

biggest_area = sizes.index(max(sizes)) + 1  # +1 because patch numbers start at 1, list positions at 0
keep = labels == biggest_area
print("patches found:", n_areas, " sizes:", sizes)
#quit()
rows, cols = np.nonzero(keep)       # grid row and column of every kept cell

n_cells = len(rows)

print("mainland cells:", n_cells)

mask = xr.Dataset({"mainland": (("lat", "lon"), keep.astype("int8"))}, coords={"lat": lat, "lon": lon})
mask.to_netcdf("data/processed/mainland_mask.nc")

plt.pcolormesh(lon, lat, keep, shading="nearest")
plt.title("Mainland mask (" + str(n_cells) + " cells)")
plt.savefig("figures/build_table_mask.png")
plt.close()

measure("building mainland spain mask", t0)



# ========================================================================================
# 3. static values for the kept cells (already on the ERA5 grid from Earth Engine)
# ========================================================================================
print("\n3. Static values")
t0 = time.time()

static_values = {}
for layer in static_layers:
    static_values[layer] = static[layer].values[rows, cols].astype("float32")
static.close()
measure("static values in mainland mask", t0)

# ========================================================================================
# 4. True if rows, cols contain fire subcell, False if not 
# ========================================================================================

print("\n4. Fire array")
t0 = time.time()

# ERA5 and FIRMS are both in UTC days so no time conversion needed
first_day = np.datetime64("2012-01-01")      # day numbers count from first day in dataset
last_day = np.datetime64("2024-12-31") # Last day but there is more recent available data
n_days = (last_day - first_day).astype(int) + 1      # every day from 2012 to 2024
START = np.datetime64("2012-02-01")      # first day with rows -> January 2012 excluded because it is only used for rain history and keeps the entire dataset the same length

# print("grid: lat", lat[0], "to", lat[-1], " lon", lon[0], "to", lon[-1])   # checking orientation is correct of map

# grid row, column and day number of every fire 0.1 deg spacing
fire_lat = fires["latitude"].to_numpy()
fire_lon = fires["longitude"].to_numpy()
fire_date = fires["acq_date"].to_numpy().astype("datetime64[D]") # day formatting allowing for +/-
fire_row = np.rint((lat[0] - fire_lat) * 10).astype(int)       # rows count down from the top (north)
fire_col = np.rint((fire_lon - lon[0]) * 10).astype(int)       # columns count across from the left (west)
# Converts from degrees to cells and then assocaites fire cell with closest integer value cell

fire_day = (fire_date - first_day).astype(int)

cell_number = np.full(keep.shape, -1)       # grid position -> cell number, -1 if not kept
cell_number[rows, cols] = np.arange(n_cells)
print("cells numbered:", (cell_number >= 0).sum())

fire_array = np.zeros((n_days, n_cells), dtype=bool)
lost = 0
for k in range(len(fire_day)):
    r = fire_row[k]
    c = fire_col[k]
    if r < 0 or r >= len(lat) or c < 0 or c >= len(lon) or cell_number[r, c] == -1:
        lost = lost + 1             # anything outside mainland or coastal cells with no weather values
    else:
        fire_array[fire_day[k], cell_number[r, c]] = True     # 2 fires in one cell on one day only count once

print("fires outside kept cells:", lost, "fire detected days:", fire_array.sum())
measure("Fire detections across mainland spain", t0)

# ========================================================================================
# 5. features, label, table and cube for each year
# ========================================================================================
print("\n5. Year loop")

era5_names = ["temperature_2m", "temperature_2m_max", "dewpoint_temperature_2m",
              "u_component_of_wind_10m", "v_component_of_wind_10m", "total_precipitation_sum",
              "volumetric_soil_water_layer_1", "volumetric_soil_water_layer_2"]

features = ["temp_mean_C", "temp_max_C", "rel_humidity", "wind_speed", "rain_mm",
            "rain_7d", "rain_30d", "days_since_rain", "soil_moisture_1", "soil_moisture_2",
            "forest_frac", "shrub_frac", "grass_frac", "crop_frac", "built_frac",
            "pop_density", "elevation_m", "slope_deg", "doy_sin", "doy_cos"]


def load_era5_year(year):
    """Loads an era5 datast specified by its year which is how it was stored, e.g. 'era5land_spain_2012.nc'
       which is the 8 variables for 2012 across spain """
    ds = xr.open_dataset(ERA5_FOLDER + "/era5land_spain_" + str(year) + ".nc")
    data = {}

    for name in era5_names:
        grid = ds[name].transpose("time", "lat", "lon").values
        data[name] = grid[:, rows, cols].astype("float32") # Cuts memory in half from float64
    data["dates"] = ds["time"].values.astype("datetime64[D]")

    ds.close()

    return data


def saturation_pressure(temp_C):
    """Magnus formula (WMO), in hPa, tells us the most water vapour air can hold at a given temperature.
       ERA 5 only gives dewpoint T which we can use to calculate relative humidtiy"""
    return 6.112 * np.exp(17.62 * temp_C / (243.12 + temp_C))


for year in YEARS:

    print("\n=====", year, "=====")

    t_year = time.time()

    #  loads this year and the year before for the rain history in January
    t0 = time.time()
    d = load_era5_year(year)
    if year > 2012:
        before_year = load_era5_year(year - 1)
        for name in d:
            d[name] = np.concatenate([before_year[name], d[name]])
    dates = d["dates"]
    measure("5a load ERA5", t0)

    # features
    t0 = time.time()
    v = {}
    v["temp_mean_C"] = d["temperature_2m"] - 273.15        # K to C
    v["temp_max_C"] = d["temperature_2m_max"] - 273.15
    dew_C = d["dewpoint_temperature_2m"] - 273.15

    v["rel_humidity"] = 100 * saturation_pressure(dew_C) / saturation_pressure(v["temp_mean_C"])
    v["rel_humidity"] = np.minimum(v["rel_humidity"], 100)      # can go just over 100 from rounding

    v["wind_speed"] = np.sqrt(d["u_component_of_wind_10m"] ** 2 + d["v_component_of_wind_10m"] ** 2)  # speed only will include direction soon once model working
    v["rain_mm"] = d["total_precipitation_sum"] * 1000      # m to mm
    v["rain_mm"] = np.maximum(v["rain_mm"], 0)              # ERA5 has some tiny negative values
    v["soil_moisture_1"] = d["volumetric_soil_water_layer_1"]
    v["soil_moisture_2"] = d["volumetric_soil_water_layer_2"]

    # rain over the last 7 and 30 days, and days since it last rained (1 mm or more)
    rain = v["rain_mm"]
    v["rain_7d"] = np.zeros(rain.shape, dtype="float32")
    v["rain_30d"] = np.zeros(rain.shape, dtype="float32")
    v["days_since_rain"] = np.zeros(rain.shape, dtype="float32")

    counter = np.zeros(n_cells)         # starts days since rain at 0

    for day in range(len(dates)):
        week_start = max(day - 6, 0)        # 7 days: today and the 6 before
        month_start = max(day - 29, 0)      # 30 days: today and the 29 before
        v["rain_7d"][day] = rain[week_start:day + 1].sum(axis=0)
        v["rain_30d"][day] = rain[month_start:day + 1].sum(axis=0)

        rained = rain[day] >= 1.0           # True for cells with at least 1 mm today
        counter = counter + 1               # one more dry day everywhere
        counter[rained] = 0                 #except where it rained back to 0
        v["days_since_rain"][day] = counter
    # only keep this year's days, from 1 Feb 2012, and only days that have a next day 

    day_index = (dates - first_day).astype(int)
    this_year = dates >= np.datetime64(str(year) + "-01-01")

    after_warm_up = dates >= START
    has_tomorrow = day_index + 1 < n_days
    keep_days = this_year & after_warm_up & has_tomorrow
    dates = dates[keep_days]
    day_index = day_index[keep_days]

    for name in v:
        v[name] = v[name][keep_days]
    n = len(dates)

    # land cover 2012 map before 2018, 2018 map from 2018 on
    if year > 2017:
        cover = "2018"
    else:
        cover = "2012"
    for kind in ["forest", "shrub", "grass", "crop", "built"]:
        v[kind + "_frac"] = np.zeros((n, n_cells), dtype="float32")
        for i in range(n):
            v[kind + "_frac"][i] = static_values[kind + "_frac_" + cover]     # same every day
    for name in ["pop_density", "elevation_m", "slope_deg"]:
        v[name] = np.zeros((n, n_cells), dtype="float32")
        for i in range(n):
            v[name][i] = static_values[name]

    # day of year as sin and cos so 31 Dec and 1 Jan end up close together
    v["doy_sin"] = np.zeros((n, n_cells), dtype="float32")
    v["doy_cos"] = np.zeros((n, n_cells), dtype="float32")

    for i in range(n):
        doy = dates[i].astype(datetime.date).timetuple().tm_yday     # day of year from 1 -> 365 (+leap year)
        v["doy_sin"][i] = np.sin(2 * np.pi * doy / 365.25)
        v["doy_cos"][i] = np.cos(2 * np.pi * doy / 365.25)

    # label: fire in the same cell the next day
    fire_tomorrow = fire_array[day_index + 1].astype("int8") # int8 used as no decimasl needed for integers (1byte)
    measure(" features", t0)

    # table, one row per day and cell 
    t0 = time.time()
    table = {}

    table["time"] = np.repeat(dates, n_cells)       # each day repeated for every cell
    table["lat"] = np.tile(lat[rows], n)            # the cells repeated for every day
    table["lon"] = np.tile(lon[cols], n)

    for name in features:
        table[name] = v[name].ravel()               # days x cells -> one column in the same order

    table["fire_tomorrow"] = fire_tomorrow.ravel()
    table = pl.DataFrame(table)
    table = table.with_columns(pl.col("time").cast(pl.Date))       # store as a date, not a timestamp
    table = table.with_columns(pl.col("lat").cast(pl.Float32))
    table = table.with_columns(pl.col("lon").cast(pl.Float32))
    table.write_parquet(TABLE_FOLDER + "/year_" + str(year) + ".parquet")
    measure("table", t0)

    # 5d. cube: same values as maps (time x lat x lon), 0 outside the mainland
    t0 = time.time()
    cube = xr.Dataset(coords={"time": dates.astype("datetime64[ns]"), "lat": lat, "lon": lon})
    cube["mainland"] = (("lat", "lon"), keep.astype("int8"))

    for name in features:
        grid = np.zeros((n, len(lat), len(lon)), dtype="float32")
        grid[:, rows, cols] = v[name]
        cube[name] = (("time", "lat", "lon"), grid)

    grid = np.zeros((n, len(lat), len(lon)), dtype="int8")
    grid[:, rows, cols] = fire_tomorrow
    cube["fire_tomorrow"] = (("time", "lat", "lon"), grid)

    if year == YEARS[0]:
        # first year makes a new cube, saved in chunks of 30 days x the whole map
        chunks = {}
        for name in features + ["fire_tomorrow"]:
            chunks[name] = {"chunks": (30, len(lat), len(lon))}
        cube.to_zarr(CUBE_FILE, mode="w", encoding=chunks)
    else:
        cube.to_zarr(CUBE_FILE, append_dim="time")       # the other years get added on the end
    measure("5d cube", t0)

    print("Year", year, ": days ", n, " <--> rows ", table.height, "<--> fires", table["fire_tomorrow"].sum(),
          "\n MB in memory", round(table.estimated_size("mb")))
    
    measure(str(year) + " total", t_year)

# ========================================================================================
# 6. checks on the finished table (OPTIONAL)
# ========================================================================================
print("\n6. Checks")
t0 = time.time()

files = []
for y in YEARS:
    files.append(TABLE_FOLDER + "/year_" + str(y) + ".parquet")
full = pl.read_parquet(files)

print("rows:", full.height, "| days:", full["time"].n_unique(), "| cells:", n_cells)
print("fire rows:", full["fire_tomorrow"].sum(), "<-->  fire rate %:", round(100 * full["fire_tomorrow"].mean(), 3))
print("first day:", full["time"].min(), "<--> last day:", full["time"].max())

missing = 0
for name in features:
    missing = missing + full[name].is_nan().sum()
print("missing values:", missing, "(should be 0)")

# quick sanity checks on the ranges
print("temperature", round(full["temp_mean_C"].min(), 1), "to", round(full["temp_mean_C"].max(), 1), "C")
print("humidity", round(full["rel_humidity"].min(), 1), "to", round(full["rel_humidity"].max(), 1), "%")
print("rain", full["rain_mm"].min(), "to", round(full["rain_mm"].max(), 1), "mm")
print("longest dry spell:", full["days_since_rain"].max(), "days")
print("table in memory:", round(full.estimated_size("mb")), "MB | bytes per row:", round(full.estimated_size() / full.height))

# map of how many fire days each cell had
per_cell = full.group_by(["lat", "lon"]).agg(pl.col("fire_tomorrow").sum())
fire_map = np.full(keep.shape, np.nan)       # NaN = not a mainland cell, left blank
cell_lat = per_cell["lat"].to_numpy()
cell_lon = per_cell["lon"].to_numpy()
r = np.rint((lat[0] - cell_lat) * 10).astype(int)
c = np.rint((cell_lon - lon[0]) * 10).astype(int)
fire_map[r, c] = per_cell["fire_tomorrow"].to_numpy()

plt.pcolormesh(lon, lat, fire_map, shading="nearest", vmax=30)     # colours capped at 30 so a few cells don't dilute actual behaviour cross map
plt.gca().set_aspect(1 / np.cos(np.radians(40)))      # 1 degree of longitude is only cos(40) of 1 degree of latitude at 40N
plt.colorbar(label="Fire days (30+ = yellow)")
plt.title("Fire days per cell, " + str(YEARS[0]) + " to " + str(YEARS[-1]))
plt.savefig("figures/build_table_fire_map.png")
plt.close()

measure("checking combined dataset", t0)

table_mb = 0
for f in files:
    table_mb = table_mb + os.path.getsize(f) / 1e6
print("on disk: table", round(table_mb), "MB  \n cube", round(folder_size_mb(CUBE_FILE)), "MB")

print("\nDone in", round(time.time() - start), "s \n peak memory", round(peak_memory_mb()), "MB")