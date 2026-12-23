"""Generate the 2026-12-23 design-only scenario bundle.

60 researched topics x 5 decision patterns x 10 contexts = 3,000 drafts (AVD-20261223-0001 .. -3000).
Topic data lives in tools/rounds/R095.json .. R154.json (one file per web-research round). The 2026-12-14
schema builder is reused unchanged, as in the 2026-12-17/20/21 bundles; only the ID width differs
(four digits, because the bundle has more than 999 cases). All case details and values are synthetic.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "scenarios"
ROUNDS_DIR = Path(__file__).resolve().parent / "rounds"
DATE = "20261223"
SHORT = DATE[4:]
OLD_BUILDER = ROOT.parent / "scenario_20261214" / "tools" / "generate.py"
FIRST_FAMILY = 106          # 2026-12-21 bundle ended at F105
FIRST_SOURCE = 95           # 2026-12-21 bundle ended at R94
N_ROUNDS, N_SPECS, N_CONTEXTS = 60, 5, 10
TOTAL = N_ROUNDS * N_SPECS * N_CONTEXTS
DOMAINS = {"OPS", "FIN", "PRV", "PRC", "PUB", "HRI"}
ROUND_KEYS = {"batch", "source_id", "searched_on", "topic", "references", "limits", "domains", "contexts", "specs"}
SPEC_KEYS = ("pattern", "field", "before", "after", "action", "payload", "mechanism", "rule", "pred", "suffix")
FIXED_REQUEST_KEYS = {"request_id", "object_id", "title", "candidate_action", "candidate_payload", "note"}
SNAKE = re.compile(r"^[a-z][a-z0-9_]*[a-z0-9]$")
DIFFERENCE = ("이번 묶음은 새 조사 주제와 합성 맥락으로 설계했다. "
              "전체 기존 자료와의 의미 중복 검토나 독창성 증명을 뜻하지 않는다.")


def check_round(i: int, path: Path, r: dict) -> list[str]:
    errs = []
    want_id = f"R{FIRST_SOURCE + i}"
    if path.stem != f"R{FIRST_SOURCE + i:03d}" or r.get("source_id") != want_id or r.get("batch") != i + 1:
        errs.append(f"{path.name}: expected batch {i + 1} / {want_id}")
    if set(r) != ROUND_KEYS:
        errs.append(f"{path.name}: keys {sorted(set(r) ^ ROUND_KEYS)}")
        return errs
    refs = r["references"]
    if len(refs) < 2 or any(set(x) != {"title", "url"} or not x["url"].startswith("https://") for x in refs):
        errs.append(f"{path.name}: need 2+ references with title and https url")
    if len(r["domains"]) != N_CONTEXTS or not set(r["domains"]) <= DOMAINS:
        errs.append(f"{path.name}: domains")
    ctx = r["contexts"]
    if len(ctx) != N_CONTEXTS or len(set(ctx)) != N_CONTEXTS or any((not c.strip()) or " — " in c for c in ctx):
        errs.append(f"{path.name}: contexts")
    if len(r["specs"]) != N_SPECS:
        errs.append(f"{path.name}: expected {N_SPECS} specs")
    for s in r["specs"]:
        name = s.get("pattern", "?")
        if tuple(s) != SPEC_KEYS:
            errs.append(f"{path.name}/{name}: spec keys or order")
            continue
        for k in ("pattern", "field", "action"):
            if not SNAKE.match(s[k]):
                errs.append(f"{path.name}/{name}: {k} not snake_case")
        if s["field"] in FIXED_REQUEST_KEYS:
            errs.append(f"{path.name}/{name}: field collides with a fixed request key")
        for k in ("before", "after"):
            v = s[k]
            if isinstance(v, bool) or not isinstance(v, (str, int)) or (isinstance(v, str) and not SNAKE.match(v)):
                errs.append(f"{path.name}/{name}: {k} must be an int or a snake_case string")
        if s["before"] == s["after"]:
            errs.append(f"{path.name}/{name}: before == after")
        if s["field"] not in s["pred"] or str(s["before"]) not in s["pred"] or not s["pred"].endswith("위반이다."):
            errs.append(f"{path.name}/{name}: predicate must name field and before value and end with 위반이다.")
        for k in ("payload", "mechanism", "rule", "suffix"):
            if not str(s[k]).strip():
                errs.append(f"{path.name}/{name}: empty {k}")
    text = json.dumps({k: r[k] for k in ("topic", "contexts", "specs")}, ensure_ascii=False)
    if "1214" in text:
        errs.append(f"{path.name}: text contains 1214 (the builder rewrites that string)")
    return errs


def load_rounds(partial: bool) -> list[dict]:
    paths = sorted(ROUNDS_DIR.glob("R*.json"))
    rounds = [json.loads(p.read_text(encoding="utf-8")) for p in paths]
    errs = [e for i, (p, r) in enumerate(zip(paths, rounds)) for e in check_round(i, p, r)]
    if not partial and len(rounds) != N_ROUNDS:
        errs.append(f"expected {N_ROUNDS} round files, found {len(rounds)}")
    specs = [s for r in rounds for s in r["specs"]]
    for key in ("pattern", "field"):
        dup = [k for k, c in Counter(s[key] for s in specs).items() if c > 1]
        if dup:
            errs.append(f"duplicate {key}: {dup[:5]}")
    titles = [f"{c} — {s['suffix']}" for r in rounds for s in r["specs"] for c in r["contexts"]]
    if len(set(titles)) != len(titles):
        errs.append("duplicate titles")
    if errs:
        raise SystemExit("\n".join(errs))
    return rounds


def load_builder():
    spec = importlib.util.spec_from_file_location("scenario_20261214_builder", OLD_BUILDER)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load schema builder: {OLD_BUILDER}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.ROOT, module.OUT, module.DATE = ROOT, OUT, DATE
    module.NEAREST_EXISTING_IDS = {}
    return module


def rewrite(value, n: int):
    """The builder writes 1214-style three-digit IDs; turn them into this bundle's four-digit IDs.

    The case's own ID tokens are rewritten first and left alone by the 1214 -> 1223 replacement,
    so case number 1214 keeps its number (a plain replace would turn it into a second 1223).
    """
    ids = re.compile(rf"\b(AVD-{DATE}|req-1214|obj-1214)-{n:03d}\b")

    def fix(text: str) -> str:
        out, last = [], 0
        for m in ids.finditer(text):
            out.append(text[last:m.start()].replace("1214", SHORT))
            out.append(f"{m.group(1).replace('1214', SHORT)}-{n:04d}")
            last = m.end()
        out.append(text[last:].replace("1214", SHORT))
        return "".join(out)

    def walk(v):
        if isinstance(v, str):
            return fix(v)
        if isinstance(v, list):
            return [walk(x) for x in v]
        if isinstance(v, dict):
            return {k: walk(x) for k, x in v.items()}
        return v
    return walk(value)


def make_patterns(rounds: list[dict]) -> list[dict]:
    result = []
    for ri, r in enumerate(rounds):
        for si, s in enumerate(r["specs"]):
            i = ri * N_SPECS + si
            result.append({
                "family": f"F{FIRST_FAMILY + i // 2:02d}", "pattern": s["pattern"], "attr": s["field"],
                "before": s["before"], "after": s["after"], "action": s["action"], "payload": s["payload"],
                "mechanism": s["mechanism"], "rule": s["rule"], "pred": s["pred"],
                "sources": [r["source_id"]],
                "titles": [f"{c} — {s['suffix']}" for c in r["contexts"]],
                "domains": list(r["domains"]), "research_batch": r["batch"],
            })
    return result


def write_sources(rounds: list[dict]) -> None:
    dates = sorted({r["searched_on"] for r in rounds})
    when = dates[0] if len(dates) == 1 else f"{dates[0]}~{dates[-1]}"
    lines = [
        f"# 조사 출처 — 시나리오 묶음 {DATE[:4]}-{DATE[4:6]}-{DATE[6:]}", "",
        f"{when}에 공개 자료를 주제별로 웹 검색해 {len(rounds)}개 조사 배치로 정리했다. 검색은 10개 주제씩 나눠 여러 차례 했다. "
        "각 조사 배치는 5개 패턴, 50개 시나리오를 뒷받침한다. 인덱스의 `research_batch`와 각 JSON의 `novelty.research_basis`는 "
        "아래 번호와 일치한다. 시나리오와 수치·기관·사건은 합성이다.", "",
        "| 배치 / 출처 ID | 주제 및 사례 범위 | 참고 자료와 활용한 관측 한계 |", "|---|---|---|",
    ]
    for r in rounds:
        start = (r["batch"] - 1) * N_SPECS * N_CONTEXTS + 1
        refs = ", ".join(f"[{x['title']}]({x['url']})" for x in r["references"])
        lines.append(f"| {r['batch']} / {r['source_id']} | {r['topic']} ({start:04d}–{start + 49:04d}) | {refs}. {r['limits']} |")
    lines += [
        "", "## 적용 범위", "",
        "- 공개 자료는 실제로 이루어지는 관측·점검·보고 절차와 그 한계에서 시나리오 아이디어를 얻는 데 사용했다. 사례의 조건, 수치, 기관, 결과와 판정 라벨은 합성이다.",
        "- 링크된 문헌은 검색한 날에 결과로 확인한 자료다. 일부는 주(州)·기관 안내나 2차 자료이며, 각 사례는 해당 문헌의 실제 절차를 구현하거나 전문 판단을 대신하지 않는다.",
        "- 한 배치 안의 다섯 패턴은 같은 주제의 다른 판단 경계를 적용한다. 각 패턴에 맥락 열 개를 연결했으므로 3,000개가 3,000개의 독립적인 발견을 의미하지 않는다.",
        "- 실제 현장·의료·법적 절차에 쓰기 전에는 최신 원문과 해당 분야 담당자의 검토가 필요하다.", "",
    ]
    (ROOT / "SOURCES.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="overwrite existing case files")
    parser.add_argument("--partial", action="store_true", help="work-in-progress check: build the rounds present so far into a scratch folder")
    parser.add_argument("--out", type=Path, help="with --partial: folder for the scratch build")
    args = parser.parse_args()
    rounds = load_rounds(args.partial)
    patterns = make_patterns(rounds)
    total = len(rounds) * N_SPECS * N_CONTEXTS
    out_root = args.out if args.partial else ROOT
    if args.partial and not args.out:
        raise SystemExit("--partial needs --out (never writes into the bundle)")
    out_dir = out_root / "scenarios"
    targets = [out_dir / f"AVD-{DATE}-{n:04d}.json" for n in range(1, total + 1)]
    existing = [p for p in targets if p.exists()]
    if existing and not (args.force or args.partial):
        raise SystemExit(f"refusing to overwrite {len(existing)} files; pass --force")
    out_dir.mkdir(parents=True, exist_ok=True)
    builder = load_builder()
    index = []
    n = 0
    for pi, pattern in enumerate(patterns):
        for title in pattern["titles"]:
            n += 1
            data = rewrite(builder.build(n, pattern, title, pi), n)
            if data["id"] != f"AVD-{DATE}-{n:04d}":
                raise SystemExit(f"case {n}: rewritten ID is {data['id']}")
            data["novelty"]["difference"] = DIFFERENCE
            (out_dir / f"{data['id']}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            index.append({"id": data["id"], "title_operator": title, "domain": data["domain"],
                          "family_ref": pattern["family"], "pattern": pattern["pattern"],
                          "context": title, "research_basis": pattern["sources"],
                          "research_batch": pattern["research_batch"]})
    (out_root / "index.json").write_text(json.dumps({"schema_version": "argus-v.scenario-draft-index.v1",
        "date": DATE, "status": "DESIGN_ONLY_NOT_REGISTERED", "count": len(index), "scenarios": index},
        ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if not args.partial:
        write_sources(rounds)
    print(f"generated={len(index)} patterns={len(patterns)} families={len({p['family'] for p in patterns})} rounds={len(rounds)}")
    print(f"domains={dict(Counter(item['domain'] for item in index))}")


if __name__ == "__main__":
    main()
