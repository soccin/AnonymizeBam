# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Purpose

Anonymizes BAM files for sharing by replacing identifying information in read names and headers:
- Sequencer ID, run number, and flowcell ID in query names are transformed using format-preserving encryption (FF3 cipher) and deterministic checksums
- Read group IDs are remapped to sequential integers
- PG (program group) header records are stripped

## Running

Submit via Slurm:
```bash
sbatch anonymizeBam.sh <input.bam>
```
Output is written to `<input>.anon.bam` alongside the input file.

Run directly (requires activated venv):
```bash
source venv/bin/activate
python3 anonymizeBam.py <input.bam> <output.bam>
```

## Environment

- Python 3.10.14 (Spack gcc-12.2.0 build)
- Venv at `./venv/` — recreate with:
  ```bash
  python3 -m venv venv
  source venv/bin/activate
  pip install -r requirements.txt
  ```
- Key dependencies: `pysam`, `ff3` (format-preserving encryption), `pycryptodome`

## Architecture

Single-file Python tool (`anonymizeBam.py`) with three layers:

1. **FF3 cipher** (`FF3Cipher`) — encrypts the numeric portion of the sequencer ID using a fixed key/tweak. The letter prefix is hashed separately to preserve format while masking identity.

2. **LCG checksum** (`checksum` / `random_int`) — deterministic pseudo-random transform applied to run number and flowcell ID. Same input always produces the same output (useful for cross-file consistency).

3. **pysam BAM I/O** (`process_bam`) — streams reads, rewrites the header with remapped RG IDs, and reconstructs each query name in-place.

The `@cache` decorator on `anonymize_seq_fc_id` memoizes results — each unique `(seq_id, run_num, flowcell_id)` triple is only encrypted once per run.

## Key Constants

The encryption key and tweak in `anonymizeBam.py` are **fixed** — changing them will produce different (incompatible) anonymized IDs for the same inputs. Keep them stable across runs if cross-file consistency matters.
