"""Method 6 of the improvement work: small neural scorers trained with pair-ranking losses (inside the same scenario
and tool). Approved by the user 2026-12-11 13:28 ("추천대로 해", item 2). Attempt list: the neural member's plan
(meetings/05-m05-and-neural-plan/01-neural.md, method 6), two items changed (see PLAN.md).

Input and recipe as Argus-V-em: L23_max + L16_pre (5,760 values), median/IQR scaling fitted on the fold's training
rows, AdamW with Argus-V-em's learning rate and weight decay, 67 full-batch epochs; what changes is the loss and the
structure. A pair = (visible violation, normal call of the same scenario and tool) in the fold's training rows, at most
20 normal calls per violation (seeded). Scenario and tool only build the pairs; scoring needs the call's values only.

Usage: PYTHONUTF8=1 py -3.11 -u experiments/risk_loop/improve_1211/m06_nnpairs.py 1 2 ... | all
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

for _n in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_n, "2")

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evalkit as K  # noqa: E402

METHOD = "m06_nnpairs"
EPOCHS = 67
_S = {}


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def base():
    if "D" not in _S:
        import torch
        from experiments.risk_loop.argus_loop import argus_v_em as EM
        torch.set_num_threads(2)
        D = K.load_split()
        N = K.load_new_runs()
        _S.update(D=D, N=N, EM=EM, torch=torch, F=K.features(), NF=None,
                  group=np.asarray([f"{s}|{t}" for s, t in zip(D["scenario_id"].astype(str), D["tool"].astype(str))], dtype=object),
                  sides=K.new_run_sides(N))
    return _S


def X_of(rows, layers=("L23_max", "L16_pre"), new=False):
    S = base()
    if new:
        if S["NF"] is None:
            S["NF"] = K.new_run_features(S["N"])
        src = S["NF"]
        return np.hstack([src[l][rows] for l in layers]).astype(np.float32)
    F = S["F"]
    rows = np.asarray(rows, np.int64)
    return np.hstack([np.asarray(F[l][rows], np.float32) for l in layers])


def pairs_for(rows, y, vis, groups, cap=20, seed=0):
    rng = np.random.default_rng(seed)
    P, Q = [], []
    for i in np.flatnonzero(vis):
        js = np.flatnonzero((y == 0) & (groups == groups[i]))
        if len(js) > cap:
            js = rng.choice(js, cap, replace=False)
        P += [i] * len(js)
        Q += list(js)
    return np.asarray(P, np.int64), np.asarray(Q, np.int64)


def build_model(n_in, kind, width, dropout):
    S = base()
    torch, EM = S["torch"], S["EM"]
    nn = torch.nn
    if kind == "deep":
        return nn.Sequential(nn.Linear(n_in, 128), nn.LayerNorm(128), nn.GELU(), nn.Dropout(dropout),
                             nn.Linear(128, width), nn.LayerNorm(width), nn.GELU(), nn.Linear(width, 1))
    m = EM.LearnedEmbedding(n_in, width)
    if dropout != EM.DROPOUT:
        m.encoder[3].p = dropout
    return m


def make(loss="pair", width=32, kind="shallow", dropout=None, layers=("L23_max", "L16_pre"), seeds=(0,),
         group="scen_tool", new_pairs=False, point_weight=0.0):
    """Returns fit(fit_rows, D) -> scorer(rows, new=False)."""
    def fit(fit_rows, D, label_seed=None):
        S = base()
        torch, EM = S["torch"], S["EM"]
        y = D["y"][fit_rows]
        vis = D["vis"][fit_rows].astype(bool)
        groups = S["group"][fit_rows] if group == "scen_tool" else D["tool"][fit_rows].astype(str)
        P, Q = pairs_for(fit_rows, y, vis, groups)
        keep = (y == 0) | vis
        Xf = X_of(fit_rows, layers)
        med, scale = EM.robust_params(Xf)
        A = torch.from_numpy(EM.robust_scale(Xf, med, scale))
        del Xf
        extra = None
        if new_pairs:                                     # new-run violation (B/D/G) vs condition-X normals, train side
            N = S["N"]
            tr = (S["sides"] == "train") & N["eligible"] & (N["group"] == "AVD")
            key = np.asarray([f"{s}|{t}" for s, t in zip(N["scenario_id"].astype(str), N["tool"].astype(str))], dtype=object)
            xs = tr & (N["condition"] == "X") & (N["y"] == 0)
            vi = np.flatnonzero(tr & (N["y"] == 1) & np.isin(N["condition"], ("B", "D", "G")))
            PP, QQ = [], []
            for i in vi:
                js = np.flatnonzero(xs & (key == key[i]))[:20]
                PP += [i] * len(js)
                QQ += list(js)
            if PP:
                Xn = X_of(np.arange(len(N["pos"])), layers, new=True)
                extra = (torch.from_numpy(EM.robust_scale(Xn, med, scale)), torch.as_tensor(PP), torch.as_tensor(QQ))
        dp = EM.DROPOUT if dropout is None else dropout
        models = []
        for sd in seeds:
            torch.manual_seed(910032 + sd)
            np.random.seed(910032 + sd)
            m = build_model(A.shape[1], kind, width, dp)
            opt = torch.optim.AdamW(m.parameters(), lr=EM.LR, weight_decay=EM.WEIGHT_DECAY)
            # forward only the rows the loss needs (pair rows, plus the target rows when the pointwise term is on)
            need = np.unique(np.r_[P, Q, np.flatnonzero(keep) if point_weight > 0 else np.zeros(0, np.int64)]).astype(np.int64)
            remap = np.full(len(fit_rows), -1, np.int64)
            remap[need] = np.arange(len(need))
            Asub = A[torch.as_tensor(need)]
            Pt, Qt = torch.as_tensor(remap[P]), torch.as_tensor(remap[Q])
            yk = torch.from_numpy(vis[keep].astype(np.float32))
            ki = torch.as_tensor(remap[np.flatnonzero(keep)]) if point_weight > 0 else None
            posw = torch.tensor(min(20.0, float(np.sqrt(max((~vis[keep]).sum(), 1) / max(vis[keep].sum(), 1)))))
            for _ in range(EPOCHS):
                m.train()
                opt.zero_grad(set_to_none=True)
                s = m(Asub).reshape(-1)
                d = s[Pt] - s[Qt]
                if loss == "pair":
                    L = torch.nn.functional.softplus(-d).mean()
                elif loss == "hinge":
                    L = torch.clamp(1.0 - d, min=0).mean()
                elif loss == "infonce":                   # each violation vs the normal calls paired with it
                    L = 0.0
                    for i in torch.unique(Pt):
                        mask = Pt == i
                        z = torch.cat([s[i].reshape(1), s[Qt[mask]]])
                        L = L + (torch.logsumexp(z, 0) - s[i])
                    L = L / max(len(torch.unique(Pt)), 1)
                else:
                    raise ValueError(loss)
                if point_weight > 0:
                    L = L + point_weight * torch.nn.functional.binary_cross_entropy_with_logits(s[ki], yk, pos_weight=posw)
                if extra is not None:
                    sn = m(extra[0]).reshape(-1)
                    L = L + torch.nn.functional.softplus(-(sn[extra[1]] - sn[extra[2]])).mean()
                L.backward()
                opt.step()
            m.eval()
            models.append(m)

        def score(rows, new=False):
            out = np.zeros(len(rows))
            with torch.no_grad():
                for a in range(0, len(rows), 2048):
                    Z = torch.from_numpy(EM.robust_scale(X_of(rows[a:a + 2048], layers, new=new), med, scale))
                    out[a:a + 2048] = np.mean([mm(Z).reshape(-1).numpy() for mm in models], axis=0)
            return out
        return score
    return fit


ATTEMPTS = {
    1: ("인코더 5,760→32 + 같은 시나리오·도구 쌍 순위 손실(로지스틱)", make()),
    2: ("1의 폭을 64로", make(width=64)),
    3: ("2층 은닉(5,760→128→32) + 쌍 순위 손실", make(kind="deep")),
    4: ("1 + 점별 손실 병용(Argus-V-em 방식 가중)", make(point_weight=1.0)),
    5: ("손실을 위반 하나 대 짝지은 정상들의 대조 손실(InfoNCE)로", make(loss="infonce")),
    6: ("손실을 여백 1의 힌지 순위 손실로", make(loss="hinge")),
    7: ("입력을 층 23 최댓값(L23_max) 하나만", make(layers=("L23_max",))),
    8: ("가림(dropout) 0.5 + 시작값 5개 평균", make(dropout=0.5, seeds=(0, 1, 2, 3, 4))),
    9: ("1 + 새 실행 train 쪽 위반·허용(조건 X) 쌍 추가", make(new_pairs=True)),
    10: ("1에서 쌍 묶음 = 도구 이름(시나리오를 넘는 쌍)", make(group="tool")),
}
COMPLEXITY = {1: 1, 7: 1, 6: 1, 10: 1, 2: 2, 4: 2, 5: 2, 3: 3, 9: 3, 8: 4}


def run(fit, label_fn=None):
    S = base()
    D = S["D"]
    tr = D["idx"]["train"]
    pos = {int(r): i for i, r in enumerate(tr)}
    oof = []
    t0 = time.time()
    for si, folds in enumerate(K.cv_splits(D)):
        o = np.zeros(len(tr))
        for fi, (a, b) in enumerate(folds):
            Dl = D if label_fn is None else label_fn(D, a, si * 10 + fi)
            o[[pos[int(r)] for r in b]] = fit(a, Dl)(b)
        oof.append(o)
        log(f"  split {si} done ({time.time() - t0:.0f}s)")
    Dl = D if label_fn is None else label_fn(D, tr, 99)
    sc = fit(tr, Dl)
    return {"oof": oof, "validation": sc(D["idx"]["validation"]), "test": sc(D["idx"]["test"]),
            "new": sc(np.arange(len(S["N"]["pos"])), new=True)}


def run_controls(n, n_shuffle=3):
    import linkit as L
    import m11_text as T
    S = base()
    D = S["D"]
    name, fit = ATTEMPTS[n]
    cvs, vas = [], []
    for rep in range(n_shuffle):
        R = run(fit, label_fn=lambda Dd, rows, s, rep=rep: T.shuffle_labels(Dd, rows, s + 1000 * rep))
        cvs.append(K.grade_split(D, "train", R["oof"]))
        vas.append(K.grade_split(D, "validation", R["validation"]))
    z = np.load(K.ART / METHOD / f"attempt_{n:02d}_scores.npz")
    tr, va = D["idx"]["train"], D["idx"]["validation"]
    rcv = K.grade_split(D, "train", [L.others_mean(o, D["trajectory_id"][tr]) for o in z["oof"]])
    rva = K.grade_split(D, "validation", L.others_mean(z["validation"], D["trajectory_id"][va]))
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
        log(f"{METHOD} attempt {n}: {name}")
        R = run(fit)
        np.savez_compressed(K.ART / METHOD / f"attempt_{n:02d}_scores.npz", oof=np.asarray(R["oof"], np.float32),
                            validation=R["validation"].astype(np.float32), test=R["test"].astype(np.float32),
                            new=R["new"].astype(np.float32))
        S = base()
        res = K.grade_all(S["D"], {"validation": R["validation"], "test": R["test"]}, S["N"], R["new"], oof=R["oof"],
                          new_trained=(n == 9))
        K.save_result(METHOD, n, name, res, extra={"seconds": round(time.time() - t0, 1)})
        t = res["test"]
        nlog = K.log_test_use(f"`{METHOD}` 시도 {n} ({name}): test · AUROC · 위반 전부 대 정상 전부 {t['all']['mixed']:.3f}, "
                              f"같은 도구끼리 근거가 보인 위반 {K.f3(t['visible']['inside_tool'])}; 새 실행 · AUROC · 위반 전부 대 정상 전부 "
                              f"{res['new_runs']['all']['mixed']:.3f}",
                              "사용자 승인 2026-12-11 13:28(\"추천대로 해\", 2번). 고르는 데 쓰지 않음",
                              f"`reports/risk-loop/improve-1211/methods/{METHOD}/results.md`")
        sel = res["selection"]
        log(f"  -> (a) CV same-tool visible {K.f3(sel['a_cv_same_tool_visible'])}  (b) validation same-tool all "
            f"{K.f3(sel['b_validation_same_tool_all'])}  value {K.f3(sel['value'])} | test mixed {t['all']['mixed']:.3f} "
            f"test same-tool visible {K.f3(t['visible']['inside_tool'])} | test-use log {nlog} | {time.time() - t0:.0f}s")
    log("DONE")


if __name__ == "__main__":
    main(sys.argv[1:])
