import os
import time
import sys
START = time.time()         

# limit threads to the cores slurm gave the job
cores = os.environ.get("SLURM_CPUS_PER_TASK", "1")
os.environ["MKL_NUM_THREADS"] = cores        # numpy from course notes
os.environ["NUMEXPR_NUM_THREADS"] = cores
os.environ["OMP_NUM_THREADS"] = cores
os.environ["POLARS_MAX_THREADS"] = cores


import numpy as np
import polars as pl

from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression


sys.path.append("src")
from measure import measure, peak_memory_mb
from load_data import pick_training_days, pick_test_days, load_rows

n_days = 20                 
print("Logistic regression \n cores:", cores, "\n training days:", n_days)

# 1. training and test rows
t0 = time.time()

x_train, y_train = load_rows(pick_training_days(n_days)) # from src/load_data.py script 
x_test, y_test = load_rows(pick_test_days(365))

measure("load training + test rows", t0)
# Useful checks for me to know my data is suitable 
"""
print("Training rows:", len(y_train), " \n fire rows:", y_train.sum())
print("Test rows:", len(y_test), " \n fire rows:", y_test.sum())

print("shape train:", x_train.shape)      
print("shape test:", x_test.shape)          

print("missing values:", np.isnan(x_train).sum())   
print("missing values:", np.isnan(x_test).sum())   

print("label values:", np.unique(y_test))   
print("dtype:", x_train.dtype)             
print("dtype:", x_test.dtype)              
"""

# 2. train
t0 = time.time()
scaler = StandardScaler()               # each feature to mean 0, spread 1 (learned from training rows only)
x_train = scaler.fit_transform(x_train)
model = LogisticRegression(class_weight="balanced", max_iter=1000)   # rare fire rows count as much as the rest
model.fit(x_train, y_train)
fit_s = measure("fit", t0)
print("iterations used:", model.n_iter_[0], "of 1000")    