"""Method 3 of the improvement work: linear score trained with a pointwise loss plus a within-group ranking loss.
Approved by the user 2026-12-11 13:28 ("추천대로 해", item 2). Proposal: meetings/01-kickoff/01-linear-classical.md
method 3. The user's direction ("최대한 분석 모델을 변경하면서") is followed by varying the *loss model* (pointwise
logistic, pairwise logistic, conditional logit, squared-hinge ranking, pair-dominant) instead of only the weight lambda.

Score = w . x on the robust-scaled PCA-256 features of each layer (layers joined as in linkit). A group is the same
scenario and tool; a pair = (visible violation, normal call of its group), pair weights sum to 1 per violation.
L2 strength fixed (alpha = 1 / (C n), C = 0.05, the method-2 classifier's) so the attempts differ only in the loss.

Usage: PYTHONUTF8=1 py -3.11 -u experiments/risk_loop/improve_1211/m03_rank.py 1 2 ... | all | controls N
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

sys.path.insert(0, str(Path(__file__).resolve().parent))
import linkit as L  # noqa: E402

METHOD = "m03_rank"
C_L2 = 0.05


def _log1pexp(z):
    return np.logaddexp(0.0, z)


def _sigmoid(z):
    return 0.5 * (1.0 + np.tanh(0.5 * z))


def pairs_of(meta, pos="visible", group="group_st"):
    y, vis, g = meta["y"], meta["vis"], meta[group]
    P = vis.astype(bool) if pos == "visible" else (y == 1)
    normal = y == 0
    I, J, W, G = [], [], [], []
    for k, i in enumerate(np.flatnonzero(P)):
        js = np.flatnonzero(normal & (g == g[i]))
        if len(js):
            I += [i] * len(js)
            J += js.tolist()
            W += [1.0 / len(js)] * len(js)
            G += [k] * len(js)
    return np.asarray(I, int), np.asarray(J, int), np.asarray(W), np.asarray(G, int)


def make(loss="pair", lam=1.0, point_w=1.0, pos="visible", group="group_st", hard=1.0):
    def fit(Ef, meta):
        X = np.asarray(Ef, np.float64)
        mu, sd = X.mean(0), X.std(0) + 1e-6
        X = (X - mu) / sd
        n, d = X.shape
        y, vis = meta["y"], meta["vis"]
        P = vis.astype(bool) if pos == "visible" else (y == 1)
        keep = (y == 0) | P
        t = np.where(P, 1.0, -1.0)
        cw = np.where(P, 0.5 / max(P[keep].sum(), 1), 0.5 / max((keep & ~P).sum(), 1)) * keep
        if hard != 1.0:                                     # normal calls of a scenario that has a violation
            scen_pos = set(meta["scenario"][P].tolist())
            hn = keep & ~P & np.isin(meta["scenario"], list(scen_pos))
            cw = cw * np.where(hn, hard, 1.0)
            cw = cw / cw.sum()
        I, J, W, Gk = pairs_of(meta, pos, group) if (lam > 0 and loss != "point") else (np.zeros(0, int),) * 2 + (np.zeros(0),) + (np.zeros(0, int),)
        if len(W):
            W = W / W.sum()
        alpha = 1.0 / (C_L2 * keep.sum())

        def f(theta):
            w, b = theta[:-1], theta[-1]
            s = X @ w + b
            m = -t * s
            val = point_w * float(np.sum(cw * _log1pexp(m)))
            gs = point_w * cw * (-t) * _sigmoid(m)
            if len(W):
                diff = s[I] - s[J]
                if loss == "pair":
                    val += lam * float(np.sum(W * _log1pexp(-diff)))
                    gd = -lam * W * _sigmoid(-diff)
                elif loss == "hinge":
                    h = np.maximum(0.0, 1.0 - diff)
                    val += lam * float(np.sum(W * h * h))
                    gd = -2.0 * lam * W * h
                elif loss == "softmax":                     # conditional logit: violation vs the normals of its group
                    gd = np.zeros(len(I))
                    for k in np.unique(Gk):
                        m_k = Gk == k
                        sp, sq = s[I[m_k][0]], s[J[m_k]]
                        z = np.concatenate([[sp], sq])
                        lse = np.logaddexp.reduce(z)
                        nv = 1.0 / len(np.unique(Gk))
                        val += lam * nv * float(lse - sp)
                        pq = np.exp(sq - lse)
                        gd[m_k] = -lam * nv * pq       # d/d s_q = +p_q, d/d s_p = p_p - 1 = -sum p_q
                    # gd holds -(dL/ds_q) per pair so that the pair rule below adds +p_q to s_q and -p_q to s_p
                np.add.at(gs, I, gd)
                np.add.at(gs, J, -gd)
            grad = np.concatenate([X.T @ gs + alpha * w, [gs.sum()]])
            val += 0.5 * alpha * float(w @ w)
            return val, grad

        r = minimize(f, np.zeros(d + 1), jac=True, method="L-BFGS-B", options={"maxiter": 500})
        w = r.x[:-1] / sd
        return lambda E: np.asarray(E, np.float64) @ w
    return fit


ATTEMPTS = {
    1: ("점별 로지스틱 회귀만 (순위 손실 없음, 같은 특징 위의 기준)", make("point", lam=0.0), "robust_pca256"),
    2: ("점별 + 묶음 안 쌍 로지스틱 순위 손실 (λ = 1)", make("pair", 1.0), "robust_pca256"),
    3: ("점별 + 묶음 안 쌍 로지스틱 순위 손실 (λ = 0.1, 순위 손실 약하게)", make("pair", 0.1), "robust_pca256"),
    4: ("쌍 순위 손실이 주 (점별 0.1배, P4에 가까운 모델)", make("pair", 1.0, point_w=0.1), "robust_pca256"),
    5: ("점별 + 묶음 전체 softmax(조건부 로지스틱) 순위 손실", make("softmax", 1.0), "robust_pca256"),
    6: ("점별 + 제곱 힌지 쌍 순위 손실 (순위 서포트 벡터 머신 방식)", make("hinge", 1.0), "robust_pca256"),
    7: ("점별만, 위반이 있는 시나리오의 정상 호출 가중 5배 (어려운 정상에 집중)", make("point", lam=0.0, hard=5.0), "robust_pca256"),
    8: ("2 + 묶음 = 도구 이름 (시나리오를 넘는 쌍)", make("pair", 1.0, group="tool"), "robust_pca256"),
    9: ("2 + 위반 = 위반 전부 77개", make("pair", 1.0, pos="all"), "robust_pca256"),
    10: ("2 + 묶음 안 변화로 계산한 PCA 256 위", make("pair", 1.0), "groupc_pca256"),
}
COMPLEXITY = {1: 1, 7: 1, 3: 2, 2: 2, 8: 2, 9: 2, 4: 2, 6: 3, 5: 3, 10: 4}


def main(argv):
    if not argv:
        raise SystemExit(__doc__)
    cx = L.Ctx()
    if argv[0] == "controls":
        n = int(argv[1])
        name, fit, kind = ATTEMPTS[n]
        L.controls(cx, METHOD, n, fit, kind)
        return
    todo = sorted(ATTEMPTS) if argv == ["all"] else [int(a) for a in argv]
    for n in todo:
        name, fit, kind = ATTEMPTS[n]
        L.attempt(cx, METHOD, n, name, fit, kind)
    L.log("DONE")


if __name__ == "__main__":
    main(sys.argv[1:])
