import sys
import configparser
from functools import cache
from pathlib import Path

import pysam
from ff3 import FF3Cipher
import random

import re
TRAILING_DIGITS = re.compile(r'\d+$')

BASE32_CHARS = "ABCDEFGHJKMNPRSTUVWXYZ0123456789"

# Load encryption parameters from config.ini (not checked into version control)
_config_path = Path(__file__).parent / "config.ini"
if not _config_path.exists():
    print(f"Error: config.ini not found at {_config_path}", file=sys.stderr)
    print("", file=sys.stderr)
    print("Copy config.example.ini to config.ini and fill in your key and tweak:", file=sys.stderr)
    print(f"  cp {_config_path.parent}/config.example.ini {_config_path}", file=sys.stderr)
    sys.exit(1)

_config = configparser.ConfigParser()
_config.read(_config_path)
ENCRYPTION_KEY = _config["ff3"]["key"]
ENCRYPTION_TWEAK = _config["ff3"]["tweak"]

cipher = FF3Cipher(ENCRYPTION_KEY, ENCRYPTION_TWEAK)

# Global state for LCG random number generator
_lcg_state = 42


def random_int(cs: int = 0) -> int:
    """Generate next random integer using Linear Congruential Generator.

    Args:
        cs: Checksum value to add to the state calculation.

    Returns:
        The next random integer from the LCG sequence.
    """
    global _lcg_state
    # LCG parameters from Numerical Recipes
    a = 1664525
    c = 1013904223
    m = 2**32
    _lcg_state = (a * _lcg_state + c + cs) % m
    return _lcg_state


def checksum(text: str) -> int:
    """Calculate deterministic checksum from string.

    Resets LCG state and runs through characters to generate
    a consistent checksum for the same input.

    Args:
        text: Input string to checksum.

    Returns:
        Integer checksum value.
    """
    global _lcg_state
    _lcg_state = 42

    padded_text = "3.14" + text + "PAD"
    cs = 21
    for char in padded_text:
        cs = random_int(ord(char) + cs)
    return cs


@cache
def anonymize_seq_fc_id(
    seq_id: str, run_num: str, flowcell_id: str
) -> tuple[str, str, str]:
    """Anonymize sequencer ID, run number, and flowcell ID.

    Uses format-preserving encryption for seq_id and deterministic
    transformations for run_num and flowcell_id based on checksums.

    Args:
        seq_id: Sequencer ID (e.g., 'B00001').
        run_num: Run number string.
        flowcell_id: Flowcell identifier.

    Returns:
        Tuple of (anonymized_seq_id, anonymized_run_num, anonymized_flowcell_id).
    """

    # Encrypt seq_id using format-preserving encryption

    #
    # Need to handle various cases
    # - A12345
    # - LH12345
    # mix in the inital letters
    #

    seq_id_num = TRAILING_DIGITS.search(seq_id).group()
    seq_id_hash = hash(seq_id[:(len(seq_id)-len(seq_id_num))]) % 1000
    seq_id_prefix = f"{seq_id_hash:04d}"

    encrypted = cipher.encrypt(seq_id_num + seq_id_prefix)
    anon_seq_id = "B0" + encrypted[-4:]

    # Generate deterministic run number from checksum
    anon_run_num = "%03d" % (checksum(run_num) % 1000)

    # Generate deterministic flowcell ID from checksum
    random.seed(checksum(flowcell_id))
    anon_flowcell_id = "H" + "".join(random.choices(BASE32_CHARS, k=7)) + "X"

    return (anon_seq_id, anon_run_num, anon_flowcell_id)


# Global counter for read group sequential numbering
RG_SEQ_NUM = 0

def update_rg_id(old_id: str) -> str:
    """Transform read group ID to sequential number.

    Args:
        old_id: Original read group ID.

    Returns:
        Sequential number as string (1, 2, 3, ...).
    """
    global RG_SEQ_NUM
    RG_SEQ_NUM += 1
    return str(RG_SEQ_NUM)


def process_bam(input_bam: str, output_bam: str) -> None:
    """Anonymize BAM file by transforming read group IDs and query names.

    Reads input BAM, transforms all read group IDs to sequential numbers,
    anonymizes query name components (sequencer ID, run number, flowcell ID),
    and writes anonymized BAM to output.

    Args:
        input_bam: Path to input BAM file.
        output_bam: Path to output BAM file.
    """
    with pysam.AlignmentFile(input_bam, "rb") as inf:
        header = inf.header.to_dict()
        rg_id_map = {}

        # Remove program group information from header
        header = {k: header[k] for k in header if k != "PG"}

        # Build mapping of old read group IDs to new sequential IDs
        if "RG" in header:
            for rg in header["RG"]:
                old_id = rg["ID"]
                new_id = update_rg_id(old_id)
                rg_id_map[old_id] = new_id
                rg["ID"] = new_id
                rg["PU"] = rg["LB"]+":"+new_id

        with pysam.AlignmentFile(output_bam, "wb", header=header) as outf:
            for read in inf:
                # Update read group tag
                old_rg = read.get_tag("RG")
                read.set_tag("RG", rg_id_map[old_rg])

                # Anonymize query name components
                # Format: seqid:runnum:fcid:lane:tile:x:y
                query_parts = read.query_name.split(":")
                anon_seq_id, anon_run_num, anon_flowcell_id = anonymize_seq_fc_id(
                    query_parts[0], query_parts[1], query_parts[2]
                )

                # Reconstruct query name with anonymized components
                read.query_name = ":".join(
                    [anon_seq_id, anon_run_num, anon_flowcell_id] + query_parts[3:]
                )

                outf.write(read)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(f"Usage: {sys.argv[0]} <input.bam> <output.bam>", file=sys.stderr)
        sys.exit(1)

    process_bam(sys.argv[1], sys.argv[2])
