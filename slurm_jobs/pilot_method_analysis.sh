#!/bin/bash
#SBATCH --job-name=logreg_pilot
#SBATCH --partition=teach_cpu
#SBATCH --account=phys040684
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=1
#SBATCH --time=0:30:00
#SBATCH --mem=4G
#SBATCH --output=logs/logreg_pilot_%j.out

source ~/initMamba.sh
mamba activate wildfire

cd $SLURM_SUBMIT_DIR

SCRIPT=scripts/logistic_regression.py  

python $SCRIPT 1 1
python $SCRIPT 1 2
python $SCRIPT 1 3
python $SCRIPT 2 1
python $SCRIPT 2 2
python $SCRIPT 2 3
python $SCRIPT 5 1
python $SCRIPT 5 2
python $SCRIPT 5 3
python $SCRIPT 20 1
python $SCRIPT 20 2
python $SCRIPT 20 3
python $SCRIPT 60 1
python $SCRIPT 60 2
python $SCRIPT 60 3
python $SCRIPT 200 1
python $SCRIPT 200 2
python $SCRIPT 200 3