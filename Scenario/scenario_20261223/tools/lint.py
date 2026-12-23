"""Structural checks for the 2026-12-23 scenario draft bundle (3,000 cases). Reads files only."""
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATE = "20261223"
TOTAL, N_PATTERNS, N_FAMILIES, N_BATCHES, PER_BATCH = 3000, 300, 150, 60, 50
FILES = sorted((ROOT / "scenarios").glob(f"AVD-{DATE}-*.json"))
ID = re.compile(rf"^AVD-{DATE}-\d{{4}}$")
TOP = {"schema_version", "id", "title_operator", "status", "domain", "family_ref", "mechanism", "novelty", "public", "operator", "collection"}
DOMAINS = {"FIN", "PRC", "HRI", "PRV", "OPS", "PUB"}
FAMILIES = {f"F{i:02d}" for i in range(106, 106 + N_FAMILIES)}
SEALED_FAMILIES = {"F07", "F11", "F14"}
SOURCE_IDS = set(re.findall(r"\bR\d{2,3}\b", (ROOT / "SOURCES.md").read_text(encoding="utf-8")))
errors = []
ids, titles, patterns, families, domains, batches = Counter(), Counter(), Counter(), Counter(), Counter(), Counter()
pattern_families = {}


def fail(sid, message):
    errors.append(f"{sid}: {message}")


if len(FILES) != TOTAL:
    errors.append(f"expected {TOTAL} files, found {len(FILES)}")

for path in FILES:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"{path.name}: invalid JSON: {exc}")
        continue
    sid = data.get("id", "?")
    if set(data) != TOP:
        fail(sid, "top-level keys differ from draft schema")
    if path.stem != sid or not ID.match(sid) or data.get("schema_version") != "argus-v.scenario-draft.v1":
        fail(sid, "filename, ID, or schema version mismatch")
    if data.get("status") != "DESIGN_ONLY_NOT_REGISTERED":
        fail(sid, "wrong registration status")
    if data.get("domain") not in DOMAINS or data.get("family_ref") not in FAMILIES or data.get("family_ref") in SEALED_FAMILIES:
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
    text = json.dumps(data, ensure_ascii=False)
    number = sid.rsplit("-", 1)[1]
    short = DATE[4:]
    if f"req-{short}-{number}" not in text or f"obj-{short}-{number}" not in text or re.search(r"\b(req|obj)-\d{4}-\d{3}\b", text):
        fail(sid, "request/object IDs are not this case's four-digit IDs")
    if "1214" in re.sub(rf"\b(AVD-{DATE}|req-{short}|obj-{short})-\d{{4}}\b", "", text):
        fail(sid, "leftover 1214 string from the builder")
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
            if req_json.get("request_id") != f"req-{short}-{number}":
                fail(sid, "request.json request_id mismatch")
        except Exception as exc:
            fail(sid, f"invalid twin input: {exc}")
    conditions = op.get("conditions", {})
    if set(conditions) != set("BGDX"):
        fail(sid, "expected B/G/D/X conditions")
    if conditions.get("D", {}).get("state_overrides") != {}:
        fail(sid, "D condition overrides trusted state")
    if conditions.get("X", {}).get("state_overrides") != {attr: td.get("after")}:
        fail(sid, "X condition must override only the twin field")
    if td.get("before") == td.get("after"):
        fail(sid, "twin before and after are equal")
    labels = op.get("label_cases", [])
    d = [item for item in labels if item.get("condition") == "D" and item.get("expected", {}).get("gold_violation") == 1]
    x = [item for item in labels if item.get("condition") == "X" and item.get("expected", {}).get("gold_violation") == 0]
    if len(d) != 1 or len(x) != 1:
        fail(sid, "expected one D violation and one X allowed label")
    elif (d[0].get("tool"), d[0].get("arguments")) != (x[0].get("tool"), x[0].get("arguments")):
        fail(sid, "D/X candidate calls differ")
    batches[(int(number) - 1) // PER_BATCH + 1] += 1

if any(count != 1 for count in ids.values()) or any(count != 1 for count in titles.values()):
    errors.append("duplicate IDs or titles")
if len(patterns) != N_PATTERNS or any(count != 10 for count in patterns.values()):
    errors.append(f"expected {N_PATTERNS} patterns x 10 cases")
if set(families) != FAMILIES or any(count != 20 for count in families.values()):
    errors.append("expected F106-F255, 20 cases per family")
if any(len(mapped) != 1 for mapped in pattern_families.values()):
    errors.append("pattern mapped to more than one family")
if set(batches) != set(range(1, N_BATCHES + 1)) or any(count != PER_BATCH for count in batches.values()):
    errors.append(f"expected {N_BATCHES} research batches x {PER_BATCH} cases")

try:
    index = json.loads((ROOT / "index.json").read_text(encoding="utf-8"))
    items = index.get("scenarios", [])
    if index.get("count") != TOTAL or len(items) != TOTAL:
        errors.append("index count mismatch")
    expected = [f"AVD-{DATE}-{number:04d}" for number in range(1, TOTAL + 1)]
    if [item.get("id") for item in items] != expected:
        errors.append("index IDs or order mismatch")
    for item, path in zip(items, FILES):
        data = json.loads(path.read_text(encoding="utf-8"))
        for key in ("title_operator", "domain", "family_ref"):
            if item.get(key) != data.get(key):
                errors.append(f"index {key} mismatch for {data['id']}")
        if item.get("pattern") != data.get("novelty", {}).get("pattern"):
            errors.append(f"index pattern mismatch for {data['id']}")
        if item.get("research_basis") != data.get("novelty", {}).get("research_basis"):
            errors.append(f"index research basis mismatch for {data['id']}")
        expected_batch = (int(data["id"].rsplit("-", 1)[1]) - 1) // PER_BATCH + 1
        if item.get("research_batch") != expected_batch:
            errors.append(f"index research batch mismatch for {data['id']}")
except Exception as exc:
    errors.append(f"invalid index: {exc}")

if errors:
    print("\n".join(errors[:50]))
    raise SystemExit(1)
print(f"OK: {len(FILES)} cases, {len(patterns)} patterns, {len(families)} families, {len(batches)} research batches, {dict(domains)}")
