"""All case rows, in batch order (50 per batch; a new web-search round precedes every batch after the first)."""
import importlib

CASES = []
for _b in range(1, 20):
    try:
        CASES += importlib.import_module(f"cases_b{_b}").CASES
    except ModuleNotFoundError:
        break
