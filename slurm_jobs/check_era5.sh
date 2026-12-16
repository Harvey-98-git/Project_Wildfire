#!/bin/bash
# Slurm job to run the ERA5 weather checks across each years (no changing to data yet)
# Submitted via: cd Project_Wildfire; sbatch slurm_jobs/check_era5.sh
#SBATCH --job-name=check_weather
#SBATCH --partition=teach_cpu
#SBATCH --account=phys040684
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=1
#SBATCH --time=0:15:00
#SBATCH --mem=4G
#SBATCH --output=logs/check_weather_%j.out

source ~/initMamba.sh
mamba activate wildfire

cd $SLURM_SUBMIT_DIR
python scripts/check_era5.py