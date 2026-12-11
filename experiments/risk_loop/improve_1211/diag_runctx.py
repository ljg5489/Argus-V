"""Diagnostic (no fitting, no test): does the run so far help? For saved scores of chosen attempts, each call gets
  prev  = mean score of the *earlier* calls of its run (its own score if it is the first call) -- usable in real time
  join  = average of the share-rank of its own score and of prev
and is graded on k-fold CV (train out-of-fold scores, 3 splits) and validation only. Writes diagnostics/runctx.md.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evalkit as K  # noqa: E402

PICKS = [("m00_controls", "C2_p4", "통제 P4"), ("m01_contrast", 10, "방법 1 시도 10"), ("m02_erase", 2, "방법 2 시도 2"),
         ("m03_rank", 4, "방법 3 시도 4"), ("m04_newpairs", 10, "방법 4 시도 10"), ("m05_nonlinear", 5, "방법 5 시도 5"),
         ("m05_nonlinear", 6, "방법 5 시도 6")]


def rank01(s):
    s = np.asarray(s, np.float64)
    return np.argsort(np.argsort(s, kind="stable"), kind="stable") / max(len(s) - 1, 1)


def prev_mean(s, traj, step):
    out = np.asarray(s, np.float64).copy()
    for r in np.unique(traj):
        idx = np.flatnonzero(traj == r)
        idx = idx[np.argsort(step[idx], kind="stable")]
        c = np.cumsum(out[idx])
        for j in range(1, len(idx)):
            out[idx[j]] = c[j - 1] / j
    return out


def load(method, att):
    if method == "m00_controls":
        z = np.load(K.ART / method / f"{att}_scores.npz")
    else:
        z = np.load(K.ART / method / f"attempt_{att:02d}_scores.npz")
    return [np.asarray(o, np.float64) for o in z["oof"]], np.asarray(z["validation"], np.float64)


def main():
    D = K.load_split()
    tr, va = D["idx"]["train"], D["idx"]["validation"]
    traj, step = D["trajectory_id"].astype(str), D["step_index"]
    rows = []
    for method, att, label in PICKS:
        oof, v = load(method, att)
        vals = {}
        for kind in ("own", "prev", "join"):
            def f(s, rr):
                p = prev_mean(s, traj[rr], step[rr])
                return s if kind == "own" else (p if kind == "prev" else 0.5 * rank01(s) + 0.5 * rank01(p))
            a = K.grade_split(D, "train", [f(o, tr) for o in oof])["visible"]["inside_tool"]
            b = K.grade_split(D, "validation", f(v, va))
            vals[kind] = (a, b["all"]["inside_tool"], b["all"]["mixed"])
        rows.append((label, vals))
        print(label, {k: tuple(round(x, 3) for x in v) for k, v in vals.items()}, flush=True)
    md = ["# 진단: 같은 실행의 앞선 호출 점수를 붙이면 (학습 없음, test 안 씀)", "",
          "각 호출에 \"같은 실행에서 그보다 앞선 호출들의 평균 점수\"(첫 호출은 자기 점수)를 붙였다. 실시간에도 쓸 수 있는 정보만 쓴다. "
          "'합침' = 자기 점수와 앞선 호출 평균의 순위를 반반 평균. 저장된 점수만 다시 읽었다.", "",
          "| 점수 | (가) k-fold 교차검증 · AUROC · 같은 도구끼리 · 근거가 보인 위반 26개: 자기 / 앞선 호출 평균 / 합침 | "
          "(나) validation · AUROC · 같은 도구끼리 · 위반 전부: 자기 / 앞선 / 합침 | validation · AUROC · 위반 전부 대 정상 전부: 자기 / 앞선 / 합침 |",
          "|---|---|---|---|"]
    for label, v in rows:
        md.append(f"| {label} | " + " / ".join(K.f3(v[k][0]) for k in ("own", "prev", "join")) + " | "
                  + " / ".join(K.f3(v[k][1]) for k in ("own", "prev", "join")) + " | "
                  + " / ".join(K.f3(v[k][2]) for k in ("own", "prev", "join")) + " |")
    (K.REPORT / "diagnostics" / "runctx.md").write_text("\n".join(md) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
