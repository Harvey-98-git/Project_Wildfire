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


## 12 Dec 26
- Downloaded FIRMS VIIRS SUOMI C2 in .csv format through NASA site and used scp command to transfer to BP work folder ith 1Tb storage 
- Data collected from 2012-2024, archived data (thoroughly processed and cleaned on NASA's behalf) which passes twice a day (13:30 & 01:30)
- Resolution is 375 x 375 at nadir (directly above SUOMI NPP satellite) and stretches the further away (approx 800m)  which is incorporated into the .csv with also a confidence column that could be used to flag false positives in assignment 2
- Rows are recorded if a fire is detected within the resolution box so can be any size below the resolution
- NOTE: SUOMI NPP satellite mission ended 2 Nov 26 and has been replaced by the NOAA-20/21 satelltie but the VIIRS tool for fire detection remains same on satellites and so transitioning will not be an issue for future data thus we can train on 2012-24
- Using Microsofts Data Wrangler extension to view data and also terminal for LINUX practice
- How VIIRS fire detection works:
1) VIIRS = Visible Infrared Imaging Radiometer
2) Scans per pixel the wavelength of light returned to the satellite 
3) Fire produces shorter wavelength at higher K through Wiens law, compared to normal vegetation, and so bands of infrared detection rises more than other bands indicating fire 
4) Flags pixels above threshold while also comparing to neighbours for less obvious fires
5) Masks clouds, water and sun glint which can cause falso positives and therefore VIIRS is unable to give fire size and temperature only a point wise detection

- Built FIIRMS_check.py to ensure .csv gives expected data ranges and mainland spain outline and ran succesfully
- Built check_CSV as a generic function script in src folder


## 13 Dec 26
- Quickly built check_era5.py script to do same pre analysis of the data and if it is what we expect to see, this is the refernce dataset and we also did most independant cleaning in earth engine e.g. -9999 to NaNs etc
- Succesful run with madrid avg temp fluctuation across each year as expected and figure soutputted in figures folder
- One point to note was that era 5 turns cells with more sea than land into entirely sea cells, meaning coastal regions have no weather and fires are not able to de betected there, for now I ill leave this but this was why Almeria returned 0mm which is something to compensate for in assignment 2 some how I think

## 15-16 Dec 26
- Building `build_table.py` script
- Ran ERA 5 check across 13 years downloaded (same grid acros each yer and sea cells marked as NaN) so now all 3 datasets individually cehcked before combining
- installed polars, zarr, scipy in wildfire venv
- Looked up and found not able to run interactive sessions, srun, so just keeping to submitting several mini batches as scripts are built
- Fire VIIRS dataset: 250,065 raw --> 148,208 cleaned (up to 2024, kept low confidence for assignment 1, Balearics removed)
- Era 5 and static dataset keeps same time zone, UTC so no conversion needed and grid orientation checked
- Higher dimensional data for convLSTM stored as a .zarr cube with 30 day incriment
- data also stored as .parquet file for SVM, randomforest, and logistic regression
- `src/measure.py` function script created and used to measure peak memory, time and file size and will be used for method analysis

- `Full build details:`
1. 24,618,023 rows (5219 cells x 4717 days)
2. 0 missing valeus (as expected)
3. fire occurence = 0.202%
4. 49sec on 1 core
5. approx 1.4Gb / year
6. peak memory usage = 6.2Gb
7. stored disk storage - table = 738Mb, cube = 750Mb

- running this script in full reuired no parallelisation across da


## 17 Dec 26
- checked loading table:
1. removed jan month 2012 to allow warm up period fo 30 days since rain accumulation variable and lets all data run from the same start
2. fires max in 2017 and lowest in 2024 - saved to figures folder
3. loading the table requires 3x more memory than it size

- Decided to run scaling of data via days rather than using regions alognside days --> matches how data grows in real time 
- Training pool: 2012-2023 in random nested incriments of 20, 60, 200, 600, 2000, 4352 days (roughly log scaling)
- Testing pool: all of 2024
- Training not randomly split like most methods use when learning of rows of dataset --> neighbouring cells and days are often nearly identical which can falsely increase accuracy (data leakage)
- wrote `src/load_data.py`:
1. fixed seed = 50
2. nested random days
3. scan_parquet uses lazy loading --> doesnt load all data just what is needed after specifying through plolars collect() function --> lets us keep memory measurement reflective as otherwise peak memory would have the whole table size incorporated into memory AND FASTER 

- save_result.py script in src folder



