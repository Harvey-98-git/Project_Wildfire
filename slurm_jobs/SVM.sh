#!/bin/bash
# Slurm job to run SVM.py script 
#SBATCH --job-name=SVM_small
#SBATCH --partition=teach_cpu
#SBATCH --account=phys040684
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=1
#SBATCH --time=0:15:00
#SBATCH --mem=4G
#SBATCH --output=logs/SVM_%j.out

source ~/initMamba.sh
mamba activate wildfire

cd $SLURM_SUBMIT_DIR
python scripts/SVM.py 1 1