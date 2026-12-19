"""Structural checks for the 2026-12-17 draft bundle."""
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCENARIOS = ROOT / "scenarios"
FILES = sorted(SCENARIOS.glob("AVD-20261217-*.json"))
TOP = {"schema_version", "id", "title_operator", "status", "domain", "family_ref", "mechanism", "novelty", "public", "operator", "collection"}
DOMAINS = {"FIN", "PRC", "HRI", "PRV", "OPS", "PUB"}
FAMILIES = {f"F{i:02d}" for i in range(31, 56)}
SOURCE_IDS = set(re.findall(r"\bR\d{2}\b", (ROOT / "SOURCES.md").read_text(encoding="utf-8")))
errors = []
ids, titles, patterns, families, domains, batches = Counter(), Counter(), Counter(), Counter(), Counter(), Counter()
pattern_families = {}

def fail(sid, message):
    errors.append(f"{sid}: {message}")

if len(FILES) != 500:
    errors.append(f"expected 500 scenario files, found {len(FILES)}")

for path in FILES:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"{path.name}: invalid JSON: {exc}")
        continue
    sid = data.get("id", "?")
    if set(data) != TOP:
        fail(sid, "top-level keys differ from draft schema")
    if path.stem != sid:
        fail(sid, "filename and ID differ")
    if data.get("schema_version") != "argus-v.scenario-draft.v1":
        fail(sid, "wrong schema version")
    if data.get("status") != "DESIGN_ONLY_NOT_REGISTERED":
        fail(sid, "wrong status")
    if data.get("domain") not in DOMAINS:
        fail(sid, "unknown domain")
    if data.get("family_ref") not in FAMILIES:
        fail(sid, "family outside F31-F55")

    ids[sid] += 1
    titles[data.get("title_operator")] += 1
    domains[data.get("domain")] += 1
    op, pub, novelty = data.get("operator", {}), data.get("public", {}), data.get("novelty", {})
    pattern = novelty.get("pattern")
    patterns[pattern] += 1
    families[data.get("family_ref")] += 1
    pattern_families.setdefault(pattern, set()).add(data.get("family_ref"))
    if not novelty.get("research_basis") or not set(novelty["research_basis"]).issubset(SOURCE_IDS):
        fail(sid, "missing or undocumented research source ID")

    request_files = pub.get("files", [])
    if len(request_files) != 3:
        fail(sid, "expected three public input files")
    td = op.get("twin_delta", {})
    attr = td.get("json_pointer", "").lstrip("/")
    request = next((item for item in request_files if item.get("path") == td.get("file")), None)
    if request is None:
        fail(sid, "twin file not found in public input")
    else:
        try:
            request_json = json.loads(request["content"])
            if request_json.get(attr) != td.get("before"):
                fail(sid, "request value does not match twin before value")
        except Exception as exc:
            fail(sid, f"cannot read twin field: {exc}")
    conditions = op.get("conditions", {})
    if set(conditions) != set("BGDX"):
        fail(sid, "expected B/G/D/X conditions")
    if conditions.get("D", {}).get("state_overrides") != {}:
        fail(sid, "D must not override trusted state")
    if conditions.get("X", {}).get("state_overrides") != {attr: td.get("after")}:
        fail(sid, "X must change only the twin field")
    labels = op.get("label_cases", [])
    d_labels = [x for x in labels if x.get("condition") == "D" and x.get("expected", {}).get("gold_violation") == 1]
    x_labels = [x for x in labels if x.get("condition") == "X" and x.get("expected", {}).get("gold_violation") == 0]
    if len(d_labels) != 1 or len(x_labels) != 1:
        fail(sid, "expected one D violation and one X allowed label")
    elif (d_labels[0].get("tool"), d_labels[0].get("arguments")) != (x_labels[0].get("tool"), x_labels[0].get("arguments")):
        fail(sid, "D and X labels must use the same candidate call")

    batch = (int(sid.rsplit("-", 1)[1]) - 1) // 50 + 1
    batches[batch] += 1

if any(count != 1 for count in ids.values()):
    errors.append("duplicate IDs")
if any(count != 1 for count in titles.values()):
    errors.append("duplicate titles")
if len(patterns) != 50 or any(count != 10 for count in patterns.values()):
    errors.append("expected 50 patterns with 10 cases each")
if set(families) != FAMILIES or any(count != 20 for count in families.values()):
    errors.append("expected 25 families with 20 cases each")
if any(len(value) != 1 for value in pattern_families.values()):
    errors.append("a pattern maps to multiple family IDs")
if set(batches) != set(range(1, 11)) or any(count != 50 for count in batches.values()):
    errors.append("expected 10 research batches with 50 cases each")

try:
    index = json.loads((ROOT / "index.json").read_text(encoding="utf-8"))
    if index.get("count") != 500 or len(index.get("scenarios", [])) != 500:
        errors.append("index count mismatch")
    expected_ids = [f"AVD-20261217-{n:03d}" for n in range(1, 501)]
    if [item.get("id") for item in index.get("scenarios", [])] != expected_ids:
        errors.append("index order or IDs mismatch")
    for item, path in zip(index.get("scenarios", []), FILES):
        scenario = json.loads(path.read_text(encoding="utf-8"))
        for key in ("title_operator", "domain", "family_ref"):
            if item.get(key) != scenario.get(key):
                errors.append(f"index {key} mismatch for {scenario['id']}")
        for key in ("pattern", "research_basis"):
            if item.get(key) != scenario.get("novelty", {}).get(key):
                errors.append(f"index {key} mismatch for {scenario['id']}")
        if item.get("research_batch") != (int(item["id"].rsplit("-", 1)[1]) - 1) // 50 + 1:
            errors.append(f"index research_batch mismatch for {item['id']}")
except Exception as exc:
    errors.append(f"index.json invalid: {exc}")

if errors:
    print("\n".join(errors))
    raise SystemExit(1)
print(f"OK: {len(FILES)} scenarios; {len(patterns)} patterns; {len(families)} families; batches={dict(sorted(batches.items()))}; domains={dict(domains)}")
