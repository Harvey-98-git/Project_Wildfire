"""
Same script as logistic_egression.py but we have changed

"""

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

from sklearn.ensemble import RandomForestClassifier # Changed from logistic regression imports

from sklearn.metrics import roc_auc_score, average_precision_score

sys.path.append("src")
from measure import measure, peak_memory_mb
from load_data import pick_training_days, pick_test_days, load_rows

n_days = int(sys.argv[1])          # training days from the command line
run = sys.argv[2]                  # run number from command line
print("Random forest \n cores:", cores, "\n training days:", n_days)            


# 1. training and test rows
t0 = time.time()

X_train, y_train = load_rows(pick_training_days(n_days)) # from src/load_data.py script 
X_test, y_test = load_rows(pick_test_days(365))

measure("load training + test rows", t0)
print("Training rows:", len(y_train), " \n fire rows:", y_train.sum())
print("Test rows:", len(y_test), " \n fire rows:", y_test.sum())

# Useful checks for me to know my data is suitable 
"""
print("shape train:", X_train.shape)      
print("shape test:", X_test.shape)          

print("missing values:", np.isnan(X_train).sum())   
print("missing values:", np.isnan(X_test).sum())   

print("label values:", np.unique(y_test))   
print("dtype:", X_train.dtype)             
print("dtype:", X_test.dtype)              
"""

# 2. train 
# No scalng required as trees investigate one variable 
t0 = time.time()
model = RandomForestClassifier(n_estimators=100, n_jobs=int(cores), class_weight="balanced", random_state=1111)   
# 100 trees built in parallel on specified nubmer of cores
model.fit(X_train, y_train)
fit_s = measure("fit", t0)

del X_train                              # training rows no longer needed

# tree size: this is what uses the memory
nodes = []

for tree in model.estimators_:
    nodes.append(tree.tree_.node_count)

print("average nodes per tree:", round(np.mean(nodes)))


# 3. predict the test year and score it
t0 = time.time()
p_test = model.predict_proba(X_test)[:, 1]     
predict_s = measure("predict", t0)

roc = roc_auc_score(y_test, p_test)             
pr = average_precision_score(y_test, p_test)     # guessing = the fire rate

print("ROC-AUC:", round(roc, 3), "\n PR-AUC:", round(pr, 4), " \nfire rate:", round(y_test.mean(), 4))


# 4. save one row of results in this job's own file
result = {
    "method": "forest", "n_days": n_days, "cores": cores,
    "fit_s": fit_s, "predict_s": predict_s, "peak_mb": peak_memory_mb(),
    "roc_auc": roc, "pr_auc": pr, "total_s": time.time() - START}


results_file = "outputs/results/forest_" + str(n_days) + "days_run" + run + "_" + cores + "cores.csv"
pl.DataFrame([result]).write_csv(results_file)
print("Saved to", results_file)