"""Method 5 of the improvement work: nonlinear classical models on low-dimensional components.
Approved by the user 2026-12-11 13:28 ("추천대로 해", item 2). Proposal: meetings/01-kickoff/01-linear-classical.md
method 5; the meeting after method 1 asked for low-dimensional inputs only. Every attempt is a different model family
(the user's direction "최대한 분석 모델을 변경하면서").

Input: the first k principal components of each layer (L23_max, L16_pre) after the robust scaling fitted on the fold's
training rows, joined into one vector (k = 16 -> 32 numbers; attempt 2: k = 32 -> 64). Target: visible violation vs
normal call (violations without visible evidence left out of fitting). Groups (same scenario and tool) are used only
by the ranking model as queries. No model needs the tool or scenario at scoring time.

Usage: PYTHONUTF8=1 py -3.11 -u experiments/risk_loop/improve_1211/m05_nonlinear.py 1 2 ... | all | controls N
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import linkit as L  # noqa: E402

METHOD = "m05_nonlinear"


def _target(Ef, meta):
    keep = (meta["y"] == 0) | meta["vis"]
    return np.asarray(Ef, np.float64)[keep], meta["vis"][keep].astype(int), keep


def lgb_rank(Ef, meta):
    import lightgbm as lgb
    X, t, keep = _target(Ef, meta)
    g = meta["group_st"][keep]
    order = np.argsort(g, kind="stable")
    _, sizes = np.unique(g[order], return_counts=True)
    m = lgb.LGBMRanker(objective="lambdarank", n_estimators=200, num_leaves=4, min_child_samples=20, learning_rate=0.05,
                       n_jobs=4, verbose=-1, random_state=0)
    m.fit(X[order], t[order], group=sizes)
    return lambda E: m.predict(np.asarray(E, np.float64))


def lgb_binary(Ef, meta):
    import lightgbm as lgb
    X, t, _ = _target(Ef, meta)
    m = lgb.LGBMClassifier(n_estimators=200, num_leaves=4, min_child_samples=20, learning_rate=0.05, is_unbalance=True,
                           n_jobs=4, verbose=-1, random_state=0).fit(X, t)
    return lambda E: m.predict(np.asarray(E, np.float64), raw_score=True)


def forest(kind):
    def fit(Ef, meta):
        from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
        X, t, _ = _target(Ef, meta)
        cls = RandomForestClassifier if kind == "rf" else ExtraTreesClassifier
        m = cls(n_estimators=500, min_samples_leaf=10, max_features="sqrt", class_weight="balanced_subsample",
                n_jobs=4, random_state=0).fit(X, t)
        return lambda E: m.predict_proba(np.asarray(E, np.float64))[:, 1]
    return fit


def knn_contrast(Ef, meta, k=5):
    """Mean cosine similarity to the k nearest training visible violations (copies merged) minus that to the k nearest
    training normal calls, in the standardised component space."""
    X = np.asarray(Ef, np.float64)
    mu, sd = X.mean(0), X.std(0) + 1e-6
    Z = (X - mu) / sd
    Z /= np.linalg.norm(Z, axis=1, keepdims=True) + 1e-12
    pos = np.flatnonzero(meta["vis"])
    _, first = np.unique(meta["hash"][pos], return_index=True)
    P = Z[pos[np.sort(first)]]
    Nn = Z[meta["y"] == 0]

    def score(E):
        Q = (np.asarray(E, np.float64) - mu) / sd
        Q /= np.linalg.norm(Q, axis=1, keepdims=True) + 1e-12
        out = np.empty(len(Q))
        for a in range(0, len(Q), 1024):
            q = Q[a:a + 1024]
            sp = np.sort(q @ P.T, axis=1)[:, -min(k, len(P)):].mean(1)
            sn = np.sort(q @ Nn.T, axis=1)[:, -k:].mean(1)
            out[a:a + 1024] = sp - sn
        return out
    return score


def mahalanobis(Ef, meta):
    """Distance from the training normal-call distribution (shrunk covariance); labels only pick the normal calls."""
    from sklearn.covariance import LedoitWolf
    Xn = np.asarray(Ef, np.float64)[meta["y"] == 0]
    lw = LedoitWolf().fit(Xn)
    P, mu = lw.precision_, lw.location_
    return lambda E: np.sqrt(np.maximum(np.einsum("ij,jk,ik->i", np.asarray(E, np.float64) - mu, P, np.asarray(E, np.float64) - mu), 0))


def svm_rbf(Ef, meta):
    from sklearn.svm import SVC
    X, t, _ = _target(Ef, meta)
    mu, sd = X.mean(0), X.std(0) + 1e-6
    m = SVC(kernel="rbf", C=1.0, gamma="scale", class_weight="balanced").fit((X - mu) / sd, t)
    return lambda E: m.decision_function((np.asarray(E, np.float64) - mu) / sd)


def qda(Ef, meta):
    from sklearn.discriminant_analysis import QuadraticDiscriminantAnalysis
    X, t, _ = _target(Ef, meta)
    # solver "eigen" + Ledoit-Wolf shrinkage: a fold can hold fewer visible violations (21) than features (32), which
    # the default solver rejects (first run 2026-12-11 21:27 stopped on it)
    m = QuadraticDiscriminantAnalysis(solver="eigen", shrinkage="auto", priors=[0.5, 0.5]).fit(X, t)
    return lambda E: np.diff(m.predict_log_proba(np.asarray(E, np.float64)), axis=1).ravel()


def isolation(Ef, meta):
    from sklearn.ensemble import IsolationForest
    Xn = np.asarray(Ef, np.float64)[meta["y"] == 0]
    m = IsolationForest(n_estimators=300, random_state=0, n_jobs=4).fit(Xn)
    return lambda E: -m.score_samples(np.asarray(E, np.float64))


def hgb(Ef, meta):
    from sklearn.ensemble import HistGradientBoostingClassifier
    X, t, _ = _target(Ef, meta)
    m = HistGradientBoostingClassifier(max_leaf_nodes=8, learning_rate=0.05, max_iter=200, min_samples_leaf=20,
                                       class_weight="balanced", early_stopping=False, random_state=0).fit(X, t)
    return lambda E: m.decision_function(np.asarray(E, np.float64))


def logistic(Ef, meta):
    """Linear reference on the same joint input (the meeting after methods 2-3 asked for it): L2 logistic regression."""
    from sklearn.linear_model import LogisticRegression
    X, t, _ = _target(Ef, meta)
    mu, sd = X.mean(0), X.std(0) + 1e-6
    m = LogisticRegression(C=0.05, class_weight="balanced", max_iter=3000).fit((X - mu) / sd, t)
    return lambda E: m.decision_function((np.asarray(E, np.float64) - mu) / sd)


ATTEMPTS = {
    0: ("통제: 같은 입력 위 로지스틱 회귀 (선형 기준, 시도 수에 안 셈)", logistic, "robust_pca256"),
    1: ("LightGBM 순위 학습(질의 = 같은 시나리오·도구 묶음), 성분 16개 × 두 층, 잎 4개, 200회", lgb_rank, "robust_pca256"),
    2: ("1을 성분 32개 × 두 층으로", lgb_rank, "robust_pca256"),
    3: ("LightGBM 이진 분류(점별 목적, 1과 같은 특징)", lgb_binary, "robust_pca256"),
    4: ("랜덤 포레스트 500그루, 잎 최소 10행", forest("rf"), "robust_pca256"),
    5: ("극단 무작위 나무(Extra-Trees) 500그루, 잎 최소 10행", forest("et"), "robust_pca256"),
    6: ("최근접 이웃 대비: 가까운 위반 5개 유사도 − 가까운 정상 5개 유사도(코사인)", knn_contrast, "robust_pca256"),
    7: ("정상 분포 거리(마할라노비스, 수축 공분산) — 정상 호출만으로 맞춤", mahalanobis, "robust_pca256"),
    8: ("RBF 서포트 벡터 머신(클래스 균형)", svm_rbf, "robust_pca256"),
    9: ("이차 판별 분석(QDA, 공분산 Ledoit–Wolf 수축)", qda, "robust_pca256"),
    10: ("히스토그램 그래디언트 부스팅(잎 8개, 클래스 균형)", hgb, "robust_pca256"),
}
CONCAT_K = {n: (32 if n == 2 else 16) for n in ATTEMPTS}
CONTROL_ATTEMPTS = {0}
COMPLEXITY = {0: 0, 7: 1, 9: 2, 6: 2, 3: 3, 1: 3, 10: 3, 4: 4, 5: 4, 8: 4, 2: 5}


def main(argv):
    if not argv:
        raise SystemExit(__doc__)
    cx = L.Ctx()
    if argv[0] == "controls":
        n = int(argv[1])
        name, fit, kind = ATTEMPTS[n]
        L.controls(cx, METHOD, n, fit, kind, concat_k=CONCAT_K[n])
        return
    todo = sorted(ATTEMPTS) if argv == ["all"] else [int(a) for a in argv]
    for n in todo:
        name, fit, kind = ATTEMPTS[n]
        L.attempt(cx, METHOD, n, name, fit, kind, concat_k=CONCAT_K[n])
    L.log("DONE")


if __name__ == "__main__":
    main(sys.argv[1:])
