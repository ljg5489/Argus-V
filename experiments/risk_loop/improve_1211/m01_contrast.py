"""Method 1 of the improvement work: within-group contrast direction in closed form (and its kernel versions).
Approved by the user 2026-12-11 13:28 ("추천대로 해", item 2). Proposal: meetings/01-kickoff/01-linear-classical.md
method 1; the user's direction of 13:28 ("최대한 분석 모델을 변경하면서") moved five of the ten attempts to different
model types (1-5) and kept five data-handling changes of the base model (6-10). The list is fixed before any attempt runs.

A "group" is the same scenario and tool (attempt 8: the same tool name). For every visible violation of a training
fold: its features minus the mean of the normal calls of its group; the direction is the mean of these differences.
Tool, scenario, period and family only build the groups at training time; a score is w . x (no group at scoring time).

Usage: PYTHONUTF8=1 py -3.11 -u experiments/risk_loop/improve_1211/m01_contrast.py 1 2 3 ... | all | controls N
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import linkit as L  # noqa: E402

METHOD = "m01_contrast"


def group_stats(Ef, meta, pos="visible", group="group_st", dedup=False, equal_groups=False):
    """(d, R): mean within-group difference "violation - normal mean of its group", and the residuals of every normal
    call from its group's normal mean (groups with >= 2 normal calls)."""
    y, vis, g = meta["y"], meta["vis"], meta[group]
    P = vis.astype(bool) if pos == "visible" else (y == 1)
    normal = y == 0
    diffs, wts = [], []
    for grp in np.unique(g[P]):
        nm = normal & (g == grp)
        if not nm.any():
            continue
        idx = np.flatnonzero(P & (g == grp))
        if dedup:
            _, first = np.unique(meta["hash"][idx], return_index=True)
            idx = idx[np.sort(first)]
        dd = Ef[idx] - Ef[nm].mean(0)
        diffs.append(dd)
        wts.append(np.full(len(idx), 1.0 / len(idx) if equal_groups else 1.0))
    if not diffs:
        return None, None
    Dm, W = np.vstack(diffs), np.concatenate(wts)
    d = (W[:, None] * Dm).sum(0) / W.sum()
    gn = g[normal]
    En = Ef[normal].astype(np.float64)
    u, inv, cnt = np.unique(gn, return_inverse=True, return_counts=True)
    sums = np.zeros((len(u), Ef.shape[1]))
    np.add.at(sums, inv, En)
    R = En - sums[inv] / cnt[inv][:, None]
    R = R[cnt[inv] >= 2]
    return d, R


def lw_solve(R, d):
    from sklearn.covariance import LedoitWolf
    S = LedoitWolf(assume_centered=True).fit(R).covariance_
    return np.linalg.solve(S, d)


def linear_scorer(w):
    w = np.asarray(w, dtype=np.float64)
    return lambda E: np.asarray(E, dtype=np.float64) @ w


def zero_scorer(E):
    return np.zeros(len(E))


def fit_meandiff(**kw):
    def fit(Ef, meta):
        d, _ = group_stats(Ef, meta, **kw)
        return zero_scorer if d is None else linear_scorer(d)
    return fit


def fit_lda(**kw):
    def fit(Ef, meta):
        d, R = group_stats(Ef, meta, **kw)
        return zero_scorer if d is None else linear_scorer(lw_solve(R, d))
    return fit


def fit_ridge_within():
    """Group-centred ridge regression of "visible violation" on the features (all normal calls + visible violations);
    the ridge strength by generalised cross-validation on the fold's own rows."""
    from sklearn.linear_model import RidgeCV

    def fit(Ef, meta):
        keep = (meta["y"] == 0) | meta["vis"]
        X = Ef[keep].astype(np.float64)
        t = meta["vis"][keep].astype(np.float64)
        g = meta["group_st"][keep]
        u, inv, cnt = np.unique(g, return_inverse=True, return_counts=True)
        sx = np.zeros((len(u), X.shape[1]))
        np.add.at(sx, inv, X)
        st = np.bincount(inv, weights=t, minlength=len(u))
        X -= sx[inv] / cnt[inv][:, None]
        t -= st[inv] / cnt[inv]
        r = RidgeCV(alphas=np.logspace(0, 5, 11), fit_intercept=False).fit(X, t)
        return linear_scorer(r.coef_)
    return fit


def _bandwidth(Ef, rng):
    i, j = rng.integers(0, len(Ef), 2000), rng.integers(0, len(Ef), 2000)
    dist = np.linalg.norm(Ef[i].astype(np.float64) - Ef[j], axis=1)
    return float(np.median(dist[dist > 0]))


def _rbf(A, B, gamma):
    A, B = np.asarray(A, np.float64), np.asarray(B, np.float64)
    d2 = (A * A).sum(1)[:, None] + (B * B).sum(1)[None, :] - 2 * A @ B.T
    return np.exp(-gamma * np.maximum(d2, 0))


def fit_kernel_witness():
    """Kernel version of the mean pair difference: f(x) = mean over visible violations i of
    [k(x, v_i) - mean k(x, normal calls of i's group)], RBF kernel, bandwidth = median distance of the fold's rows."""
    def fit(Ef, meta):
        rng = np.random.default_rng(0)
        gamma = 1.0 / (2 * _bandwidth(Ef, rng) ** 2)
        y, vis, g = meta["y"], meta["vis"], meta["group_st"]
        normal = y == 0
        w = {}
        groups = [grp for grp in np.unique(g[vis]) if (normal & (g == grp)).any()]
        npos = sum(int((vis & (g == grp)).sum()) for grp in groups)
        if not npos:
            return zero_scorer
        for grp in groups:
            pi = np.flatnonzero(vis & (g == grp))
            ni = np.flatnonzero(normal & (g == grp))
            for i in pi:
                w[i] = w.get(i, 0.0) + 1.0 / npos
            for j in ni:
                w[j] = w.get(j, 0.0) - len(pi) / (npos * len(ni))
        idx = np.asarray(sorted(w))
        a = np.asarray([w[i] for i in idx])
        Z = Ef[idx].astype(np.float64)

        def score(E):
            out = np.empty(len(E))
            for k in range(0, len(E), 2048):
                out[k:k + 2048] = _rbf(E[k:k + 2048], Z, gamma) @ a
            return out
        return score
    return fit


def fit_kernel_lda(n_land=1000):
    """Nystroem RBF features (1,000 landmarks drawn from the fold's rows, seed 0) -> the shrunk within-group LDA."""
    def fit(Ef, meta):
        rng = np.random.default_rng(0)
        gamma = 1.0 / (2 * _bandwidth(Ef, rng) ** 2)
        land = Ef[rng.choice(len(Ef), size=min(n_land, len(Ef)), replace=False)].astype(np.float64)
        lam, U = np.linalg.eigh(_rbf(land, land, gamma))
        keep = lam > 1e-8 * lam.max()
        M = U[:, keep] / np.sqrt(lam[keep])

        def phi(E):
            out = np.empty((len(E), M.shape[1]))
            for k in range(0, len(E), 2048):
                out[k:k + 2048] = _rbf(E[k:k + 2048], land, gamma) @ M
            return out
        Pf = phi(Ef)
        d, R = group_stats(Pf, meta)
        if d is None:
            return zero_scorer
        w = lw_solve(R, d)
        return lambda E: phi(E) @ w
    return fit


ATTEMPTS = {
    1: ("짝 평균 차이 방향, 보정 없음 (가장 단순한 모델)", fit_meandiff(), "robust_pca256"),
    2: ("수축 선형 판별: 짝 평균 차이 + 묶음 안 정상 흔들림 보정 (Ledoit–Wolf) — 기준 설정", fit_lda(), "robust_pca256"),
    3: ("묶음 안 능형 회귀 (묶음 평균을 뺀 호출로 위반 여부를 회귀)", fit_ridge_within(), "robust_pca256"),
    4: ("커널 증거 함수 (RBF, 짝 평균 차이의 비선형판)", fit_kernel_witness(), "robust_pca256"),
    5: ("커널 판별 (Nyström RBF 1,000개 + 수축 선형 판별)", fit_kernel_lda(), "robust_pca256"),
    6: ("2 + 묶음 안 변화로 계산한 PCA 256", fit_lda(), "groupc_pca256"),
    7: ("2 + PCA 없이 층마다 2,880차원", fit_lda(), "robust_full"),
    8: ("2 + 묶음 = 도구 이름 (시나리오를 넘어 비교)", fit_lda(group="tool"), "robust_pca256"),
    9: ("2 + 위반 = 위반 전부 77개", fit_lda(pos="all"), "robust_pca256"),
    10: ("2 + 복제 행 합치기 + 묶음마다 같은 비중", fit_lda(dedup=True, equal_groups=True), "robust_pca256"),
}


# smaller = simpler (preprocessing and model size); used only to break ties within 0.01 of the choosing value
COMPLEXITY = {1: 1, 2: 2, 3: 2, 8: 2, 9: 2, 10: 2, 6: 3, 7: 4, 4: 5, 5: 6}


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
