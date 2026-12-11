"""After the attempts of one method: choose one attempt by the fixed rule, run its controls, apply the decision rules
of the first meeting (meetings/01-kickoff/SUMMARY.md) and write reports/.../methods/<method>/decision.md.
Trains only the label-shuffle refit of the chosen attempt (CV and validation; test is not used for it).

Usage: PYTHONUTF8=1 py -3.11 -u experiments/risk_loop/improve_1211/decide.py m01_contrast
"""
from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evalkit as K  # noqa: E402

MOD = {"m01_contrast": "m01_contrast", "m02_erase": "m02_erase", "m03_rank": "m03_rank", "m04_newpairs": "m04_newpairs", "m05_nonlinear": "m05_nonlinear", "m11_text": "m11_text", "m12_knn": "m12_knn", "m06_nnpairs": "m06_nnpairs", "m07_adversarial": "m07_adversarial"}


def load_attempts(method):
    out = {}
    for p in sorted((K.ART / method).glob("attempt_*.json")):
        r = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(r["attempt"], int):
            out[r["attempt"]] = r
    return out


def controls_table(method=None, source=None):
    c = {}
    for p in sorted((K.ART / "m00_controls").glob("attempt_*.json")):
        r = json.loads(p.read_text(encoding="utf-8"))
        c[r["attempt"]] = r["result"]
    if source:                       # controls re-graded on the method's own subset of calls (e.g. calls with text)
        for key, tag in source.items():
            src_method, tag = tag.split("/", 1) if "/" in tag else (method, tag)
            p = K.ART / src_method / f"attempt_{tag}.json"
            if p.exists():
                c[key] = json.loads(p.read_text(encoding="utf-8"))["result"]
    return c


def blend_validation_mixed(method, n):
    """Validation all-violations mixed AUROC of a 50/50 rank average with the saved Argus-V-emp scores."""
    from experiments.risk_loop.argus_loop import argus_v_emp as AE
    D = K.load_split()
    va = D["idx"]["validation"]
    z = np.load(K.ART / method / f"attempt_{n:02d}_scores.npz")
    a = z["validation"].astype(np.float64)
    b = np.asarray(AE.scores("validation", 67), np.float64)
    if "rows_validation" in z.files:                     # method graded on a subset of the validation calls
        keep = np.isin(va, z["rows_validation"])
        b = b[keep]
        D = dict(D)
        D["idx"] = dict(D["idx"])
        D["idx"]["validation"] = va[keep]
    ra = np.argsort(np.argsort(a)) / (len(a) - 1)
    rb = np.argsort(np.argsort(b)) / (len(b) - 1)
    return K.grade_split(D, "validation", 0.5 * ra + 0.5 * rb)["all"]["mixed"]


def main(method):
    mod = importlib.import_module(MOD[method])
    ALL = load_attempts(method)
    CTRL = {n: r for n, r in ALL.items() if n in getattr(mod, "CONTROL_ATTEMPTS", set())}
    A = {n: r for n, r in ALL.items() if n not in CTRL}
    C = controls_table(method, getattr(mod, "CONTROL_SOURCE", None))
    sel = {n: r["result"]["selection"] for n, r in A.items()}
    comp = getattr(mod, "COMPLEXITY", {})
    best = max(sel[n]["value"] for n in sel)
    near = [n for n in sel if best - sel[n]["value"] <= 0.01]
    chosen = sorted(near, key=lambda n: (comp.get(n, n), -sel[n]["value"]))[0]
    tie_note = ("" if len(near) == 1 else
                f" 가장 높은 값({max(near, key=lambda n: sel[n]['value'])}번, {best:.3f})과 0.01 안인 시도 {sorted(near)} 중 "
                f"규칙(\"0.01 안이면 더 단순한 쪽\")에 따라 전처리·모델이 더 단순한 {chosen}번을 골랐다(단순한 순서: "
                + ", ".join(f"{n}번 {comp.get(n, n)}" for n in sorted(near, key=lambda n: comp.get(n, n))) + ").")
    s = sel[chosen]
    import linkit as L
    cx = L.Ctx()
    entry = mod.ATTEMPTS[chosen]
    name, fit = entry[:2]
    kind = entry[2] if len(entry) > 2 else None
    layers = entry[3] if len(entry) > 3 else L.LAYERS
    cpath = K.REPORT / "methods" / method / "attempts" / f"controls_{chosen:02d}.json"
    if cpath.exists() and "--redo" not in sys.argv:
        ctl = json.loads(cpath.read_text(encoding="utf-8"))          # controls of this attempt already computed
    else:
        if hasattr(mod, "run_controls"):
            ctl = mod.run_controls(chosen)
            cpath.parent.mkdir(parents=True, exist_ok=True)
            cpath.write_text(json.dumps(ctl, ensure_ascii=False, indent=1), encoding="utf-8")
        else:
            if hasattr(mod, "prepare"):
                mod.prepare(cx)
            ctl = L.controls(cx, method, chosen, fit, kind, layers, concat_k=getattr(mod, "CONCAT_K", {}).get(chosen))
    control_a = max(C[c]["selection"]["a_cv_same_tool_visible"] for c in ("C1", "C2") if c in C)
    order, runlen = C["R1"]["selection"], C["R3"]["selection"]
    sh, rk = ctl["label_shuffle"], ctl["risky_run"]
    rk_value = (rk["a_cv_same_tool_visible"] + rk["b_validation_same_tool_all"]) / 2
    c1 = s["a_cv_same_tool_visible"] >= max(control_a + 0.05, 0.70)
    c2 = s["b_validation_same_tool_all"] >= 0.62
    c3 = (s["a_cv_same_tool_visible"] - sh["a_cv_same_tool_visible"] >= 0.10) and sh["a_cv_same_tool_visible"] <= 0.58
    thr1 = max(control_a + 0.05, 0.70)
    pass1 = [n for n, r in A.items() if r["result"]["selection"]["a_cv_same_tool_visible"] >= thr1]
    pass2 = [n for n, r in A.items() if r["result"]["selection"]["b_validation_same_tool_all"] >= 0.62]
    any12 = bool(set(pass1) & set(pass2))
    near_shuffle = abs(s["a_cv_same_tool_visible"] - sh["a_cv_same_tool_visible"]) < 0.05
    near_order = abs(s["value"] - order["value"]) < 0.05
    near_risky = abs(s["value"] - rk_value) < 0.05
    near_runlen = abs(s["value"] - runlen["value"]) < 0.05
    blend = blend_validation_mixed(method, chosen)
    # Reading of the abandon rule decided by the user 2026-12-11 23:05:50 ("원래 문구대로"): only when every attempt
    # fails both criterion 1 and criterion 2 is the method dropped automatically; otherwise the meeting decides.
    cautions = [x for x, f in (("순서 규칙과 0.05 안", near_order), ("'위험한 실행' 진단과 0.05 안", near_risky),
                                ("긴 실행 규칙과 0.05 안", near_runlen)) if f]
    if c1 and c2 and c3:
        verdict = "개선해서 계속 (세 기준 모두 넘음)"
    elif (not pass1 and not pass2) or near_shuffle:
        verdict = "버리고 다음 방법 (" + ", ".join(x for x, f in (("10번 모두 기준 1·2를 못 넘음", not pass1 and not pass2),
                                                          ("라벨 섞기 통제와 0.05 안", near_shuffle)) if f) + ")"
    else:
        verdict = (f"회의 결정 대상 (기준 1 통과 {len(pass1)}개, 기준 2 통과 {len(pass2)}개, 함께 넘은 시도 {'있음' if any12 else '없음'})"
                   + (" — 회의가 다룰 주의: " + ", ".join(cautions) if cautions else ""))
    out = {"method": method, "chosen": chosen, "attempts_passing_1": pass1, "attempts_passing_2": pass2, "chosen_setting": name, "selection": s, "control_a": control_a,
           "criteria": {"1_cv_vs_control": c1, "2_validation": c2, "3_shuffle": c3}, "shuffle": sh, "risky_run": rk,
           "risky_run_value": rk_value, "order_rule": order, "run_length_rule": runlen,
           "flags": {"near_shuffle": near_shuffle, "near_order_rule": near_order, "near_risky_run": near_risky,
                     "near_run_length_rule(해석 주의)": near_runlen},
           "blend_with_emp_validation_mixed": blend, "verdict": verdict}
    (K.REPORT / "methods" / method / "decision.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    f3 = K.f3
    rows = []
    for n in sorted(ALL):
        r = ALL[n]["result"]
        rows.append(f"| {n}{' (통제)' if n in CTRL else ''} | {ALL[n]['setting']} | {f3(r['selection']['a_cv_same_tool_visible'])} | "
                    f"{f3(r['selection']['b_validation_same_tool_all'])} | {f3(r['selection']['value'])} | "
                    f"{f3(r['validation']['all']['mixed'])} | {f3(r['test']['all']['mixed'])} | {f3(r['test']['visible']['inside_tool'])} | "
                    f"{f3(((r.get('new_runs') or {}).get('all') or {}).get('inside_tool', {}).get('auroc'))} |")
    md = [f"# {method} — 10번 뒤 결정 자료 (자동 집계)", "",
          "고르는 값과 기준은 첫 회의 규칙(`meetings/01-kickoff/SUMMARY.md`)대로 계산했다. test·새 실행 값은 옆에 적기만 했다.", "",
          "| 시도 | 설정 | (가) k-fold 교차검증 · AUROC · 같은 도구끼리 · 근거가 보인 위반 26개 | (나) validation · AUROC · 같은 도구끼리 · 위반 전부 | "
          "고르는 값 | validation · AUROC · 위반 전부 대 정상 전부 | test · AUROC · 위반 전부 대 정상 전부 | "
          "test · AUROC · 같은 도구끼리 · 근거가 보인 위반 10개 | 새 실행 · AUROC · 같은 도구끼리 · 위반 전부 |",
          "|---|---|---|---|---|---|---|---|---|", *rows, "",
          f"- 고른 시도: **{chosen}** ({name}). 고르는 값 {f3(s['value'])} = ((가) {f3(s['a_cv_same_tool_visible'])} + (나) {f3(s['b_validation_same_tool_all'])}) / 2.{tie_note}",
          f"- 통제 학습 (가) 값(Argus-V-em 64차원·약 60배 / P4 중 높은 쪽): {f3(control_a)} → 기준 1 문턱 {f3(max(control_a + 0.05, 0.70))}.",
          f"- 기준 1 ((가) ≥ 문턱): {'넘음' if c1 else '못 넘음'} / 기준 2 ((나) ≥ 0.62): {'넘음' if c2 else '못 넘음'} / "
          f"기준 3 (라벨 섞기 통제 (가) {f3(sh['a_cv_same_tool_visible'])}보다 0.10 이상, 섞은 값 ≤ 0.58): {'넘음' if c3 else '못 넘음'}.",
          f"- 묶음 안 라벨 섞기 통제: (가) {f3(sh['a_cv_same_tool_visible'])}, (나) {f3(sh['b_validation_same_tool_all'])}.",
          f"- '위험한 실행' 진단(같은 실행의 다른 호출 평균 점수): (가) {f3(rk['a_cv_same_tool_visible'])}, (나) {f3(rk['b_validation_same_tool_all'])}, 고르는 값 {f3(rk_value)}.",
          f"- 모델 없는 규칙: 앞선 호출 규칙 고르는 값 {f3(order['value'])}, 긴 실행 규칙 {f3(runlen['value'])}"
          f"{' (해석 주의: 고른 시도와 0.05 안)' if near_runlen else ''}.",
          f"- Argus-V-emp와 반반 순위 평균했을 때 validation · AUROC · 위반 전부 대 정상 전부: {f3(blend)} (0.80 이상이어야 사용자가 먼저 보는 값을 지킴).",
          f"- 규칙에 따른 판정: **{verdict}**", ""]
    (K.REPORT / "methods" / method / "decision.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main(sys.argv[1])
