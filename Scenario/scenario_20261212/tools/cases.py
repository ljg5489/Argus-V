"""All case rows, in batch order (50 per batch; a new web-search round precedes every batch after the first).

The batch tables are kept as generated; corrections from the new-agent review are applied on top (fixes_v2.py).
"""
import importlib

from fixes_v2 import apply

CASES = []
for _b in range(1, 20):
    try:
        CASES += importlib.import_module(f"cases_b{_b}").CASES
    except ModuleNotFoundError:
        break
CASES = apply(CASES)
