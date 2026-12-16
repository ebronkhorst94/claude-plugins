"""Whisper's own command line, using the Mac GPU when there is one.

Run with the Python that Whisper is installed in. Takes the same arguments as `whisper`.
"""

import sys

import torch
from whisper import timing
from whisper.transcribe import cli

if torch.backends.mps.is_available():
    # word timing needs float64, which MPS lacks; only that step moves to the CPU
    align = timing.dtw
    timing.dtw = lambda cost: align(cost.cpu())
    sys.argv += ["--device", "mps"]

sys.exit(cli())
