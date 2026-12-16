#!/bin/bash
# Slurm job to run the VIIRS checks
# Submitted via: cd Project_Wildfire; sbatch slurm_jobs/check_FIIRMS.sh
#SBATCH --job-name=check_viirs
#SBATCH --partition=teach_cpu
#SBATCH --account=phys040684
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=1
#SBATCH --time=0:10:00
#SBATCH --mem=1G
#SBATCH --output=logs/check_viirs_%j.out

source ~/initMamba.sh
mamba activate wildfire

cd $SLURM_SUBMIT_DIR
python scripts/check_FIIRMS.py
