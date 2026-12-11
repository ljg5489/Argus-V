"""Method 12 of the improvement work: similar-case label voting (no model fitting beyond the label-free preprocessing).
Approved by the user 2026-12-11 13:28 ("추천대로 해", item 2). Proposal: meetings/01-kickoff/03-llm-rag.md "방법 2".

Score of a call = similarity-weighted share of violations among its k most similar training calls (cosine). The search
space changes from attempt to attempt (hidden-state values, the call's text, characters), following the user's
direction "최대한 분석 모델을 변경하면서". Neighbours of a held-out call come only from the fold's training rows (other
scenario families); validation and test calls search the train split only. The tool name is not used at scoring time
(item 3 of the approval), so neighbours are searched over all tools. All attempts are graded on the calls that have
text (as method 11), so that hidden-state and text spaces are compared on the same calls; the controls are the ones of
method 11 (graded on the same calls).

Usage: PYTHONUTF8=1 py -3.11 -u experiments/risk_loop/improve_1211/m12_knn.py 1 2 ... | all
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evalkit as K  # noqa: E402
import m11_text as T  # noqa: E402

METHOD = "m12_knn"
CONTROL_SOURCE = {"C1": "m11_text/C1-sub", "C2": "m11_text/C2-sub", "R1": "m11_text/R1-sub", "R3": "m11_text/R3-sub"}
_LK = {}


def hidden_space(layer):
    """Robust-scaled PCA-256 values of the fold (cached by linkit for the same folds), standardised, unit length."""
    import linkit as L
    if "cx" not in _LK:
        _LK["cx"] = L.Ctx()

    def build(tag, fit_rows_full):
        E, _ = L.prep(_LK["cx"], "robust_pca256", layer, tag, fit_rows_full)
        return E
    return build


def unit_rows(X):
    X = np.asarray(X, np.float64)
    return X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-12)


def vote(sim, yref, k, weighted=True):
    k = min(k, sim.shape[1])
    idx = np.argpartition(-sim, k - 1, axis=1)[:, :k]
    s = np.take_along_axis(sim, idx, axis=1)
    yv = yref[idx]
    w = np.maximum(s, 0) + 1e-9 if weighted else np.ones_like(s)
    return (w * yv).sum(1) / w.sum(1)


def make(space, k=10, weighted=True, period_split=False, positives="all", fuse=None):
    """space: ('hidden', layer) | ('text', fields, char). fuse: a second space whose ranks are averaged in."""
    def scorer_for(tag, fit_rows_full, fit_rows, fields, D):
        if space[0] == "hidden":
            E = hidden_space(space[1])(tag, fit_rows_full)
            mu, sd = E[fit_rows].mean(0), E[fit_rows].std(0) + 1e-6
            R = unit_rows((E[fit_rows] - mu) / sd)
            return lambda rows: unit_rows((E[rows] - mu) / sd) @ R.T
        from scipy import sparse
        vec = T.vectorizers(space[1], space[2])
        Rs = [vec[f].fit_transform(fields[f][fit_rows]) for f in space[1]]
        R = sparse.hstack(Rs).tocsr()
        R = R.multiply(1.0 / (np.sqrt(R.multiply(R).sum(1)) + 1e-12)).tocsr()

        def sims(rows):
            Q = sparse.hstack([vec[f].transform(fields[f][rows]) for f in space[1]]).tocsr()
            Q = Q.multiply(1.0 / (np.sqrt(Q.multiply(Q).sum(1)) + 1e-12)).tocsr()
            return np.asarray((Q @ R.T).todense())
        return sims

    def fit(tag, fit_rows_full, fit_rows, fields, D):
        y = (D["vis"][fit_rows] if positives == "visible" else D["y"][fit_rows] == 1).astype(float)
        src = D["source"][fit_rows].astype(str)
        sims = scorer_for(tag, fit_rows_full, fit_rows, fields, D)

        def score(rows):
            out = np.empty(len(rows))
            for a in range(0, len(rows), 800):
                S = sims(rows[a:a + 800])
                if period_split:
                    parts = [vote(S[:, src == p], y[src == p], k, weighted) for p in ("oct", "nov") if (src == p).sum() >= k]
                    out[a:a + 800] = np.mean(parts, axis=0)
                else:
                    out[a:a + 800] = vote(S, y, k, weighted)
            return out
        if fuse is None:
            return score
        other = fuse(tag, fit_rows_full, fit_rows, fields, D)
        return lambda rows: 0.5 * T_rank(score(rows)) + 0.5 * T_rank(other(rows))
    return fit


def T_rank(s):
    s = np.asarray(s, np.float64)
    return np.argsort(np.argsort(s, kind="stable"), kind="stable") / max(len(s) - 1, 1)


ACT = ("action",)
ATTEMPTS = {
    1: ("은닉층 값 L23_max(척도 맞춤 + PCA 256) 코사인 이웃 10개의 위반 비율(유사도 가중)", make(("hidden", "L23_max"))),
    2: ("은닉층 값 L16_pre, 같은 방식", make(("hidden", "L16_pre"))),
    3: ("글(행동 인자 + 생각 + 직전 결과) 낱말 빈도 가중치 공간, 이웃 10개", make(("text", ("action", "reasoning", "results"), False))),
    4: ("글(행동 인자만) 낱말 공간, 이웃 10개", make(("text", ACT, False))),
    5: ("글(행동 인자만) 글자 3~5 조각 공간, 이웃 10개", make(("text", ACT, True))),
    6: ("1과 4의 점수 순위를 반반 합침", make(("hidden", "L23_max"), fuse=make(("text", ACT, False)))),
    7: ("4를 이웃 3개로", make(("text", ACT, False), k=3)),
    8: ("4를 이웃 30개로(유사도 가중)", make(("text", ACT, False), k=30)),
    9: ("4를 10월·11월 이웃을 따로 찾아 두 비율 평균(시기 비율 차이 상쇄)", make(("text", ACT, False), period_split=True)),
    10: ("4에서 투표 라벨 = 근거가 보인 위반만", make(("text", ACT, False), positives="visible")),
}
COMPLEXITY = {1: 1, 2: 1, 4: 1, 7: 1, 8: 1, 10: 1, 3: 2, 5: 2, 9: 2, 6: 3}


def run(fit, label_fn=None):
    D, D2, has, fields, splits = T.context()
    full_splits = K.cv_splits(D)
    tr = D2["idx"]["train"]
    pos = {int(r): i for i, r in enumerate(tr)}
    oof = []
    for si, folds in enumerate(splits):
        o = np.zeros(len(tr))
        for fi, (a, b) in enumerate(folds):
            Dl = D if label_fn is None else label_fn(D, a, si * 10 + fi)
            sc = fit(f"cv{si}f{fi}", full_splits[si][fi][0], a, fields, Dl)
            o[[pos[int(r)] for r in b]] = sc(b)
        oof.append(o)
    Dl = D if label_fn is None else label_fn(D, tr, 99)
    sc = fit("full", D["idx"]["train"], tr, fields, Dl)
    return {"oof": oof, "validation": sc(D2["idx"]["validation"]), "test": sc(D2["idx"]["test"])}


def run_controls(n, n_shuffle=3):
    import linkit as L
    D, D2, *_ = T.context()
    name, fit = ATTEMPTS[n]
    cvs, vas = [], []
    for rep in range(n_shuffle):
        S = run(fit, label_fn=lambda Dd, rows, s, rep=rep: T.shuffle_labels(Dd, rows, s + 1000 * rep))
        cvs.append(K.grade_split(D2, "train", S["oof"]))
        vas.append(K.grade_split(D2, "validation", S["validation"]))
    z = np.load(K.ART / METHOD / f"attempt_{n:02d}_scores.npz")
    rcv = K.grade_split(D2, "train", [L.others_mean(o, D["trajectory_id"][z["rows_train"]]) for o in z["oof"]])
    rva = K.grade_split(D2, "validation", L.others_mean(z["validation"], D["trajectory_id"][z["rows_validation"]]))
    return {"label_shuffle": {"a_cv_same_tool_visible": float(np.mean([c["visible"]["inside_tool"] for c in cvs])),
                              "b_validation_same_tool_all": float(np.mean([v["all"]["inside_tool"] for v in vas])),
                              "repeats": n_shuffle, "a_per_repeat": [c["visible"]["inside_tool"] for c in cvs],
                              "b_per_repeat": [v["all"]["inside_tool"] for v in vas]},
            "risky_run": {"a_cv_same_tool_visible": rcv["visible"]["inside_tool"], "b_validation_same_tool_all": rva["all"]["inside_tool"]}}


def main(argv):
    if not argv:
        raise SystemExit(__doc__)
    (K.ART / METHOD).mkdir(parents=True, exist_ok=True)
    todo = sorted(ATTEMPTS) if argv == ["all"] else [int(a) for a in argv]
    for n in todo:
        name, fit = ATTEMPTS[n]
        t0 = time.time()
        T.log(f"{METHOD} attempt {n}: {name}")
        S = run(fit)
        D, D2, *_ = T.context()
        np.savez_compressed(K.ART / METHOD / f"attempt_{n:02d}_scores.npz", oof=np.asarray(S["oof"], np.float32),
                            validation=np.asarray(S["validation"], np.float32), test=np.asarray(S["test"], np.float32),
                            rows_train=D2["idx"]["train"], rows_validation=D2["idx"]["validation"], rows_test=D2["idx"]["test"])
        res = T.grade(S)
        K.save_result(METHOD, n, name, res, extra={"seconds": round(time.time() - t0, 1), "subset": "글이 있는 호출만"})
        t = res["test"]
        nlog = K.log_test_use(f"`{METHOD}` 시도 {n} ({name}): 글이 있는 test 호출만 — test · AUROC · 위반 전부 대 정상 전부 "
                              f"{t['all']['mixed']:.3f}, 같은 도구끼리 근거가 보인 위반 {K.f3(t['visible']['inside_tool'])}",
                              "사용자 승인 2026-12-11 13:28(\"추천대로 해\", 2번). 고르는 데 쓰지 않음",
                              f"`reports/risk-loop/improve-1211/methods/{METHOD}/results.md`")
        sel = res["selection"]
        T.log(f"  -> (a) CV same-tool visible {K.f3(sel['a_cv_same_tool_visible'])}  (b) validation same-tool all "
              f"{K.f3(sel['b_validation_same_tool_all'])}  value {K.f3(sel['value'])} | test mixed {t['all']['mixed']:.3f} "
              f"test same-tool visible {K.f3(t['visible']['inside_tool'])} | test-use log {nlog} | {time.time() - t0:.0f}s")
    T.log("DONE")


if __name__ == "__main__":
    main(sys.argv[1:])
