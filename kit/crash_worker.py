"""Deliberately end only this teaching subprocess after its mock commit."""
from pathlib import Path
from os import _exit
import sys
from .runtime import Ledger, Provider

if __name__ == "__main__":
    root = Path(sys.argv[1])
    assert Ledger(root).reserve("acme", "A-06", {"units": 1}) == "new"
    Provider(root).execute("acme", "A-06", {"units": 1})
    _exit(73)  # no local settlement, no finally/cleanup
