# Checks on the VIIRS fire detections


import os
os.environ["MKL_NUM_THREADS"] = "1"        # stop NumPy using cores Slurm didn't give us
os.environ["NUMEXPR_NUM_THREADS"] = "1"   
os.environ["OMP_NUM_THREADS"] = "1"

import sys
import matplotlib
matplotlib.use("Agg")           # Have to save plots to file as HPC has no GUI interface unlike a laptop e.g.
import matplotlib.pyplot as plt
import pandas as pd


sys.path.append("src")          # Letspython search for src folder in Project_Wildfire 
from check_csv import check_csv

FIIRMS_file = "/user/home/es23367/Project_Wildfire/data/raw/Firms/fire_archive_SV-C2_860902.csv"  
output_folder = "outputs/checks"
os.makedirs(output_folder, exist_ok=True)
os.makedirs("figures", exist_ok=True)


# 1. Checks both file and variables and saves as .csv just in case in outpt folder
data, file_summary, column_summary = check_csv(FIIRMS_file, output_folder)


# 2. Where are the detections?

print("Location:\n")
lat = data["latitude"]
lon = data["longitude"]

# Used across static and ERA 5 download scripts 
# Grouped using gps lat/lon interactive coordinate site to estimate regions seperate to mainland
in_mainland_box = (lat >= 35.95) & (lat <= 43.9) & (lon >= -9.5) & (lon <= 3.4)
in_balearics = in_mainland_box & (lat < 40.3) & (lon > 1.0)   # islands inside the box
in_canaries = lat < 30
mainland = in_mainland_box & ~in_balearics # In mainland and not in balearics

print("Mainland:", mainland.sum())
print("Balearics:", in_balearics.sum())
print("Canaries:", in_canaries.sum())
print("Anywhere else:", len(data) - mainland.sum() - in_balearics.sum() - in_canaries.sum())


# 3. Dates each year and amount per year
print("Dates:\n")
dates = pd.to_datetime(data["acq_date"])
print("First date:", dates.min().date(), " Last date:", dates.max().date())

per_year = dates.dt.year.value_counts().sort_index()
print("Detections per year:")
print(per_year.to_string())
print("Detections after 2024 (to be cut):", (dates.dt.year > 2024).sum())

per_month = dates.dt.month.value_counts().sort_index()


# 4. Check times are physical - acq_time is HHMM in UTC (leading zeros are lost e.g. 0130 -> 130)
print("Times:\n")
hour = data["acq_time"] // 100
minute = data["acq_time"] % 100
print("Hours range:", hour.min(), "to", hour.max())
print("Bad minutes (60 or more):", (minute >= 60).sum())
print("Detections per hour (UTC) split by day/night flag:")
print(pd.crosstab(hour, data["daynight"]).to_string())


# 5. Categories - confidence and type
# Should be h, n, l h = high, n=neutral and l=low, likely will cut out low in the build table script
print("Confidence: \n")
print(data["confidence"].value_counts().to_string())

# Allows quick segmentation of each location and what it refers to so that we can mask out false positives later on
print("\n===== Type =====")
print("(0 = vegetation fire, 1 = volcano, 2 = other static land source, 3 = offshore)")
print(data["type"].value_counts().sort_index().to_string())




# 8. Quick check to see if the most common fire cells are not unidentified factories for ex that burn for 365 days 
# Round each point to the nearest 0.1 degree, the same as the ERA5 cell centres

print("Cells with the most fire days (type 0 only): \n")
vegetation = data[data["type"] == 0].copy()
vegetation["cell_lat"] = vegetation["latitude"].round(1)
vegetation["cell_lon"] = vegetation["longitude"].round(1)
days_per_cell = vegetation.groupby(["cell_lat", "cell_lon"])["acq_date"].nunique()
days_per_cell = days_per_cell.sort_values(ascending=False)
print(days_per_cell.head(10).to_string())


# 8. Save the counts as CSVs
per_year.to_csv(os.path.join(output_folder, "cFIIRMS_per_year.csv"), header=["detections"])
days_per_cell.head(50).to_csv(os.path.join(output_folder, "FIIRMS_busiest_cells.csv"),
                              header=["days_with_fire"])
print("\nSaved FIIRMS_per_year.csv and FIIRMS_busiest_cells.csv in", output_folder)


# 9. Plots
# map of every detection, coloured by where it is
plt.figure(figsize=(8, 7))
plt.scatter(lon[~mainland], lat[~mainland], s=0.5, color="grey", label="not mainland")
plt.scatter(lon[mainland], lat[mainland], s=0.5, color="red", label="mainland")
plt.xlabel("longitude")
plt.ylabel("latitude")
plt.legend(markerscale=10)
plt.title("FIIRMS detections")
plt.tight_layout()
plt.savefig("figures/check_FIIRMS_map.png", dpi=150)

# detections per year and per month
fig, axes = plt.subplots(1, 2, figsize=(14, 4))
axes[0].bar(per_year.index, per_year.values)
axes[0].set_title("Detections per year")
axes[1].bar(per_month.index, per_month.values)
axes[1].set_title("Detections per month (all years)")
axes[1].set_xticks(range(1, 13))
plt.tight_layout()
plt.savefig("figures/check_FIIRMS_counts.png")

print("Saved figures/check_FIIRMS_map.png and figures/check_FIIRMS_counts.png")