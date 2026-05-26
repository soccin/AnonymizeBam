# AnonymizeBam

Anonymizes BAM files for safe sharing by replacing instrument-identifying information
while preserving the structure and format of the file.

## What it transforms

| Field | Original | Anonymized |
|-------|----------|------------|
| Query name — sequencer ID | `A12345`, `LH00001` | `B0XXXX` (format-preserving encryption) |
| Query name — run number | `0042` | deterministic 3-digit hash |
| Query name — flowcell ID | `HCB5WDRX2` | `HXXXXXXXX` (deterministic, Base32) |
| Read group IDs (`RG`) | arbitrary strings | sequential integers (1, 2, 3, ...) |
| `PG` header records | present | stripped |

Lane, tile, x, and y coordinates in query names are left unchanged.
The anonymization is deterministic: the same input always produces the same output,
so IDs remain consistent across multiple BAM files from the same run.

## Setup

**1. Clone and create the virtual environment**

```bash
git clone git@github.com:soccin/AnonymizeBam.git
cd AnonymizeBam
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Requires Python 3.10+.

**2. Configure encryption keys**

```bash
cp config.example.ini config.ini
```

Edit `config.ini` and set your `key` (32 hex chars) and `tweak` (14 hex chars).
`config.ini` is gitignored and must never be committed.

The key and tweak are the secret that protects the anonymization — anyone with
the same key/tweak can reverse-map anonymized IDs back to originals.
Keep them consistent across all BAM files that need to be cross-referenced.

## Usage

**Direct**

```bash
source venv/bin/activate
python3 anonymizeBam.py input.bam output.anon.bam
```

**Via Slurm**

```bash
mkdir -p SLM
sbatch anonymizeBam.sh input.bam
```

Output is written to `input.anon.bam` alongside the input file.
Slurm logs go to `SLM/anonymizeBam.<jobid>.out`.

## Dependencies

- [pysam](https://pysam.readthedocs.io/) — BAM I/O
- [ff3](https://github.com/capitalone/ff3) — format-preserving encryption (FF3-1)
- [pycryptodome](https://pycryptodome.readthedocs.io/) — AES backend for ff3
