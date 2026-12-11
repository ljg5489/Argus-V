"""Method 4 of the improvement work: the "forbidden" direction from the new runs' violation / allowed-twin pairs.
Approved by the user 2026-12-11 13:28 ("추천대로 해", items 2 and 4: new runs split by scenario 60/20/20, sealed kept).
Proposal: meetings/01-kickoff/01-linear-classical.md method 4.

A pair = (violation call of an AVD run under condition B, D or G; the normal calls of the same scenario and tool in the
condition-X run, where one fact differs and the same action is allowed). Only the new-run *train* side (60% of the
scenarios, committed split) gives pairs; the new runs are graded on the other 40% only. resplit-1117 is not used for
fitting in attempts 1-3, 5-7 and 9 (there its train rows are an extra evaluation), and is used in 4, 8 and 10.
Features: the resplit-train preprocessing of each fold (robust scale + PCA 256), applied to the new-run rows.
Sealed units are dropped by name before parsing (evalkit.load_new_runs).

Usage: PYTHONUTF8=1 py -3.11 -u experiments/risk_loop/improve_1211/m04_newpairs.py 1 2 ... | all | controls N
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import linkit as L  # noqa: E402
import m01_contrast as M1  # noqa: E402

METHOD = "m04_newpairs"
_KEY = {}


def _key(N):
    if "k" not in _KEY:
        _KEY["k"] = np.asarray([f"{s}|{t}" for s, t in zip(N["scenario_id"].astype(str), N["tool"].astype(str))], dtype=object)
    return _KEY["k"]


def new_pairs(meta, conds=("B", "D", "G"), same_step=False, with_cond=False):
    """(pair differences [P, k], residuals of the X calls from their scenario+tool mean) on the new-run train side."""
    N, side, En = meta["N"], meta["N_side"], np.asarray(meta["E_new"], np.float64)
    key = _key(N)
    tr = (side == "train") & N["eligible"] & (N["group"] == "AVD")
    viol = tr & (N["y"] == 1) & np.isin(N["condition"], conds)
    xs = tr & (N["condition"] == "X") & (N["y"] == 0)
    diffs, dconds = [], []
    for i in np.flatnonzero(viol):
        js = xs & (key == key[i])
        if same_step:
            js &= N["step_index"] == N["step_index"][i]
        if js.any():
            diffs.append(En[i] - En[js].mean(0))
            dconds.append(str(N["condition"][i]))
    if "pair_flip_seed" in meta and diffs:         # label-shuffle control: which side of a pair is the violation is random
        sgn = np.random.default_rng(7_000_003 + int(meta["pair_flip_seed"])).choice([-1.0, 1.0], size=len(diffs))
        diffs = [s * d for s, d in zip(sgn, diffs)]
    xi = np.flatnonzero(xs)
    u, inv, cnt = np.unique(key[xi], return_inverse=True, return_counts=True)
    sums = np.zeros((len(u), En.shape[1]))
    np.add.at(sums, inv, En[xi])
    R = (En[xi] - sums[inv] / cnt[inv][:, None])[cnt[inv] >= 2]
    if with_cond:
        return np.asarray(diffs), R, np.asarray(dconds, dtype=object)
    return np.asarray(diffs), R


def unit(v):
    return v / (np.linalg.norm(v) + 1e-12)


def make(model="meandiff", conds=("B", "D", "G"), same_step=False):
    def fit(Ef, meta):
        Dn, Rx = new_pairs(meta, conds, same_step)
        if len(Dn) == 0:
            return M1.zero_scorer
        d = Dn.mean(0)
        if model == "meandiff":
            w = d
        elif model == "lda_x":
            w = M1.lw_solve(Rx, d)
        elif model == "lda_resplit":
            _, R = M1.group_stats(Ef, meta)
            w = M1.lw_solve(R, d)
        elif model == "pairlogit":                       # discriminative pair model on the differences (linear RankNet)
            from sklearn.linear_model import LogisticRegression
            X = np.vstack([Dn, -Dn])
            t = np.r_[np.ones(len(Dn)), np.zeros(len(Dn))]
            w = LogisticRegression(C=0.05, fit_intercept=False, max_iter=3000).fit(X, t).coef_.ravel()
        elif model == "avg_m1":                          # this method's direction and method 1's, same weight
            w1 = M1.lw_solve(Rx, d)
            d1, R1 = M1.group_stats(Ef, meta)
            w2 = M1.lw_solve(R1, d1) if d1 is not None else np.zeros_like(w1)
            w = unit(w1) + unit(w2)
        elif model == "pooled":                          # method 1 base fitted on resplit groups + the new pairs
            y, vis, g = meta["y"], meta["vis"], meta["group_st"]
            diffs = []
            for grp in np.unique(g[vis]):
                nm = (y == 0) & (g == grp)
                if nm.any():
                    diffs.append(Ef[vis & (g == grp)].astype(np.float64) - Ef[nm].mean(0))
            allD = np.vstack(diffs + [Dn]) if diffs else Dn
            _, R = M1.group_stats(Ef, meta)
            w = M1.lw_solve(R, allD.mean(0))
        else:
            raise ValueError(model)
        return M1.linear_scorer(w)
    fit.needs_new = True
    return fit


def resplit_diffs(Ef, meta, dedup=False, equal_groups=False):
    """Method-1 style differences on the resplit fit rows: visible violation minus its (scenario, tool) normal mean."""
    y, vis, g = meta["y"], meta["vis"], meta["group_st"]
    diffs, wts = [], []
    for grp in np.unique(g[vis]):
        nm = (y == 0) & (g == grp)
        if not nm.any():
            continue
        idx = np.flatnonzero(vis & (g == grp))
        if dedup:
            _, first = np.unique(meta["hash"][idx], return_index=True)
            idx = idx[np.sort(first)]
        diffs.append(np.asarray(Ef[idx], np.float64) - np.asarray(Ef[nm], np.float64).mean(0))
        wts.append(np.full(len(idx), 1.0 / len(idx) if equal_groups else 1.0))
    return (np.vstack(diffs), np.concatenate(wts)) if diffs else (np.zeros((0, Ef.shape[1])), np.zeros(0))


def make2(model, conds=("B", "D", "G")):
    """Round 2 (attempts 11-20): separate the sources of the gain and vary how they are joined."""
    def fit(Ef, meta):
        _, Rr = M1.group_stats(Ef, meta)                       # resplit normal residuals (covariance of method 1)
        Dr, Wr = resplit_diffs(Ef, meta, dedup=(model == "pooled_dedup"), equal_groups=(model == "pooled_dedup"))
        Dn, Rx, cn = new_pairs(meta, conds, with_cond=True)
        if model == "resplit_only":
            w = M1.lw_solve(Rr, (Wr[:, None] * Dr).sum(0) / Wr.sum())
        elif model == "pairs_rcov":
            w = M1.lw_solve(Rr, Dn.mean(0))
        elif model in ("pooled", "pooled_dedup"):
            allD = np.vstack([Dr, Dn])
            allW = np.r_[Wr, np.ones(len(Dn))]
            w = M1.lw_solve(Rr, (allW[:, None] * allD).sum(0) / allW.sum())
        elif model == "pooled_equal":                          # the two sources weighted 1:1, whatever their sizes
            w = M1.lw_solve(Rr, 0.5 * ((Wr[:, None] * Dr).sum(0) / Wr.sum()) + 0.5 * Dn.mean(0))
        elif model == "pooled_typew":                          # condition-D pairs count twice
            pw = np.where(cn == "D", 2.0, 1.0)
            allD = np.vstack([Dr, Dn])
            allW = np.r_[Wr, pw]
            w = M1.lw_solve(Rr, (allW[:, None] * allD).sum(0) / allW.sum())
        elif model == "pooled_covmix":                         # covariance: resplit normals and X calls, averaged
            from sklearn.covariance import LedoitWolf
            S = 0.5 * LedoitWolf(assume_centered=True).fit(Rr).covariance_ + 0.5 * LedoitWolf(assume_centered=True).fit(Rx).covariance_
            allD = np.vstack([Dr, Dn])
            w = np.linalg.solve(S, allD.mean(0))
        elif model == "twoscore":                              # two directions, joined by a logistic fit on resplit rows
            from sklearn.linear_model import LogisticRegression
            w1 = M1.lw_solve(Rr, Dn.mean(0))
            w2 = M1.lw_solve(Rr, (Wr[:, None] * Dr).sum(0) / Wr.sum())
            keep = (meta["y"] == 0) | meta["vis"]
            Z = np.c_[np.asarray(Ef, np.float64)[keep] @ w1, np.asarray(Ef, np.float64)[keep] @ w2]
            mu, sd = Z.mean(0), Z.std(0) + 1e-9
            lr = LogisticRegression(C=1.0, class_weight="balanced").fit((Z - mu) / sd, meta["vis"][keep].astype(int))
            a = lr.coef_.ravel() / sd
            w = a[0] * w1 + a[1] * w2
        else:
            raise ValueError(model)
        return M1.linear_scorer(w)
    fit.needs_new = True
    return fit


LAY = ("L23_max", "L16_pre")
ATTEMPTS = {
    1: ("조건 D 위반 대 X 쌍만, 짝 평균 차이(보정 없음)", make("meandiff", ("D",)), "robust_pca256", LAY),
    2: ("조건 B·D·G 위반 모두 대 X 쌍, 짝 평균 차이", make("meandiff"), "robust_pca256", LAY),
    3: ("2 + 보정: 새 실행 조건 X 호출의 흔들림 공분산(수축 선형 판별)", make("lda_x"), "robust_pca256", LAY),
    4: ("2 + 보정: 새 분할 train 정상 호출의 묶음 안 흔들림 공분산", make("lda_resplit"), "robust_pca256", LAY),
    5: ("3을 입력 L23_mean + L23_pre로", make("lda_x"), "robust_pca256", ("L23_mean", "L23_pre")),
    6: ("쌍 차이 위 로지스틱 회귀(판별형 쌍 모델, 선형 RankNet)", make("pairlogit"), "robust_pca256", LAY),
    7: ("3을 입력 L16_mean + L23_mean(평균 풀링)으로", make("lda_x"), "robust_pca256", ("L16_mean", "L23_mean")),
    8: ("3의 방향과 방법 1 기준 설정 방향(새 분할 train)을 같은 비중으로 평균", make("avg_m1"), "robust_pca256", LAY),
    9: ("3을 같은 step 위치끼리 짝지은 쌍만으로", make("lda_x", same_step=True), "robust_pca256", LAY),
    10: ("새 실행 쌍 + 새 분할 train 묶음 대비를 합쳐 방법 1 기준 설정 그대로", make("pooled"), "robust_pca256", LAY),
}
ATTEMPTS.update({
    11: ("출처 가르기 ①: 새 분할 train 묶음 대비만(새 실행 안 씀)", make2("resplit_only"), "robust_pca256", LAY),
    12: ("출처 가르기 ②: 새 실행 조건 D·G 쌍만 + 새 분할 train 정상 공분산", make2("pairs_rcov", ("D", "G")), "robust_pca256", LAY),
    13: ("출처 가르기 ③: 둘 다(합침), 쌍은 조건 D·G만", make2("pooled", ("D", "G")), "robust_pca256", LAY),
    14: ("합침, 쌍은 조건 D만", make2("pooled", ("D",)), "robust_pca256", LAY),
    15: ("합침, 두 출처 비중 1:1 고정(조건 B·D·G 쌍)", make2("pooled_equal"), "robust_pca256", LAY),
    16: ("합침, 조건 D 쌍 비중 2배", make2("pooled_typew"), "robust_pca256", LAY),
    17: ("합침, 공분산 = 새 분할 정상과 새 실행 X 호출 공분산의 평균", make2("pooled_covmix"), "robust_pca256", LAY),
    18: ("합침을 입력 L16_mean + L23_mean(평균 풀링)으로", make2("pooled"), "robust_pca256", ("L16_mean", "L23_mean")),
    19: ("두 방향(새 실행 쌍 / 새 분할 대비) 점수를 새 분할 train 로지스틱으로 합침", make2("twoscore"), "robust_pca256", LAY),
    20: ("합침 + 새 분할 쪽 복제 합치기·묶음마다 같은 비중(방법 1 시도 10 설정)", make2("pooled_dedup"), "robust_pca256", LAY),
})
COMPLEXITY = {11: 2, 12: 2, 13: 3, 14: 3, 15: 3, 16: 3, 17: 3, 18: 4, 19: 4, 20: 3, 1: 1, 2: 1, 9: 2, 3: 2, 4: 2, 6: 3, 8: 3, 10: 3, 5: 4, 7: 4}


def prepare(cx):
    for name in ("L23_mean", "L23_pre", "L16_mean"):
        L.extra_feature(cx, name)


def main(argv):
    if not argv:
        raise SystemExit(__doc__)
    cx = L.Ctx()
    prepare(cx)
    if argv[0] == "controls":
        n = int(argv[1])
        name, fit, kind, lay = ATTEMPTS[n]
        L.controls(cx, METHOD, n, fit, kind, lay)
        return
    todo = sorted(ATTEMPTS) if argv == ["all"] else [int(a) for a in argv]
    for n in todo:
        name, fit, kind, lay = ATTEMPTS[n]
        L.attempt(cx, METHOD, n, name, fit, kind, lay, new_trained=True)
    L.log("DONE")


if __name__ == "__main__":
    main(sys.argv[1:])
