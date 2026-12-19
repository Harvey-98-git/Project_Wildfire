#!/bin/bash
#SBATCH --job-name=logreg_large
#SBATCH --partition=teach_cpu
#SBATCH --account=phys040684
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=1
#SBATCH --time=0:30:00
#SBATCH --mem=15G
#SBATCH --output=logs/logreg_large_%j.out

source ~/initMamba.sh
mamba activate wildfire

cd $SLURM_SUBMIT_DIR

SCRIPT=scripts/logistic_regression.py

python -u $SCRIPT 600 1
python -u $SCRIPT 600 2
python -u $SCRIPT 600 3
python -u $SCRIPT 2000 1
python -u $SCRIPT 2000 2
python -u $SCRIPT 2000 3
python -u $SCRIPT 4352 1
python -u $SCRIPT 4352 2
python -u $SCRIPT 4352 3