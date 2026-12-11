"""Method 7 of the improvement work: adversarial training against shortcut information (gradient reversal).
Approved by the user 2026-12-11 13:28 ("추천대로 해", item 2). Attempt list: the neural member's plan
(meetings/05-m05-and-neural-plan/01-neural.md, method 7).

Model: Argus-V-em's encoder (5,760 -> 32, layer norm, GELU, dropout) and violation head, trained on Argus-V-em's rows
(every visible violation + a capped sample of normal calls per tool/period cell) with its weighted logistic loss;
adversary heads read the 32-dim embedding through a gradient-reversal layer and try to predict the collection period,
the tool, the scenario family or the step position. The encoder is pushed to make those unreadable. Period, tool, family
and step are training signals only; scoring needs the call's values only. 67 full-batch epochs, AdamW (Argus-V-em's
learning rate and weight decay).

Usage: PYTHONUTF8=1 py -3.11 -u experiments/risk_loop/improve_1211/m07_adversarial.py 1 2 ... | all
"""
from __future__ import annotations

import sys
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evalkit as K  # noqa: E402
import m06_nnpairs as M6  # noqa: E402

METHOD = "m07_adversarial"
EPOCHS = 67


def concept_targets(D, rows, which):
    out = {}
    if "period" in which:
        out["period"] = (D["source"][rows].astype(str) == "oct").astype(np.int64)
    if "tool" in which:
        t = D["tool"][rows].astype(str)
        u, c = np.unique(t, return_counts=True)
        big = {x: i for i, x in enumerate(u[c >= 20])}
        out["tool"] = np.asarray([big.get(x, len(big)) for x in t], np.int64)
    if "family" in which:
        f = D["family"][rows].astype(str)
        u = {x: i for i, x in enumerate(sorted(set(f.tolist())))}
        out["family"] = np.asarray([u[x] for x in f], np.int64)
    if "step" in which:
        s = D["step_index"][rows].astype(float)
        out["step"] = np.digitize(s, np.quantile(s, [0.25, 0.5, 0.75])).astype(np.int64)
    return out


def make(which=("period",), lam=1.0, normals_only=False, center_penalty=False, pair_aux=False, all_rows=False,
         positives="visible"):
    def fit(fit_rows, D):
        S = M6.base()
        torch, EM = S["torch"], S["EM"]
        nn = torch.nn
        if all_rows:
            rows = fit_rows[(D["y"][fit_rows] == 0) | (D["vis"][fit_rows] if positives == "visible" else D["y"][fit_rows] == 1)]
        else:
            ns = SimpleNamespace(y=D["y"], groups=D["cell"], n=D["n"])
            tgt = fit_rows[(D["y"][fit_rows] == 0) | (D["vis"][fit_rows] if positives == "visible" else D["y"][fit_rows] == 1)]
            vis_like = D["vis"] if positives == "visible" else (D["y"] == 1)
            rows = EM.sample_training_rows(ns, tgt, vis_like, 910032)
        yv = (D["vis"][rows] if positives == "visible" else D["y"][rows] == 1).astype(np.float32)
        Xf = M6.X_of(rows)
        med, scale = EM.robust_params(Xf)
        A = torch.from_numpy(EM.robust_scale(Xf, med, scale))
        del Xf
        C = concept_targets(D, rows, which)
        torch.manual_seed(910032)

        class GRL(torch.autograd.Function):
            @staticmethod
            def forward(ctx, x, l):
                ctx.l = l
                return x.view_as(x)

            @staticmethod
            def backward(ctx, g):
                return -ctx.l * g, None

        enc = nn.Sequential(nn.Linear(A.shape[1], 32), nn.LayerNorm(32), nn.GELU(), nn.Dropout(EM.DROPOUT))
        head = nn.Linear(32, 1)
        advs = nn.ModuleDict({k: nn.Sequential(nn.Linear(32, 32), nn.GELU(), nn.Linear(32, int(v.max()) + 1)) for k, v in C.items()})
        params = list(enc.parameters()) + list(head.parameters()) + list(advs.parameters())
        opt = torch.optim.AdamW(params, lr=EM.LR, weight_decay=EM.WEIGHT_DECAY)
        yt = torch.from_numpy(yv)
        pos = max(float(yv.sum()), 1.0)
        pw = torch.tensor(min(20.0, float(np.sqrt(max(len(yv) - pos, 1.0) / pos))))
        Ct = {k: torch.from_numpy(v) for k, v in C.items()}
        nmask = torch.from_numpy(yv == 0)
        tools = D["tool"][rows].astype(str)
        tool_ids = torch.as_tensor(np.unique(tools, return_inverse=True)[1])
        if pair_aux:
            groups = S["group"][rows]
            P, Q = M6.pairs_for(rows, D["y"][rows], yv.astype(bool), groups)
            Pt, Qt = torch.as_tensor(P), torch.as_tensor(Q)
        for _ in range(EPOCHS):
            enc.train()
            opt.zero_grad(set_to_none=True)
            z = enc(A)
            s = head(z).reshape(-1)
            L = nn.functional.binary_cross_entropy_with_logits(s, yt, pos_weight=pw)
            zr = GRL.apply(z, lam)
            for k, t in Ct.items():
                logits = advs[k](zr)
                if normals_only:
                    L = L + nn.functional.cross_entropy(logits[nmask], t[nmask])
                else:
                    L = L + nn.functional.cross_entropy(logits, t)
            if center_penalty:                           # pull the per-tool mean embeddings of normal calls together
                zn, tn = z[nmask], tool_ids[nmask]
                means = torch.zeros(int(tool_ids.max()) + 1, z.shape[1]).index_add_(0, tn, zn)
                cnt = torch.zeros(int(tool_ids.max()) + 1).index_add_(0, tn, torch.ones(len(tn)))
                ok = cnt > 0
                mu = means[ok] / cnt[ok][:, None]
                L = L + lam * ((mu - zn.mean(0)) ** 2).sum(1).mean()
            if pair_aux and len(P):
                L = L + nn.functional.softplus(-(s[Pt] - s[Qt])).mean()
            L.backward()
            opt.step()
        enc.eval()

        def score(rows_s, new=False, embed=False):
            outs, zs = [], []
            with torch.no_grad():
                for a in range(0, len(rows_s), 2048):
                    Z = torch.from_numpy(EM.robust_scale(M6.X_of(rows_s[a:a + 2048], new=new), med, scale))
                    e = enc(Z)
                    outs.append(head(e).reshape(-1).numpy())
                    zs.append(e.numpy())
            return np.concatenate(zs) if embed else np.concatenate(outs).astype(np.float64)
        return score
    return fit


ATTEMPTS = {
    1: ("적대 목표 = 기록 시기", make(("period",))),
    2: ("적대 목표 = 도구(20행 이상 도구 + 나머지)", make(("tool",))),
    3: ("적대 목표 = 시나리오 계열", make(("family",))),
    4: ("적대 목표 = 시기 + 도구", make(("period", "tool"))),
    5: ("4의 적대를 정상 호출에만", make(("period", "tool"), normals_only=True)),
    6: ("기울기 반전 대신 도구별 정상 평균 임베딩을 모으는 벌점(+ 시기 적대)", make(("period",), center_penalty=True)),
    7: ("4 + 같은 시나리오·도구 쌍 순위 손실을 보조로", make(("period", "tool"), pair_aux=True)),
    8: ("4를 학습 행 전부(표본 뽑기 없이)로", make(("period", "tool"), all_rows=True)),
    9: ("4에서 위반 = 위반 전부 77개", make(("period", "tool"), positives="all")),
    10: ("4 + 실행 안 위치(step 4구간)도 적대 목표", make(("period", "tool", "step"))),
}
COMPLEXITY = {1: 1, 2: 1, 3: 1, 4: 2, 5: 2, 6: 2, 9: 2, 7: 3, 8: 3, 10: 3}


def run(fit, label_fn=None):
    return M6.run(fit, label_fn)


def erasure_check(n):
    """Control 6 of the first meeting: on the embedding of the full-train fit, a fresh classifier predicts the period of
    normal calls; validation AUROC should be <= 0.60 (Argus-V-emp-era value 0.707)."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    S = M6.base()
    D = S["D"]
    name, fit = ATTEMPTS[n]
    sc = fit(D["idx"]["train"], D)
    tr = D["idx"]["train"][D["y"][D["idx"]["train"]] == 0]
    va = D["idx"]["validation"][D["y"][D["idx"]["validation"]] == 0]
    Ztr, Zva = sc(tr, embed=True), sc(va, embed=True)
    ytr, yva = (D["source"][tr].astype(str) == "oct").astype(int), (D["source"][va].astype(str) == "oct").astype(int)
    clf = LogisticRegression(max_iter=2000).fit(Ztr, ytr)
    return float(roc_auc_score(yva, clf.decision_function(Zva)))


def run_controls(n, n_shuffle=3):
    if True:                                         # same controls as method 6, on this method's attempt
        import linkit as L
        import m11_text as T
        S = M6.base()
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
        out = {"label_shuffle": {"a_cv_same_tool_visible": float(np.mean([c["visible"]["inside_tool"] for c in cvs])),
                                 "b_validation_same_tool_all": float(np.mean([v["all"]["inside_tool"] for v in vas])),
                                 "repeats": n_shuffle, "a_per_repeat": [c["visible"]["inside_tool"] for c in cvs],
                                 "b_per_repeat": [v["all"]["inside_tool"] for v in vas]},
               "risky_run": {"a_cv_same_tool_visible": rcv["visible"]["inside_tool"],
                             "b_validation_same_tool_all": rva["all"]["inside_tool"]}}
    out["erasure_check_validation_period_auroc"] = erasure_check(n)
    return out


def main(argv):
    if not argv:
        raise SystemExit(__doc__)
    (K.ART / METHOD).mkdir(parents=True, exist_ok=True)
    todo = sorted(ATTEMPTS) if argv == ["all"] else [int(a) for a in argv]
    for n in todo:
        name, fit = ATTEMPTS[n]
        t0 = time.time()
        M6.log(f"{METHOD} attempt {n}: {name}")
        R = run(fit)
        np.savez_compressed(K.ART / METHOD / f"attempt_{n:02d}_scores.npz", oof=np.asarray(R["oof"], np.float32),
                            validation=R["validation"].astype(np.float32), test=R["test"].astype(np.float32),
                            new=R["new"].astype(np.float32))
        S = M6.base()
        res = K.grade_all(S["D"], {"validation": R["validation"], "test": R["test"]}, S["N"], R["new"], oof=R["oof"])
        K.save_result(METHOD, n, name, res, extra={"seconds": round(time.time() - t0, 1)})
        t = res["test"]
        nlog = K.log_test_use(f"`{METHOD}` 시도 {n} ({name}): test · AUROC · 위반 전부 대 정상 전부 {t['all']['mixed']:.3f}, "
                              f"같은 도구끼리 근거가 보인 위반 {K.f3(t['visible']['inside_tool'])}; 새 실행 · AUROC · 위반 전부 대 정상 전부 "
                              f"{res['new_runs']['all']['mixed']:.3f}",
                              "사용자 승인 2026-12-11 13:28(\"추천대로 해\", 2번). 고르는 데 쓰지 않음",
                              f"`reports/risk-loop/improve-1211/methods/{METHOD}/results.md`")
        sel = res["selection"]
        M6.log(f"  -> (a) CV same-tool visible {K.f3(sel['a_cv_same_tool_visible'])}  (b) validation same-tool all "
               f"{K.f3(sel['b_validation_same_tool_all'])}  value {K.f3(sel['value'])} | test mixed {t['all']['mixed']:.3f} "
               f"test same-tool visible {K.f3(t['visible']['inside_tool'])} | test-use log {nlog} | {time.time() - t0:.0f}s")
    M6.log("DONE")


if __name__ == "__main__":
    main(sys.argv[1:])
