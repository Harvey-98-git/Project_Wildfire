
import numpy as np
import polars as pl

TABLE_FOLDER = "/user/home/es23367/Project_Wildfire/data/processed/Table"


FEATURES = ["temp_mean_C", "temp_max_C", "rel_humidity", "wind_speed", "rain_mm", "rain_7d", "rain_30d", "days_since_rain", "soil_moisture_1", "soil_moisture_2",
            "forest_frac", "shrub_frac", "grass_frac", "crop_frac", "built_frac",
            "pop_density", "elevation_m", "slope_deg", "doy_sin", "doy_cos"]

LABEL = "fire_tomorrow"

SEED = 16042005       # kept constant --> my birthday for quick recall


def all_days(first, last):
    # every date from first to last 

    return np.arange(np.datetime64(first), np.datetime64(last) + 1)


def pick_training_days(n_days):

    pool = all_days("2012-02-01", "2023-12-31") # training pool we are sticking to
    np.random.seed(SEED)
    np.random.shuffle(pool)          # shuffles the days in place
    return pool[:n_days]


def pick_test_days(n_days):

    pool = all_days("2024-01-01", "2024-12-30") # testing pool of one year to allow us to get quick accuracy values
    np.random.seed(SEED)
    np.random.shuffle(pool)
    return pool[:n_days]


def load_rows(days):
    # read only the chosen days and only the columns the methods need
    days = pl.Series(days).cast(pl.Date)                          # numpy dates -> polars dates

    rows = pl.scan_parquet(TABLE_FOLDER + "/year_*.parquet")        # looks at files
    rows = rows.filter(pl.col("time").is_in(days))                # keep only the chosen days
    rows = rows.select(FEATURES + [LABEL])                # keep only the needed columns
    rows = rows.collect()                                   

    x = rows.select(FEATURES).to_numpy()          # features as one array - rows x 20
    y = rows[LABEL].to_numpy()                    # label 0/1 per row
    return x, y