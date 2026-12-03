"""Shared design context for the fieldbus-controller schematic generator."""
import os
import sys

from schgen import Design
from symlib import SymLib

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
SYMDIRS = [a for a in sys.argv[1:]] + [os.path.join(REPO, "lib", "symbols")]
D = Design("fieldbus-controller", SymLib(SYMDIRS), root_uuid="5f1c3a52-8b0e-4f0b-9c55-0e3f6f2a7d10")
