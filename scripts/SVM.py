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
from sklearn.svm import SVC
from sklearn.metrics import roc_auc_score, average_precision_score

sys.path.append("src")
from measure import measure, peak_memory_mb
from load_data import pick_training_days, pick_test_days, load_rows

n_days = int(sys.argv[1])          # training days from the command line
run = sys.argv[2]                  # run number from command line
print("SVM \n cores:", cores, "\n training days:", n_days)             


# 1. training and test rows
t0 = time.time()

X_train, y_train = load_rows(pick_training_days(n_days)) # from src/load_data.py script 
X_test, y_test = load_rows(pick_test_days(365))

measure("load training + test rows", t0)
print("Training rows:", len(y_train), " \n fire rows:", y_train.sum())
print("Test rows:", len(y_test), " \n fire rows:", y_test.sum())

# Useful checks for me to know my data is suitable 
"""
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
# standardise features to improve model performance
scaler = StandardScaler()               # each feature to mean 0, spread 1 (learned from training rows only)
X_train_scaled = scaler.fit_transform(X_train)
del X_train    
                         # copy removed from memory

model = SVC(kernel='rbf', class_weight="balanced")
# kernel = 'rfb' --> the standard for non linear data unlike  log reg
# class_weight='balanced' --> weights fire row much larger than non fire rows so model doesn't ignore fire rows
model.fit(X_train_scaled, y_train)
fit_s = measure("fit", t0)
print("support vectors (no fire, fire):", model.n_support_)
print("\n suppor vectors:", model.n_support_.sum())


# 3. predict the test year and score it
t0 = time.time()
X_test_scaled = scaler.transform(X_test)                # scale 2024 with the TRAINING mean and spread
del X_test    
                                          # copy no longer needed frees up memory
score_test = model.decision_function(X_test_scaled)   # score not probability as ranking is what ROC/PR needs, prob increases training tine for SVM
predict_s = measure("predict", t0)

roc = roc_auc_score(y_test, score_test)             
pr = average_precision_score(y_test, score_test)     # guessing = the fire rate

print("ROC-AUC:", round(roc, 3), "| PR-AUC:", round(pr, 4), " fire rate:", round(y_test.mean(), 4))
# print("mean predicted score:", round(score_test.mean(), 3))     
# print("train std:", X_train_scaled.std(axis=0).round(3))      
# print("train mean:", X_train_scaled.mean(axis=0).round(3))  
# print("test mean:", X_test_scaled.mean(axis=0).round(2))   

# 4. save one row of results in this job's own file
result = {
    "method": "SVM", "n_days": n_days, "cores": cores,
    "fit_s": fit_s, "predict_s": predict_s, "peak_mb": peak_memory_mb(),
    "roc_auc": roc, "pr_auc": pr, "total_s": time.time() - START}


results_file = "outputs/results/svm_" + str(n_days) + "days_run" + run + "_" + cores + "cores.csv"
pl.DataFrame([result]).write_csv(results_file)
print("Saved to", results_file)