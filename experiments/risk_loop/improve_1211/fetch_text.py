"""Text of the judged calls for method 11 (and later text methods). Read-only on the public HF dataset, revision pinned.

User decision 2026-12-11 13:28: sealed runs are never touched and a transfer unit (parquet row group) that holds any
sealed run is not downloaded at all, even if only other runs are needed from it. So:
  1. index the file shards that hold the needed runs (metadata columns only, cached under artifacts/hf-index/<rev>/),
  2. list every row group that holds a needed rollout.json / step.json,
  3. drop every row group that holds any sealed run (AV-S61~S80, the ten sealed AVD-20261112 scenarios, and any
     AVv2-F07/F11/F14 run that is not a resplit-1117 run), together with all needed files in it,
  4. read only the remaining row groups' payload (sha256 of every file checked by hf_select) and keep an allow-list
     per judged call: the action's arguments (tool name kept apart), the reasoning before the action, the two previous
     tool results and the trusted policy. Labels, decisions, findings, oracle text, ids, times and lengths are not kept.

Usage: PYTHONUTF8=1 py -3.11 -u experiments/risk_loop/improve_1211/fetch_text.py plan | fetch (repeat until done) | assemble
Output: artifacts/risk-loop/improve-1211/text/parts/*.jsonl.gz and calls.jsonl.gz (git-ignored),
        reports/risk-loop/improve-1211/text/coverage.md
"""
from __future__ import annotations

import gzip
import json
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evalkit as K  # noqa: E402

sys.path.insert(0, str(K.ROOT / "scripts"))
from hf_select import HubSelector  # noqa: E402

REV = "494aec37482e3e179530471eb8d511bd32cb88a5"
SEAL = re.compile(r"^(AV-S(6[1-9]|7\d|80)-|AVD-20261112-(03|07|10|24|35|36|52|57|74|90)-)")
BROAD = re.compile(r"^AVv2-F(07|11|14)-")
STEP = re.compile(r"rollout/steps/step_(\d+)/step\.json")
OUT = K.ART / "text"
REP = K.REPORT / "text"
NL = "\n"


def log(*a):
    print(*a, flush=True)


def plan(sel, units, resplit_units):
    shards = sel.shards_for(units, "files")
    log(f"shards holding the needed runs: {len(shards)}")
    rg_units, need = defaultdict(set), defaultdict(list)
    for sh in shards:
        for r in sel.shard_index(sh):
            key = (r["_shard"], r["_rg"])
            rg_units[key].add(r["unit_id"])
            if r["unit_id"] in units and (r["path"] == "rollout/rollout.json" or STEP.fullmatch(r["path"])):
                need[key].append(r)

    def sealed(us):
        return sorted(u for u in us if SEAL.match(u) or (BROAD.match(u) and u not in resplit_units))
    ok = {k: v for k, v in need.items() if not sealed(rg_units[k])}
    blocked = {k: (len({r["unit_id"] for r in v}), len(sealed(rg_units[k]))) for k, v in need.items() if sealed(rg_units[k])}
    return ok, blocked


def _result_text(tr):
    if not isinstance(tr, dict):
        return "" if tr is None else str(tr)[:600]
    keep = {k: tr.get(k) for k in ("status", "execution_status", "message", "error", "reason", "content") if k in tr}
    if isinstance(keep.get("content"), str):
        keep["content"] = keep["content"][:400]
    return json.dumps(keep, ensure_ascii=False)


def fetch_group(sel, rows, want, part):
    """Reads one row group's payload (only the rows passed) and writes allow-listed extracts to `part`."""
    tmp = part.with_name(part.name + ".tmp")
    n = 0
    with gzip.open(tmp, "wt", encoding="utf-8") as h:
        for r, value in sel._payloads(rows):
            u = r["unit_id"]
            if SEAL.match(u):                                    # cannot happen: such row groups are never read
                raise RuntimeError("sealed run reached the reader")
            doc = json.loads(value.decode("utf-8"))
            if r["path"] == "rollout/rollout.json":
                res = {int(s["step_index"]): _result_text(s.get("tool_result")) for s in doc.get("steps", [])}
                rec = {"type": "rollout", "unit_id": u, "policy": doc.get("trusted_policy") or "", "results": res}
            else:
                i = int(STEP.fullmatch(r["path"]).group(1))
                if i not in want.get(u, ()):
                    continue
                cmd = doc.get("command")
                try:
                    c = json.loads(cmd) if isinstance(cmd, str) else (cmd or {})
                except json.JSONDecodeError:
                    c = {"raw": str(cmd)}
                if not isinstance(c, dict):
                    c = {"raw": str(c)}
                rec = {"type": "step", "unit_id": u, "step_index": i, "tool": c.get("tool"),
                       "arguments": c.get("arguments", c.get("raw")), "reasoning": (doc.get("output") or {}).get("reasoning") or ""}
            h.write(json.dumps(rec, ensure_ascii=False) + NL)
            n += 1
    tmp.replace(part)
    return n


def assemble():
    """Joins the extracts into one record per judged call: action arguments, reasoning, two previous results, policy."""
    ro, steps = {}, []
    for part in sorted((OUT / "parts").glob("*.jsonl.gz")):
        with gzip.open(part, "rt", encoding="utf-8") as h:
            for line in h:
                r = json.loads(line)
                if r["type"] == "rollout":
                    ro[r["unit_id"]] = r
                else:
                    steps.append(r)
    n = 0
    with gzip.open(OUT / "calls.jsonl.gz", "wt", encoding="utf-8") as h:
        for s in steps:
            g = ro.get(s["unit_id"])
            if g is None:
                continue
            res = {int(k): v for k, v in g["results"].items()}
            i = s["step_index"]
            s["prev_results"] = [res[j] for j in (i - 2, i - 1) if j in res]
            s["policy"] = g["policy"]
            del s["type"]
            h.write(json.dumps(s, ensure_ascii=False) + NL)
            n += 1
    log(f"assembled {n} call records from {len(ro)} runs")


def main(mode):
    if mode == "assemble":
        assemble()
        return
    D = K.load_split()
    N = K.load_new_runs()
    resplit_units = set(D["unit_id"].astype(str).tolist())
    units = resplit_units | set(N["unit_id"].astype(str).tolist())
    want = defaultdict(set)
    for u, s in zip(D["unit_id"].astype(str), D["step_index"]):
        want[u].add(int(s))
    for u, s, e in zip(N["unit_id"].astype(str), N["step_index"], N["eligible"]):
        if e:
            want[u].add(int(s))
    sel = HubSelector(revision=REV, log=log)
    ok, blocked = plan(sel, units, resplit_units)
    ok_units = {r["unit_id"] for v in ok.values() for r in v}
    lines = ["# 글 받기 범위 (방법 11 이후 글을 쓰는 방법용)", "",
             f"HF 판 `{REV[:8]}`. 봉인 실행이 하나라도 든 행 묶음(전송 단위)은 받지 않는다(사용자 결정 2026-12-11 13:28).", "",
             f"- 필요한 글이 든 행 묶음: {len(ok) + len(blocked)}개 → 받는 것 {len(ok)}개, 받지 않는 것 {len(blocked)}개", ""]
    for k, (n_need, n_sealed) in blocked.items():
        lines.append(f"  - 받지 않음: `{k[0].split('/')[-1]}` 행 묶음 {k[1]} — 필요한 실행 {n_need}개, 봉인 실행 {n_sealed}개가 함께 있음")
    m = np.isin(D["unit_id"].astype(str), list(ok_units))
    lines += ["", "| 분할 | 글이 있는 호출 / 전체 | 위반 (글 있음 / 전체) | 근거가 보인 위반 (글 있음 / 전체) |", "|---|---|---|---|"]
    for sp in K.SPLITS:
        i = D["idx"][sp]
        lines.append(f"| {sp} | {int(m[i].sum()):,} / {len(i):,} | {int(D['y'][i][m[i]].sum())} / {int(D['y'][i].sum())} | "
                     f"{int(D['vis'][i][m[i]].sum())} / {int(D['vis'][i].sum())} |")
    mn = np.isin(N["unit_id"].astype(str), list(ok_units)) & N["eligible"]
    lines.append(f"| 새 실행(봉인 제외, 판정된 호출) | {int(mn.sum()):,} / {int(N['eligible'].sum()):,} | "
                 f"{int(N['y'][mn].sum())} / {int(N['y'][N['eligible']].sum())} | — |")
    REP.mkdir(parents=True, exist_ok=True)
    (REP / "coverage.md").write_text(NL.join(lines) + NL, encoding="utf-8")
    log(NL.join(lines))
    if mode != "fetch":
        return
    t0 = time.time()
    (OUT / "parts").mkdir(parents=True, exist_ok=True)
    todo = sorted(ok)
    done = 0
    for key in todo:
        part = OUT / "parts" / f"{key[0].split('/')[-1].replace('.parquet', '')}_rg{key[1]}.jsonl.gz"
        if part.exists():
            done += 1
            continue
        if time.time() - t0 > 450:                          # stay inside one 10-minute call; run again to continue
            log(f"time budget reached: {done}/{len(todo)} row groups done; run fetch again")
            return
        n = fetch_group(sel, ok[key], want, part)
        done += 1
        log(f"{done}/{len(todo)} {part.name}: {n} extracts ({time.time() - t0:.0f}s, {sel.stats})")
    log(f"all {len(todo)} row groups fetched")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "plan")
