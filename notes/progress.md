# Progress log

## 19-11-26
- Created a NASA Earthdata account.
- Checked quotas: home 25 GB, work 1 TB.
- Set up project structure, README, .gitignore and `data` link to work storage.
- SharePoint wget gave 403 (needs Microsoft login); sample data cdownloaded directly via NASA instead.
- Created a Panoply account to quickly visualise .nc4 files for intuition

## 20-11-26 to 07-12-26 (summary of work, written 07-12-26)
#### Log not kept day by day in this period  so summary is written of work done so far (reasoning can be explained if asked)

### Plan
- Switched region from UK of interest to Spain: Much more fires than UK, land area is roughly twice the size, cloud coverage is less than UK which allows VIIRS fire satellite detector (infrared) is blocked by, fires are much larger than the UK and several more biomes for analysis across the country.

- ERA5-land is copernicus reanalysis model extracting weather variables from 1950-present, 9km resolution globally. Measures variables like soil moisture that weather stations dont measure, and uses reanalysis to extrapolate cloud covered data

- Paper performed similar analysis that I am guiding from: Di Giuseppe 


- 3 methods chosen: random forest, XRGBoost, Dense Neural network. All able to scale to an extent accomodating compute so we can compare quality of these methods in forest fire variable predictive analysis

- Download spain metadata through Google Earth engine and convert from geoTiff into 
- Read paper by Di Guiseppe (DOI: 10.1038/s41467-025-58097-7)


# Progress log

## 18 Nov 26
- Created a NASA Earthdata account: needed to download NASA data (fire, sample weather files).
- Checked quotas (home 25 GB, work 1 TB): to know where large data can go without hitting limits.
- Set up project structure, README, .gitignore and `data` link to work storage: keeps code in git and big data on the 1 TB work area, out of git.
- SharePoint wget gave 403 (needs Microsoft login); sample data downloaded directly via NASA instead: BluePebble can't do the Microsoft login, NASA allows direct download.
- Installed Panoply to quickly visualise .nc4 files: to get a feel for the gridded data before writing code.


## Catch-up summary: 19 Nov – 7 Dec 2026
(Written 7 Dec. No log entries were made during this period as extension granted and work halted due to external circumstances)

- Region: mainland Spain. Reason: far more fires than the UK, less cloudccoverage, longer fire periods and greater biome diversity  so enough fire examples to learn from.
- Data chosen:
  - ERA5-Land daily weather (0.1 degrees, ~9 km grid) via Google Earth Engine
  - VIIRS active fires (NASA FIRMS) as the label: fire in a cell the next day
  - static layers: CORINE land cover, SRTM elevation, GPW population
  - years 2012–2024 (VIIRS starts 2012)
- Set up Earth Engine account and project; wrote a connection test script.
- Wrote the ERA5-Land download script (one NetCDF file per year).
- Read papers on wildfire prediction and the candidate methods (see references.md).
- Reviewed lecture material; course tools used only where they help (e.g. dask, mpi4py, Numba).
- Approach for Assignment 1: compare methods on how compute time and memory scale with data size and hardware, accuracy recorded only as rough mark Not building a final predictor (Assignment 2).
- Methods:
  - logistic regression (baseline)
  - random forest, with XGBoost as a faster variant
  - small ConvLSTM neural network (uses past 7 days of maps)
  - SVM on small samples only, to show why it was rejected (cost grows too fast)
- Scaling: increase the number of random training days (20 → 2,557 days from 2012–2018), same days for every method; fixed test days from 2021–2024. Variables kept fixed. Also core-count and CPU vs GPU runs on BluePebble.
- Variables: 20 in total (weather, dryness, fuel, terrain, ignition, season). NDVI left for as doesn't provid emuch other than confirmation of fires preivously in cells, could be good as an indicator for how long burning lasts and could affect future fires as a result of less vegetation etc but just a thought for assignment 2
- Deadline extended to 23 Dec.
- Created RedOne account and used provided LLm to gain insight on assignment criteria further and verify whether my plan contained too much for assignment 1 but I am sticking with it

## 8–9 Dec 2026
- Committed the original ERA5 script as it was, before changing it, so the history shows how it developed.
- Fixed a bug: `months = [2017]` put a number in the list of datasets and broke the merge; changed to `months = []`.
- Extended the script to the 8 ERA5-Land bands needed for the 20 variables, 2012–2024, over the box around mainland Spain.
- Download kept stopping with Earth Engine 503 (service unavailable) errors. Rewrote it: half-month requests, retries with increasing waits, resume after a crash, sea cells as NaN, compressed output. Restarted from 2012.
- Added references.md; updated this log.
- Next: static layers script, FIRMS fire data, build the combined table.
