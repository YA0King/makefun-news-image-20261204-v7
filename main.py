#!/usr/bin/env python3
"""Ship the pre-rendered 12-04 news poster to the grading output dir.

The poster is a fixed asset (entry.png) that lives in this repository
next to this file. This program is only the delivery step: find the
asset, copy it into the directory the grader reads, and prove the copy
arrived intact by comparing its size and SHA-256 digest against the
values baked in below.

Only the Python standard library is used here, and nothing in this
file touches the network: the scoring sandbox has no third-party
packages and no PIL, so a plain byte copy with a checksum gate is the
whole grading run.
"""

import hashlib
import os
import shutil
import sys

# What the delivered poster must look like, byte for byte. These are
# filled in after render.py produces entry.png.
EXPECTED_SIZE = 544668
EXPECTED_SHA256 = ("bf7907c23076bf161d70e35bc31288e347d7eb0eb4d28ec94dd4245f323a4705")

POSTER_NAME = "entry.png"


def here():
    """Directory holding this script, whatever the caller's cwd is."""
    return os.path.dirname(os.path.abspath(__file__))


def sha256_of(path):
    """SHA-256 hex digest of a file, read in small chunks."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            block = handle.read(65536)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def abort(message):
    """Print a fatal problem on stderr and stop with a nonzero code."""
    print("error: %s" % message, file=sys.stderr)
    sys.exit(1)


def run():
    asset_path = os.path.join(here(), POSTER_NAME)
    if not os.path.isfile(asset_path):
        abort("missing poster next to script: %s" % asset_path)

    target_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        os.makedirs(target_dir, exist_ok=True)
    except OSError as exc:
        abort("cannot create output directory %s: %s" % (target_dir, exc))

    target_path = os.path.join(target_dir, POSTER_NAME)
    try:
        shutil.copyfile(asset_path, target_path)
    except OSError as exc:
        abort("cannot copy %s to %s: %s" % (asset_path, target_path, exc))

    got_size = os.path.getsize(target_path)
    if got_size != EXPECTED_SIZE:
        abort("size mismatch for %s: expected %d bytes, got %d"
              % (target_path, EXPECTED_SIZE, got_size))

    got_digest = sha256_of(target_path)
    if got_digest != EXPECTED_SHA256:
        abort("sha256 mismatch for %s: expected %s, got %s"
              % (target_path, EXPECTED_SHA256, got_digest))

    print("wrote %s (%d bytes, sha256 %s...)"
          % (target_path, got_size, got_digest[:12]))
    return 0


if __name__ == "__main__":
    sys.exit(run())
