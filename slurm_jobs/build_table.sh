#!/bin/bash
# Slurm job to run the ERA5 weather checks across each years 
#SBATCH --job-name=build_table
#SBATCH --partition=teach_cpu
#SBATCH --account=phys040684
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=1
#SBATCH --time=0:20:00
#SBATCH --mem=8G
#SBATCH --output=logs/build_table_%j.out


source ~/initMamba.sh
mamba activate wildfire

cd $SLURM_SUBMIT_DIR

python scripts/build_table.py