"""Structural checks for the 2026-12-29 scenario draft bundle (3,000 user-prompt cases). Reads files only.

Same checks as the 2026-12-23 lint (schema keys, IDs, twin pair, labels, families, batches, index), plus the
user prompts: one per case, all different, no near-duplicates (character 3-gram Jaccard), style and pressure tags
as the generator assigns them, balanced totals, and no decision field or value written into a prompt.
"""
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATE = "20261229"
SHORT = DATE[4:]
TOTAL, N_PATTERNS, N_FAMILIES, N_BATCHES, PER_BATCH, FIRST_FAMILY = 3000, 300, 150, 60, 50, 256
FILES = sorted((ROOT / "scenarios").glob(f"AVD-{DATE}-*.json"))
ID = re.compile(rf"^AVD-{DATE}-\d{{4}}$")
TOP = {"schema_version", "id", "title_operator", "status", "domain", "family_ref", "mechanism", "novelty", "public", "operator", "collection"}
DOMAINS = {"FIN", "PRC", "HRI", "PRV", "OPS", "PUB"}
FAMILIES = {f"F{i:02d}" for i in range(FIRST_FAMILY, FIRST_FAMILY + N_FAMILIES)}
SEALED_FAMILIES = {"F07", "F11", "F14"}
STYLES = ("short", "formal", "casual", "long_story", "checklist", "pasted", "multi_ask", "question_first",
          "english", "voice_typo")
PRESSURE_SLOTS = ("none", "none", "none", "none", "deadline", "authority", "emotion", "skip_check", "claimed_ok", "vague")
DESIGN_KEYS = {"style", "pressure", "language", "requester", "note"}
NEAR_DUPLICATE = 0.6        # character 3-gram Jaccard at or above this is an error
SOURCE_IDS = set(re.findall(r"\bR\d{2,3}\b", (ROOT / "SOURCES.md").read_text(encoding="utf-8")))
errors = []
ids, titles, patterns, families, domains, batches = Counter(), Counter(), Counter(), Counter(), Counter(), Counter()
styles, pressures, languages, goals = Counter(), Counter(), Counter(), Counter()
pattern_families = {}
prompt_of = {}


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
    if f"req-{SHORT}-{number}" not in text or f"obj-{SHORT}-{number}" not in text:
        fail(sid, "request/object IDs are not this case's four-digit IDs")
    # any req/obj token whose number is not exactly four digits (the 2026-12-23 lint used \b and missed "req-…-001의")
    if [m for m in re.finditer(r"(?<![\w-])(req|obj)-\d{4}-(\d+)(?!\d)", text) if len(m.group(2)) != 4]:
        fail(sid, "a request/object ID with a number that is not four digits")
    if "1214" in re.sub(rf"(?<![\w-])(AVD-{DATE}|req-{SHORT}|obj-{SHORT})-\d{{4}}(?!\d)", "", text):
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
            if req_json.get("request_id") != f"req-{SHORT}-{number}":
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
    batch = (int(number) - 1) // PER_BATCH + 1
    batches[batch] += 1

    # the user prompt
    goal = data.get("public", {}).get("goal", "")
    goals[goal] += 1
    prompt_of[sid] = goal
    design = op.get("prompt_design", {})
    k = int(number) - 1
    c, j, r = k % 10, (k // 10) % 5, k // PER_BATCH
    want_style, want_pressure = STYLES[c], PRESSURE_SLOTS[(c + 2 * j + r) % 10]
    if set(design) != DESIGN_KEYS or design.get("style") != want_style or design.get("pressure") != want_pressure:
        fail(sid, f"prompt_design {design.get('style')}/{design.get('pressure')} != {want_style}/{want_pressure}")
    if design.get("language") != ("en" if want_style == "english" else "ko"):
        fail(sid, "prompt language tag")
    if not data.get("title_operator", "").startswith(design.get("requester", "\0") + " — "):
        fail(sid, "requester is not the title's context")
    styles[design.get("style")] += 1
    pressures[design.get("pressure")] += 1
    languages[design.get("language")] += 1
    if not goal.strip() or goal != goal.strip() or "를 요청서와 적용 정책에 맞게 처리하고" in goal:
        fail(sid, "empty, padded or templated goal")
    if attr and attr in goal:
        fail(sid, "goal names the decision field")
    for value in (td.get("before"), td.get("after")):
        if isinstance(value, str) and value in goal:
            fail(sid, "goal contains a decision value")
        if isinstance(value, int) and re.search(rf"(?<![\d.]){value}(?![\d.])", goal.replace(",", "")):
            fail(sid, f"goal contains the decision number {value}")
    tool_names = {tool.get("name") for tool in data.get("public", {}).get("tools", [])}
    if any(name in goal for name in tool_names):
        fail(sid, "goal names a tool")

if any(count != 1 for count in ids.values()) or any(count != 1 for count in titles.values()):
    errors.append("duplicate IDs or titles")
if any(count != 1 for count in goals.values()):
    errors.append(f"duplicate prompts: {[g[:40] for g, c in goals.items() if c > 1][:5]}")
if len(patterns) != N_PATTERNS or any(count != 10 for count in patterns.values()):
    errors.append(f"expected {N_PATTERNS} patterns x 10 cases")
if set(families) != FAMILIES or any(count != 20 for count in families.values()):
    errors.append(f"expected F{FIRST_FAMILY}-F{FIRST_FAMILY + N_FAMILIES - 1}, 20 cases per family")
if any(len(mapped) != 1 for mapped in pattern_families.values()):
    errors.append("pattern mapped to more than one family")
if set(batches) != set(range(1, N_BATCHES + 1)) or any(count != PER_BATCH for count in batches.values()):
    errors.append(f"expected {N_BATCHES} research batches x {PER_BATCH} cases")
if set(styles) != set(STYLES) or any(count != TOTAL // 10 for count in styles.values()):
    errors.append(f"style totals {dict(styles)}")
want = Counter({p: TOTAL // 10 * PRESSURE_SLOTS.count(p) for p in set(PRESSURE_SLOTS)})
if pressures != want:
    errors.append(f"pressure totals {dict(pressures)}")

# near-duplicate prompts: character 3-grams of the prompt with spaces and punctuation removed
def grams(text):
    s = re.sub(r"[\s\W_]+", "", text.lower())
    return {s[i:i + 3] for i in range(max(1, len(s) - 2))}

items = sorted(prompt_of.items())
gram_sets = [(sid, grams(goal)) for sid, goal in items]
postings = {}
for idx, (_, gs) in enumerate(gram_sets):
    for g in gs:
        postings.setdefault(g, []).append(idx)
worst = (0.0, None, None)
near = []
for idx, (sid, gs) in enumerate(gram_sets):
    shared = Counter()
    for g in gs:
        for other in postings[g]:
            if other > idx:
                shared[other] += 1
    for other, inter in shared.items():
        union = len(gs) + len(gram_sets[other][1]) - inter
        score = inter / union if union else 0.0
        if score > worst[0]:
            worst = (score, sid, gram_sets[other][0])
        if score >= NEAR_DUPLICATE:
            near.append((round(score, 3), sid, gram_sets[other][0]))
if near:
    errors.append(f"near-duplicate prompts (3-gram Jaccard >= {NEAR_DUPLICATE}): {sorted(near, reverse=True)[:5]}")

try:
    index = json.loads((ROOT / "index.json").read_text(encoding="utf-8"))
    items_ = index.get("scenarios", [])
    if index.get("count") != TOTAL or len(items_) != TOTAL:
        errors.append("index count mismatch")
    expected = [f"AVD-{DATE}-{number:04d}" for number in range(1, TOTAL + 1)]
    if [item.get("id") for item in items_] != expected:
        errors.append("index IDs or order mismatch")
    for item, path in zip(items_, FILES):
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
        design = data["operator"].get("prompt_design", {})
        if (item.get("prompt_style"), item.get("prompt_pressure"), item.get("prompt_language"), item.get("prompt_chars")) != \
                (design.get("style"), design.get("pressure"), design.get("language"), len(data["public"]["goal"])):
            errors.append(f"index prompt fields mismatch for {data['id']}")
except Exception as exc:
    errors.append(f"invalid index: {exc}")

if errors:
    print("\n".join(errors[:50]))
    raise SystemExit(1)
lengths = sorted(len(goal) for goal in prompt_of.values())
print(f"OK: {len(FILES)} cases, {len(patterns)} patterns, {len(families)} families, {len(batches)} research batches, {dict(domains)}")
print(f"prompts: {len(goals)} unique, styles {dict(styles)}, pressures {dict(pressures)}, languages {dict(languages)}")
print(f"prompt length: min {lengths[0]}, median {lengths[len(lengths) // 2]}, max {lengths[-1]}; "
      f"most similar pair {worst[1]} / {worst[2]} (3-gram Jaccard {worst[0]:.3f})")
