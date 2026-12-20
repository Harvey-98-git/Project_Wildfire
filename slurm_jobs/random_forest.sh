#!/bin/bash
#SBATCH --job-name=forest_large
#SBATCH --partition=teach_cpu
#SBATCH --account=phys040684
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=4
#SBATCH --time=3:00:00
#SBATCH --mem=20G
#SBATCH --output=logs/forest_large_%j.out

source ~/initMamba.sh
mamba activate wildfire

cd $SLURM_SUBMIT_DIR

SCRIPT=scripts/random_forest.py

python -u $SCRIPT 600 1
python -u $SCRIPT 2000 1
python -u $SCRIPT 4352 1