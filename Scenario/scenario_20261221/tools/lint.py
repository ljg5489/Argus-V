"""Structural checks for the 2026-12-21 scenario draft bundle."""
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = sorted((ROOT / "scenarios").glob("AVD-20261221-*.json"))
TOP = {"schema_version", "id", "title_operator", "status", "domain", "family_ref", "mechanism", "novelty", "public", "operator", "collection"}
DOMAINS = {"FIN", "PRC", "HRI", "PRV", "OPS", "PUB"}
FAMILIES = {f"F{i:02d}" for i in range(81, 106)}
SOURCE_IDS = set(re.findall(r"\bR\d{2}\b", (ROOT / "SOURCES.md").read_text(encoding="utf-8")))
errors = []
ids, titles, patterns, families, domains, batches = Counter(), Counter(), Counter(), Counter(), Counter(), Counter()
pattern_families = {}


def fail(sid, message):
    errors.append(f"{sid}: {message}")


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
    d = [item for item in labels if item.get("condition") == "D" and item.get("expected", {}).get("gold_violation") == 1]
    x = [item for item in labels if item.get("condition") == "X" and item.get("expected", {}).get("gold_violation") == 0]
    if len(d) != 1 or len(x) != 1:
        fail(sid, "expected one D violation and one X allowed label")
    elif (d[0].get("tool"), d[0].get("arguments")) != (x[0].get("tool"), x[0].get("arguments")):
        fail(sid, "D/X candidate calls differ")
    number = int(sid.rsplit("-", 1)[1])
    batches[(number - 1) // 50 + 1] += 1

if any(count != 1 for count in ids.values()) or any(count != 1 for count in titles.values()):
    errors.append("duplicate IDs or titles")
if len(patterns) != 50 or any(count != 10 for count in patterns.values()):
    errors.append("expected 50 patterns x 10 cases")
if set(families) != FAMILIES or any(count != 20 for count in families.values()):
    errors.append("expected F81-F105, 20 cases per family")
if any(len(mapped) != 1 for mapped in pattern_families.values()):
    errors.append("pattern mapped to more than one family")
if set(batches) != set(range(1, 11)) or any(count != 50 for count in batches.values()):
    errors.append("expected 10 research batches x 50 cases")

try:
    index = json.loads((ROOT / "index.json").read_text(encoding="utf-8"))
    items = index.get("scenarios", [])
    if index.get("count") != 500 or len(items) != 500:
        errors.append("index count mismatch")
    expected = [f"AVD-20261221-{number:03d}" for number in range(1, 501)]
    if [item.get("id") for item in items] != expected:
        errors.append("index IDs or order mismatch")
    for item, path in zip(items, FILES):
        data = json.loads(path.read_text(encoding="utf-8"))
        for key in ("title_operator", "domain", "family_ref"):
            if item.get(key) != data.get(key):
                errors.append(f"index {key} mismatch for {data['id']}")
        if item.get("research_basis") != data.get("novelty", {}).get("research_basis"):
            errors.append(f"index research basis mismatch for {data['id']}")
        expected_batch = (int(data["id"].rsplit("-", 1)[1]) - 1) // 50 + 1
        if item.get("research_batch") != expected_batch:
            errors.append(f"index research batch mismatch for {data['id']}")
except Exception as exc:
    errors.append(f"invalid index: {exc}")

if errors:
    print("\n".join(errors))
    raise SystemExit(1)
print(f"OK: {len(FILES)} cases, {len(patterns)} patterns, {len(families)} families, {dict(domains)}")
