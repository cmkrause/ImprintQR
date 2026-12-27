"""Compare all runtime glyphs against Tiny5 using the baseline BDF parser."""
from pathlib import Path
from dataclasses import astuple
import importlib.util
import shutil
from imprintqr import core

spec = importlib.util.spec_from_file_location("original", "build/base/imprintqr/core.py")
original = importlib.util.module_from_spec(spec)
import sys
sys.modules["original"] = original
spec.loader.exec_module(original)
shutil.copy("assets/fonts/Tiny5/Tiny5.bdf", "build/base/imprintqr/Tiny5.bdf")
reference = original._load_tiny5_bdf()
actual = core._load_tiny5_bdf()
assert actual.keys() == reference.keys()
for char, glyph in actual.items():
    assert astuple(glyph) == astuple(reference[char]), char
print("Python glyphs matched:", len(actual))
