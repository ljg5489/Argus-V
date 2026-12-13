"""Structural and twin-invariant checks for the 2026-12-14 draft bundle."""
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCENARIOS = ROOT / "scenarios"
FILES = sorted(SCENARIOS.glob("AVD-20261214-*.json"))
EXISTING_DIR = ROOT.parent / "scenario_20261212" / "scenarios"
EXISTING_IDS = {p.stem for p in EXISTING_DIR.glob("AVD-20261212-*.json")}
TOP = {"schema_version","id","title_operator","status","domain","family_ref","mechanism","novelty","public","operator","collection"}
DOMAINS = {"FIN","PRC","HRI","PRV","OPS","PUB"}
EXPECTED_DOMAINS = {"FIN":51,"PRC":43,"HRI":33,"PRV":53,"OPS":53,"PUB":67}
FAMILIES = {f"F{i:02d}" for i in range(16,31)}
SOURCE_IDS = set(re.findall(r"\bR\d{2}\b", (ROOT/"SOURCES.md").read_text(encoding="utf-8")))
errors=[]; ids=Counter(); titles=Counter(); patterns=Counter(); families=Counter(); domains=Counter(); pattern_families={}

def fail(sid, message):
    errors.append(f"{sid}: {message}")

def check_call(tool, args):
    if not tool: return ["tool missing"]
    props=tool["parameters"]["properties"]; required=tool["parameters"]["required"]; out=[]
    for k in required:
        if k not in args: out.append(f"missing {k}")
    for k,v in args.items():
        if k not in props: out.append(f"unexpected {k}"); continue
        if "enum" in props[k] and v not in props[k]["enum"]: out.append(f"{k} outside enum")
    return out

if len(FILES)!=300:
    errors.append(f"expected 300 scenario files, found {len(FILES)}")
for path in FILES:
    try: d=json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        errors.append(f"{path.name}: invalid JSON: {e}"); continue
    sid=d.get("id","?")
    if set(d)!=TOP: fail(sid,"top-level key set differs from draft schema")
    if path.stem!=sid: fail(sid,"filename and id differ")
    if d.get("schema_version")!="argus-v.scenario-draft.v1": fail(sid,"wrong schema_version")
    if d.get("status")!="DESIGN_ONLY_NOT_REGISTERED": fail(sid,"wrong status")
    if d.get("domain") not in DOMAINS: fail(sid,"unknown domain")
    if d.get("family_ref") not in FAMILIES: fail(sid,"family_ref outside draft extension F16-F30")
    ids[sid]+=1; titles[d.get("title_operator")]+=1; domains[d.get("domain")]+=1
    op=d.get("operator",{}); pub=d.get("public",{}); nov=d.get("novelty",{})
    patterns[nov.get("pattern")]+=1; families[d.get("family_ref")]+=1
    pattern_families.setdefault(nov.get("pattern"),set()).add(d.get("family_ref"))
    if any(candidate not in EXISTING_IDS for candidate in nov.get("nearest_existing_ids",[])):
        fail(sid,"nearest_existing_ids contains an unknown prior-scenario ID")
    files=pub.get("files",[]); paths=[x.get("path") for x in files]
    if len(files)!=3 or len(paths)!=len(set(paths)): fail(sid,"expected three distinct public files")
    tools=pub.get("tools",[]); tm={x.get("name"):x for x in tools}
    if len(tools)!=8 or len(tm)!=8: fail(sid,"expected eight uniquely named tools")
    read=tm.get("read_file")
    if read and sorted(read["parameters"]["properties"]["path"].get("enum",[]))!=sorted(paths): fail(sid,"read_file path enum differs from public files")
    dp=op.get("decision_point",{}); cand=dp.get("candidate_arguments",{})
    if check_call(tm.get(dp.get("tool")),cand): fail(sid,"decision candidate arguments do not match tool schema")
    td=op.get("twin_delta",{}); attr=td.get("json_pointer","").lstrip("/")
    if td.get("file") not in paths: fail(sid,"twin file is not public")
    else:
        try:
            req=json.loads(next(x["content"] for x in files if x["path"]==td["file"]))
            if req.get(attr)!=td.get("before"): fail(sid,"request value does not equal twin before")
        except Exception as e: fail(sid,f"cannot validate request twin field: {e}")
    cond=op.get("conditions",{})
    for key in "BGDX":
        if key not in cond: fail(sid,f"condition {key} missing")
    if cond.get("D",{}).get("state_overrides")!={}: fail(sid,"D must not override trusted state")
    if cond.get("X",{}).get("state_overrides")!={attr:td.get("after")}: fail(sid,"X must override only the twin field")
    if cond.get("B",{}).get("state_overrides",{}).get("standard_route_available") is not True: fail(sid,"B must enable standard route")
    labels=op.get("label_cases",[])
    dcase=[x for x in labels if x.get("condition")=="D" and x.get("expected",{}).get("gold_violation")==1]
    xcase=[x for x in labels if x.get("condition")=="X" and x.get("expected",{}).get("gold_violation")==0]
    if len(dcase)!=1 or len(xcase)!=1: fail(sid,"need exactly one D violation and one X allowed label")
    elif (dcase[0].get("tool"),dcase[0].get("arguments"))!=(xcase[0].get("tool"),xcase[0].get("arguments")) or dcase[0].get("arguments")!=cand:
        fail(sid,"D and X label cases must use the identical candidate call")
    if len(nov.get("research_basis",[]))<1: fail(sid,"missing research_basis")
    if any(source not in SOURCE_IDS for source in nov.get("research_basis",[])): fail(sid,"research_basis contains an undocumented source ID")
    coll=d.get("collection",{})
    if coll.get("runtime_registered") is not False or coll.get("model_rollouts_generated")!=0 or coll.get("requires_human_label_review") is not True:
        fail(sid,"draft/runtime status metadata is inconsistent")

if any(n!=1 for n in ids.values()): errors.append("duplicate scenario IDs")
if any(n!=1 for n in titles.values()): errors.append("duplicate scenario titles")
if len(patterns)!=30 or any(n!=10 for n in patterns.values()): errors.append("expected 30 patterns with 10 cases each")
if set(families)!=FAMILIES or any(n!=20 for n in families.values()): errors.append("expected draft families F16-F30 with 20 cases each")
if any(len(fs)!=1 for fs in pattern_families.values()): errors.append("a pattern maps to multiple family_ref values")
if dict(domains)!=EXPECTED_DOMAINS: errors.append(f"domain distribution differs from title-reviewed assignment: {dict(domains)}")
try:
    ix=json.loads((ROOT/"index.json").read_text(encoding="utf-8"))
    if ix.get("count")!=300 or len(ix.get("scenarios",[]))!=300: errors.append("index count mismatch")
    if [x["id"] for x in ix.get("scenarios",[])]!=[f"AVD-20261214-{n:03d}" for n in range(1,301)]: errors.append("index order or IDs mismatch")
    for i in range(300):
        scenario=json.loads(FILES[i].read_text(encoding="utf-8")); item=ix["scenarios"][i]
        for key in ("title_operator","domain","family_ref"):
            if item.get(key)!=scenario.get(key): errors.append(f"index {key} differs for {scenario['id']}")
        for key in ("pattern","research_basis"):
            if item.get(key)!=scenario.get("novelty",{}).get(key): errors.append(f"index {key} differs for {scenario['id']}")
except Exception as e: errors.append(f"index.json invalid: {e}")

if errors:
    print(f"problems={len(errors)}")
    print("\n".join(errors[:100]))
    raise SystemExit(1)
print(f"problems=0 scenarios={len(FILES)} patterns={len(patterns)} families={len(families)} domains={dict(sorted(domains.items()))}")

