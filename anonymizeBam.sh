#!/bin/bash
#SBATCH -J AnonymizeBAM
#SBATCH -o SLM/anonymizeBam.%j.out
#SBATCH -c 2
#SBATCH -t 2-00:00:00
#SBATCH --partition cmobic_cpu,cmobic_pipeline,bic_devs

#
# Anonymize BAM file using Slurm batch processing
#
# Usage: sbatch anonymizeBam.sh <input.bam>
#

if [[ -n "${SLURM_SUBMIT_SCRIPT:-}" ]]; then
    source ~/Code/SLURM/slurm_utils.sh
fi

set -euo pipefail

# Get script directory
if [ -n "${SBATCH_SCRIPT_DIR:-}" ]; then
    SDIR="$SBATCH_SCRIPT_DIR"
else
    SDIR="$( cd "$( dirname "$0" )" && pwd )"
fi

# Validate input
if [[ $# -ne 1 ]]; then
    echo "Error: Missing BAM file argument" >&2
    echo "Usage: sbatch $0 <input.bam>" >&2
    exit 1
fi

INPUT_BAM=$1
echo "Start: "$INPUT_BAM

# Validate input file exists
if [[ ! -f $INPUT_BAM ]]; then
    echo "Error: BAM file not found: $INPUT_BAM" >&2
    exit 1
fi

# Generate output filename
OUTPUT_BAM=${INPUT_BAM/.bam/.anon.bam}

# Activate virtual environment
if [[ ! -f "$SDIR/venv/bin/activate" ]]; then
    echo "" >&2
    echo "Error: Python virtual environment not found at:" >&2
    echo "  $SDIR/venv/" >&2
    echo "" >&2
    echo "To build it, run:" >&2
    echo "  cd $SDIR" >&2
    echo "  python3 -m venv venv" >&2
    echo "  source venv/bin/activate" >&2
    echo "  pip install -r requirements.txt" >&2
    echo "" >&2
    exit 1
fi
source "$SDIR/venv/bin/activate"

# Run anonymization
python3 $SDIR/anonymizeBam.py $INPUT_BAM $OUTPUT_BAM

echo "End: "$INPUT_BAM
