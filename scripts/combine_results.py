import polars as pl

results = pl.read_csv("outputs/results/*.csv")     
results = results.sort("method", "n_days")
print(results)
results.write_csv("outputs/all_runs.csv")
print("rows:", results.height)