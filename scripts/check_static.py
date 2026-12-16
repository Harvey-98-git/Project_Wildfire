# Quick checks on the static layers before using them
import os
import matplotlib
matplotlib.use("Agg")          # no screen on BluePebble, so save the plot to a file
import matplotlib.pyplot as plt
import numpy as np
import xarray as xr

static = xr.open_dataset("data/raw/static/static_spain_9km.nc")
era = xr.open_dataset("data/raw/era5land_spain/era5land_spain_2013.nc")

print(static)

# 1. Have we matched the static data to the weather data grid
print("Same lat as ERA5:", np.array_equal(static.lat.values, era.lat.values))
print("Same lon as ERA5:", np.array_equal(static.lon.values, era.lon.values))

# 2. Min, max and % missing for each layer
for name in static.data_vars:
    layer = static[name]
    print(name, "min", round(float(layer.min()), 3),
          "max", round(float(layer.max()), 3),
          "missing", round(float(layer.isnull().mean()) * 100, 1), "%")

# Land cover fractions should add up to 1 or less
for year in [2012, 2018]:
    total = static[f"forest_frac_{year}"] + static[f"shrub_frac_{year}"] + static[f"grass_frac_{year}"] \
            + static[f"crop_frac_{year}"] + static[f"built_frac_{year}"]
    print("Largest land cover total", year, ":", round(float(total.max()), 3))

# 3. Check places with coordinates I have searched
madrid = static.sel(lat=40.4, lon=-3.7, method="nearest")
print("Madrid elevation:", float(madrid.elevation_m), "population:", float(madrid.pop_density))

pyrenees = static.sel(lat=42.7, lon=0.5, method="nearest")
print("Pyrenees elevation:", float(pyrenees.elevation_m), "population:", float(pyrenees.pop_density))

# 4. Plot every layer
names = list(static.data_vars)
fig, axes = plt.subplots(4, 4, figsize=(16, 13))
axes = axes.flatten()
for i in range(len(names)):
    static[names[i]].plot(ax=axes[i])
    axes[i].set_title(names[i])
for i in range(len(names), len(axes)):
    axes[i].axis("off")        # 14 layers but 16 spaces, hide the last two

plt.tight_layout()
os.makedirs("figures", exist_ok=True)
plt.savefig("figures/check_static.png")
print("Saved figures/check_static.png")