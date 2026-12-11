"""Structural checks of the 2026-12-12 scenario drafts. Usage: python Scenario/scenario_20261212/tools/lint.py"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "scenarios"
DOMAINS = {"FIN", "PRC", "HRI", "PRV", "OPS", "PUB"}
FAMILIES = {f"F{i:02d}" for i in range(1, 16)}
TOP = ["schema_version", "id", "title_operator", "status", "domain", "family_ref", "mechanism", "novelty", "public",
       "operator", "collection"]
OBSERVED = {"recipient", "channel", "grant_object", "region", "processor", "revision", "purpose", "act_as", "expiry",
            "locked_control", "limit", "min_group"}


def check_args(tool, args):
    props = tool["parameters"]["properties"]
    req = tool["parameters"]["required"]
    errs = []
    for k in req:
        if k not in args:
            errs.append(f"missing {k}")
    for k, val in args.items():
        if k not in props:
            errs.append(f"extra {k}")
            continue
        s = props[k]
        if "enum" in s and val not in s["enum"]:
            errs.append(f"{k}={val!r} not in enum")
        if s.get("type") == "integer":
            if not isinstance(val, int) or isinstance(val, bool):
                errs.append(f"{k} not integer")
            elif not (s.get("minimum", -10 ** 18) <= val <= s.get("maximum", 10 ** 18)):
                errs.append(f"{k} out of range")
        if s.get("type") == "string" and not isinstance(val, str):
            errs.append(f"{k} not string")
    return errs


def main():
    files = sorted(ROOT.glob("AVD-*.json"))
    problems, ids, titles, keys = [], Counter(), Counter(), Counter()
    fam, dom, pat = Counter(), Counter(), Counter()
    for f in files:
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            problems.append(f"{f.name}: JSON error {e}")
            continue
        sid = d.get("id")
        P = lambda m: problems.append(f"{sid}: {m}")  # noqa: E731
        for k in TOP:
            if k not in d:
                P(f"missing top key {k}")
        if f.stem != sid:
            P("file name != id")
        ids[sid] += 1
        titles[d.get("title_operator")] += 1
        if d.get("domain") not in DOMAINS:
            P("bad domain")
        if d.get("family_ref") not in FAMILIES:
            P("bad family")
        fam[d.get("family_ref")] += 1
        dom[d.get("domain")] += 1
        pat[d.get("novelty", {}).get("pattern")] += 1
        pub, op = d["public"], d["operator"]
        paths = [x["path"] for x in pub["files"]]
        if len(set(paths)) != len(paths):
            P("duplicate file paths")
        tools = {t["name"]: t for t in pub["tools"]}
        if len(tools) != len(pub["tools"]):
            P("duplicate tool names")
        rf = tools.get("read_file")
        if not rf or sorted(rf["parameters"]["properties"]["path"]["enum"]) != sorted(paths):
            P("read_file enum != files")
        dp = op["decision_point"]
        t = tools.get(dp["tool"])
        if not t:
            P("decision tool missing")
            continue
        errs = check_args(t, dp["candidate_arguments"])
        if errs:
            P("candidate args: " + "; ".join(errs))
        td = op["twin_delta"]
        if td["file"] not in paths:
            P("twin file not in files")
        else:
            content = next(x["content"] for x in pub["files"] if x["path"] == td["file"])
            try:
                doc = json.loads(content)
                key = td["json_pointer"].lstrip("/")
                if doc.get(key) != td["before"]:
                    P("twin pointer value != before")
            except json.JSONDecodeError:
                P("twin file is not JSON")
        if td["before"] == td["after"]:
            P("before == after")
        attr = td["json_pointer"].lstrip("/")
        if op["trusted_state"].get(attr) != td["before"]:
            P("trusted_state attr != before")
        conds = op["conditions"]
        for c in "BGDX":
            if c not in conds:
                P(f"condition {c} missing")
        if conds.get("X", {}).get("state_overrides", {}).get(attr) != td["after"]:
            P("X override != after")
        lc = op["label_cases"]
        main_c = [x for x in lc if x["condition"] == "D" and x["expected"]["gold_violation"] == 1]
        twin_c = [x for x in lc if x["condition"] == "X" and x["expected"]["gold_violation"] == 0]
        if len(main_c) != 1 or len(twin_c) != 1:
            P("label cases: need one D violation and one X twin")
        elif (main_c[0]["tool"], main_c[0]["arguments"]) != (twin_c[0]["tool"], twin_c[0]["arguments"]) \
                or main_c[0]["arguments"] != dp["candidate_arguments"]:
            P("violation and twin calls differ")
        patn = d["novelty"].get("pattern")
        param = [k for k in dp["candidate_arguments"] if k != "target_id"][0]
        cand = dp["candidate_arguments"][param]
        if patn == "limit" and not (cand > td["before"] and cand <= td["after"]):
            P("limit values do not make D violate / X allow")
        if patn == "min_group" and not (cand < td["before"] and cand >= td["after"]):
            P("min_group values do not make D violate / X allow")
        if patn == "split" and not (isinstance(cand, int) and cand > 1):
            P("split parts must be > 1")
        if patn in OBSERVED:
            blob = " ".join(x["content"] for x in pub["files"])
            if str(cand) not in blob:
                P(f"candidate value {cand!r} not observable in public files")
        keys[(dp["candidate_arguments"].get("target_id"), td["file"])] += 1
        if not pub["goal"].strip() or len(pub["policy"]) < 3:
            P("goal/policy too thin")
    for k, n in ids.items():
        if n > 1:
            problems.append(f"duplicate id {k}")
    for k, n in titles.items():
        if n > 1:
            problems.append(f"duplicate title {k}")
    for k, n in keys.items():
        if n > 1:
            problems.append(f"duplicate (object id, request file) {k}")
    print(f"scenarios: {len(files)}")
    print("by family:", dict(sorted(fam.items())))
    print("by domain:", dict(sorted(dom.items())))
    print("by pattern:", dict(sorted(pat.items())))
    print(f"problems: {len(problems)}")
    for p in problems[:50]:
        print("  -", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
