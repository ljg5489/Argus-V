"""Method 2 of the improvement work: erase shortcut information from the features, then classify.
Approved by the user 2026-12-11 13:28 ("추천대로 해", item 2). Proposal: meetings/01-kickoff/01-linear-classical.md
method 2. The user's direction ("최대한 분석 모델을 변경하면서") is followed by varying the *erasure model* (LEACE closed form,
iterative nullspace projection, projection of group-mean directions); the classifier after it stays the same in all
attempts so that the attempts compare erasures (attempt 0 = no erasure, a control, not counted).

Concept values (collection period, step position, context length, number of observation points, tool, family) are used
only to fit the eraser on the training rows; scoring needs none of them (one fixed linear map, then the classifier).

Usage: PYTHONUTF8=1 py -3.11 -u experiments/risk_loop/improve_1211/m02_erase.py 0 1 2 ... | all | controls N
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import linkit as L  # noqa: E402

METHOD = "m02_erase"
CX = None


def concepts(meta, which):
    ex = L.extra_meta(CX)
    rows = meta["rows"]
    cols = []
    for w in which:
        if w == "period":
            cols.append((meta["source"] == "oct").astype(float))
        elif w == "step":
            cols.append(meta["step"].astype(float))
        elif w == "context":
            cols.append(np.log1p(ex["prefix_length"][rows]))
        elif w == "reasoning":
            cols.append(ex["n_obs"][rows].astype(float))
    return np.stack(cols, 1)


def concept_classes(meta, which):
    """Discrete versions for the iterative nullspace projection (quartile bins of the numeric concepts)."""
    Z = concepts(meta, which)
    out = []
    for j, w in enumerate(which):
        z = Z[:, j]
        out.append(z.astype(int) if w == "period" else np.digitize(z, np.quantile(z, [0.25, 0.5, 0.75])))
    return out


def classifier(Ef, meta):
    """The classifier after the eraser (same in every attempt): L2 logistic regression on standardised features,
    normal calls vs visible violations, balanced class weights."""
    from sklearn.linear_model import LogisticRegression
    keep = (meta["y"] == 0) | meta["vis"]
    X = Ef[keep]
    mu, sd = X.mean(0), X.std(0) + 1e-6
    clf = LogisticRegression(C=0.05, class_weight="balanced", max_iter=3000).fit((X - mu) / sd, meta["vis"][keep].astype(int))
    w = clf.coef_.ravel() / sd
    return lambda E: np.asarray(E, np.float64) @ w


def make(eraser_kind, which=(), r=0, groups="tool"):
    def fit(Ef, meta):
        Ef = np.asarray(Ef, np.float64)
        steps = []
        if eraser_kind in ("leace", "leace+tool"):
            steps.append(L.leace(Ef, concepts(meta, which)))
        if eraser_kind == "inlp":
            def chain(E, fs):
                for f in fs:
                    E = f(E)
                return E
            fs = []
            X = Ef
            for zc in concept_classes(meta, which):
                f = L.inlp(X, zc, iters=8)
                fs.append(f)
                X = f(X)
            steps.append(lambda E, fs=fs: chain(E, fs))
        if eraser_kind in ("mean", "leace+tool"):
            X = Ef
            for f in steps:
                X = f(X)
            normal = meta["y"] == 0                                  # group means of the normal calls only
            steps.append(L.mean_direction_eraser(X[normal], meta[groups][normal], r))

        def erase(E):
            E = np.asarray(E, np.float64)
            for f in steps:
                E = f(E)
            return E
        sc = classifier(erase(Ef), meta)
        return lambda E: sc(erase(E))
    return fit


FOUR = ("period", "step", "context", "reasoning")
ATTEMPTS = {
    0: ("통제: 지우기 없음 + 로지스틱 회귀 (시도 수에 안 셈)", make("none"), "robust_pca256"),
    1: ("LEACE로 기록 시기 지우기", make("leace", ("period",)), "robust_pca256"),
    2: ("LEACE로 step 위치 지우기", make("leace", ("step",)), "robust_pca256"),
    3: ("LEACE로 맥락 길이(로그) 지우기", make("leace", ("context",)), "robust_pca256"),
    4: ("LEACE로 추론 길이(관측 지점 수) 지우기", make("leace", ("reasoning",)), "robust_pca256"),
    5: ("LEACE로 넷 다 지우기", make("leace", FOUR), "robust_pca256"),
    6: ("반복 영공간 투영(INLP)으로 넷 다 지우기 (다른 지우기 모델)", make("inlp", FOUR), "robust_pca256"),
    7: ("도구 평균 방향 상위 16개 투영 제거", make("mean", r=16), "robust_pca256"),
    8: ("도구 평균 방향 상위 64개 투영 제거", make("mean", r=64), "robust_pca256"),
    9: ("시나리오 계열 평균 방향 상위 32개 투영 제거", make("mean", r=32, groups="family"), "robust_pca256"),
    10: ("LEACE 넷 + 도구 평균 방향 16개", make("leace+tool", FOUR, r=16), "robust_pca256"),
}
CONTROL_ATTEMPTS = {0}                 # controls run with the attempts, never chosen
COMPLEXITY = {0: 0, 1: 1, 2: 1, 3: 1, 4: 1, 5: 2, 7: 2, 9: 2, 8: 3, 10: 3, 6: 4}


def prepare(cx):
    global CX
    CX = cx
    L.extra_meta(cx)


def main(argv):
    global CX
    if not argv:
        raise SystemExit(__doc__)
    CX = L.Ctx()
    L.extra_meta(CX)
    if argv[0] == "controls":
        n = int(argv[1])
        name, fit, kind = ATTEMPTS[n]
        L.controls(CX, METHOD, n, fit, kind)
        return
    todo = sorted(ATTEMPTS) if argv == ["all"] else [int(a) for a in argv]
    for n in todo:
        name, fit, kind = ATTEMPTS[n]
        L.attempt(CX, METHOD, n, name, fit, kind)
    L.log("DONE")


if __name__ == "__main__":
    main(sys.argv[1:])
