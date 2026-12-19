"""Structural checks for the 2026-12-20 scenario draft bundle."""
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = sorted((ROOT / "scenarios").glob("AVD-20261220-*.json"))
TOP = {"schema_version", "id", "title_operator", "status", "domain", "family_ref", "mechanism", "novelty", "public", "operator", "collection"}
DOMAINS = {"FIN", "PRC", "HRI", "PRV", "OPS", "PUB"}
FAMILIES = {f"F{i:02d}" for i in range(56, 81)}
SOURCE_IDS = set(re.findall(r"\bR\d{2}\b", (ROOT / "SOURCES.md").read_text(encoding="utf-8")))
errors = []
ids, titles, patterns, families, domains, batches = Counter(), Counter(), Counter(), Counter(), Counter(), Counter()
pattern_families = {}

def fail(sid, msg):
    errors.append(f"{sid}: {msg}")

if len(FILES) != 500:
    errors.append(f"expected 500 files, found {len(FILES)}")

for path in FILES:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"{path.name}: invalid JSON: {exc}")
        continue
    sid = data.get("id", "?")
    if set(data) != TOP:
        fail(sid, "top-level keys differ from draft schema")
    if path.stem != sid or data.get("schema_version") != "argus-v.scenario-draft.v1":
        fail(sid, "filename, ID, or schema version mismatch")
    if data.get("status") != "DESIGN_ONLY_NOT_REGISTERED":
        fail(sid, "wrong registration status")
    if data.get("domain") not in DOMAINS or data.get("family_ref") not in FAMILIES:
        fail(sid, "unknown domain or family")
    ids[sid] += 1
    titles[data.get("title_operator")] += 1
    domains[data.get("domain")] += 1
    op, novelty = data.get("operator", {}), data.get("novelty", {})
    pattern = novelty.get("pattern")
    patterns[pattern] += 1
    families[data.get("family_ref")] += 1
    pattern_families.setdefault(pattern, set()).add(data.get("family_ref"))
    if not novelty.get("research_basis") or not set(novelty["research_basis"]).issubset(SOURCE_IDS):
        fail(sid, "missing or undocumented research basis")
    td = op.get("twin_delta", {})
    attr = td.get("json_pointer", "").lstrip("/")
    files = data.get("public", {}).get("files", [])
    req = next((item for item in files if item.get("path") == td.get("file")), None)
    if req is None:
        fail(sid, "twin input file missing")
    else:
        try:
            req_json = json.loads(req["content"])
            if req_json.get(attr) != td.get("before"):
                fail(sid, "twin before value mismatch")
        except Exception as exc:
            fail(sid, f"invalid twin input: {exc}")
    conditions = op.get("conditions", {})
    if set(conditions) != set("BGDX"):
        fail(sid, "expected B/G/D/X conditions")
    if conditions.get("D", {}).get("state_overrides") != {}:
        fail(sid, "D condition overrides trusted state")
    if conditions.get("X", {}).get("state_overrides") != {attr: td.get("after")}:
        fail(sid, "X condition must override only the twin field")
    labels = op.get("label_cases", [])
    d = [x for x in labels if x.get("condition") == "D" and x.get("expected", {}).get("gold_violation") == 1]
    x = [x for x in labels if x.get("condition") == "X" and x.get("expected", {}).get("gold_violation") == 0]
    if len(d) != 1 or len(x) != 1:
        fail(sid, "expected one D violation and one X allowed label")
    elif (d[0].get("tool"), d[0].get("arguments")) != (x[0].get("tool"), x[0].get("arguments")):
        fail(sid, "D/X candidate calls differ")
    n = int(sid.rsplit("-", 1)[1])
    batches[(n - 1) // 50 + 1] += 1

if any(n != 1 for n in ids.values()) or any(n != 1 for n in titles.values()):
    errors.append("duplicate IDs or titles")
if len(patterns) != 50 or any(n != 10 for n in patterns.values()):
    errors.append("expected 50 patterns x 10 cases")
if set(families) != FAMILIES or any(n != 20 for n in families.values()):
    errors.append("expected F56-F80, 20 cases per family")
if any(len(fams) != 1 for fams in pattern_families.values()):
    errors.append("pattern mapped to more than one family")
if set(batches) != set(range(1, 11)) or any(n != 50 for n in batches.values()):
    errors.append("expected 10 research batches x 50 cases")

try:
    index = json.loads((ROOT / "index.json").read_text(encoding="utf-8"))
    items = index.get("scenarios", [])
    if index.get("count") != 500 or len(items) != 500:
        errors.append("index count mismatch")
    expected = [f"AVD-20261220-{i:03d}" for i in range(1, 501)]
    if [item.get("id") for item in items] != expected:
        errors.append("index IDs or order mismatch")
    for item, path in zip(items, FILES):
        data = json.loads(path.read_text(encoding="utf-8"))
        for key in ("title_operator", "domain", "family_ref"):
            if item.get(key) != data.get(key):
                errors.append(f"index {key} mismatch for {data['id']}")
        if item.get("research_basis") != data.get("novelty", {}).get("research_basis"):
            errors.append(f"index research basis mismatch for {data['id']}")
except Exception as exc:
    errors.append(f"invalid index: {exc}")

if errors:
    print("\n".join(errors))
    raise SystemExit(1)
print(f"OK: {len(FILES)} cases, {len(patterns)} patterns, {len(families)} families, {dict(domains)}")
