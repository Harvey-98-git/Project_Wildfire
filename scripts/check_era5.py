# Checks on the ERA5 Land weather files before using them

import os
os.environ["MKL_NUM_THREADS"] = "1"        # stop NumPy using cores Slurm didn't give us
os.environ["NUMEXPR_NUM_THREADS"] = "1"    
os.environ["OMP_NUM_THREADS"] = "1"

import matplotlib
matplotlib.use("Agg")          # no screen on the HPC, so draw plots straight to files
import matplotlib.pyplot as plt


import numpy as np
import pandas as pd
import xarray as xr

folder = "data/raw/era5land_spain" # Folder containing a .nc file of each year which allowed us to download quicker from ee rather than one whole

variables = ["temperature_2m", "temperature_2m_max", "dewpoint_temperature_2m",
             "u_component_of_wind_10m", "v_component_of_wind_10m",
             "total_precipitation_sum",
             "volumetric_soil_water_layer_1", "volumetric_soil_water_layer_2"]

# ERA5 is the reference grid, so every year is compared with the first year
first = xr.open_dataset(f"{folder}/era5land_spain_2012.nc")

madrid_days = []               # Madrid's temperature from every year, for plotting at the end

for year in range(2012, 2025):

    era = xr.open_dataset(f"{folder}/era5land_spain_{year}.nc")
    print(f"Year {year} \n")

    # 1. Any repeats should be singular data values /day 
    all_days = pd.date_range(f"{year}-01-01", f"{year}-12-31")
    file_days = pd.to_datetime(era.time.values)
    missing_days = all_days.difference(file_days)
    print("Days in file:", len(file_days), "out of", len(all_days))
    print("Missing days:", list(missing_days.strftime("%Y-%m-%d")))
    print("Repeated days:", file_days.duplicated().sum())

    # 2. Same grid as 2012 (so all 13 year files line up with each other)
    print("Same lat as 2012:", np.array_equal(era.lat.values, first.lat.values))
    print("Same lon as 2012:", np.array_equal(era.lon.values, first.lon.values))

    # 3. Min, max and % missing for each variable
    for name in variables:
        layer = era[name]
        print(name, "min", round(float(layer.min()), 3),
              "max", round(float(layer.max()), 3),
              "missing", round(float(layer.isnull().mean()) * 100, 1), "%")

    # 4. Only the sea should be missing number of missing cells should be the same on every day
    missing_each_day = era["temperature_2m"].isnull().sum(dim=["lat", "lon"])
    print("Missing cells per day: smallest", int(missing_each_day.min()),
          "largest", int(missing_each_day.max()), "(should be the same)")

    # 5. Dewpoint is less than or equal to temperature as relative humidity hits 100% when they do
    dew_too_high = era["dewpoint_temperature_2m"] > era["temperature_2m"]
    print("Cell-days with dewpoint above temperature:", int(dew_too_high.sum()))

    # keep Madrid's daily temperature for the plot at the end
    madrid_days.append(era["temperature_2m"].sel(lat=40.4, lon=-3.7, method="nearest").load())

    era.close() # closes each years .nc so prevents memory buildign up from lazy loading


# 6. Check places I know using 2013 
era = xr.open_dataset(f"{folder}/era5land_spain_2013.nc")

# Madrid geospatial coordinates found online and used in the other scripts I have built so far
madrid = era["temperature_2m"].sel(lat=40.4, lon=-3.7, method="nearest") - 273.15   # converted to degrees
print("\nMadrid 2013 average temperature")
print("  January:", round(float(madrid.sel(time="2013-01").mean()), 1), "C")
print("  July:   ", round(float(madrid.sel(time="2013-07").mean()), 1), "C")

rain = era["total_precipitation_sum"] * 1000    # m -> mm (weather forecasts present in mm and spain is quite dry so avoids several decimal places)
santiago = rain.sel(lat=42.9, lon=-8.5, method="nearest").sum()
almeria = rain.sel(lat=36.8, lon=-2.5, method="nearest").sum()
print("2013 total rain") 
print("  Santiago de Compostela:", round(float(santiago)), "mm")
print("  Almeria:               ", round(float(almeria)), "mm")
# Santiago is in the galicia region (NW) which should be alot wetter than Almeria (South coastal)
# So we should expect precipitation to be lower for Almeria than Santiago in a given year

# 7. Plot every variable for a given day in July
day = era.sel(time="2013-07-15")
fig, axes = plt.subplots(2, 4, figsize=(18, 8))
axes = axes.flatten()

for i in range(len(variables)):
    day[variables[i]].plot(ax=axes[i])
    axes[i].set_title(variables[i], fontsize=9)

plt.tight_layout()
os.makedirs("figures", exist_ok=True)
plt.savefig("figures/check_weather_one_day.png")
plt.close()
print("\nSaved figures/check_weather_one_day.png")

# 8. Madrid temperature over all years 
madrid_all = xr.concat(madrid_days, dim="time") - 273.15
plt.figure(figsize=(14, 4))
plt.plot(madrid_all.time, madrid_all, linewidth=0.5)
plt.ylabel("Madrid daily mean temperature (C)")
plt.title("ERA5 land: Madrid 2012-2024")
plt.tight_layout()
plt.savefig("figures/check_weather_madrid.png")
plt.close()
print("Saved figures/check_weather_madrid.png")