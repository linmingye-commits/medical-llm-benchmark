#!/bin/bash
#SBATCH -J medec-a2-72b
#SBATCH -p GPU3
#SBATCH -N 1
#SBATCH --gres=gpu:tesla:2
#SBATCH --mem=192G
#SBATCH -c 4
#SBATCH -t 04:00:00
#SBATCH -o slurm-%j.log
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?}"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONUNBUFFERED=1
python3 -m adapters.qwen_a2 "$@"
