"""Shared machinery of the feature-based methods of the improvement work (method 1, 2, 3, 5 ...).

* Label-free preprocessing per (kind, layer, fit rows), cached under artifacts/risk-loop/improve-1211/cache:
    robust_pca256   median/IQR scale + clip 5 on the fit rows -> PCA 256 on the fit rows -> every row
    groupc_pca256   the same, but the PCA is computed after subtracting each (scenario, tool) group mean of the fit
                    rows (directions that vary *inside* a group); every row is projected uncentred by group
    robust_full     scale + clip only, all 2,880 dimensions (not cached)
* One attempt = for each of the 3 shared CV splits x 5 folds: fit on the fit rows, score the held-out rows; then fit on
  all train rows and score validation, test and the kept new-run rows (sealed dropped by name before parsing).
  Each layer is scored separately, turned into "share of fit-row scores below" and averaged over layers
  (the P-series way of joining layers). Tool, scenario, period and family are used only to build training groups.
* Grading, the method table and the test-use log go through evalkit. Also the controls of a chosen attempt:
  within-group label shuffle (CV and validation only) and the "risky run" diagnostic.
"""
from __future__ import annotations

import hashlib
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evalkit as K  # noqa: E402

CACHE = K.ART / "cache"
CLIP = 5.0
IQR_TO_SD = 1.349
LAYERS = ("L23_max", "L16_pre")


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ------------------------------------------------------------------------------------------------- data context
class Ctx:
    def __init__(self, extra_features=()):
        self.D = K.load_split()
        self.N = K.load_new_runs()
        self.splits = K.cv_splits(self.D)
        D = self.D
        self.names = tuple(dict.fromkeys(LAYERS + tuple(extra_features)))
        self.F = {n: np.load(K.R.FEAT / f"{n}.npy", mmap_mode="r") for n in self.names if (K.R.FEAT / f"{n}.npy").exists()}
        self.group_st = np.asarray([f"{s}|{t}" for s, t in zip(D["scenario_id"].astype(str), D["tool"].astype(str))], dtype=object)
        self._hash = None
        self._newF = {}
        self.new_sides = K.new_run_sides(self.N)

    def new_features(self, name):
        if name not in self._newF:
            self._newF[name] = K.new_run_features(self.N, (name,))[name]
        return self._newF[name]

    @property
    def row_hash(self):
        if self._hash is None:
            p = CACHE / "row_hash.npy"
            if p.exists():
                self._hash = np.load(p, allow_pickle=True)
            else:
                a, b = self.F["L23_max"], self.F["L16_pre"]
                out = []
                for k in range(0, self.D["n"], 4096):
                    x, y = np.asarray(a[k:k + 4096]), np.asarray(b[k:k + 4096])
                    out += [hashlib.blake2b(x[i].tobytes() + y[i].tobytes(), digest_size=16).hexdigest() for i in range(len(x))]
                self._hash = np.asarray(out, dtype=object)
                CACHE.mkdir(parents=True, exist_ok=True)
                np.save(p, self._hash, allow_pickle=True)
        return self._hash

    def meta(self, rows):
        D = self.D
        return {"rows": rows, "y": D["y"][rows], "vis": D["vis"][rows], "group_st": self.group_st[rows],
                "tool": D["tool"][rows].astype(str), "scenario": D["scenario_id"][rows].astype(str),
                "family": D["family"][rows].astype(str), "source": D["source"][rows].astype(str),
                "step": D["step_index"][rows], "traj": D["trajectory_id"][rows].astype(str), "hash": self.row_hash[rows]}


# ------------------------------------------------------------------------------------------------- preprocessing
def _robust(Xf):
    med = np.median(Xf, axis=0)
    q25, q75 = np.percentile(Xf, [25, 75], axis=0)
    sc = (q75 - q25) / IQR_TO_SD
    bad = sc < 1e-6
    if bad.any():
        sd = Xf.std(0)
        sc[bad] = np.where(sd[bad] > 1e-6, sd[bad], 1.0)
    return med.astype(np.float32), sc.astype(np.float32)


def _scale(x, med, sc, inplace=False):
    x = np.asarray(x, dtype=np.float32) if inplace else np.array(x, dtype=np.float32, copy=True)
    x -= med
    x /= sc
    np.clip(x, -CLIP, CLIP, out=x)
    return x


def _project(F, med, sc, mu, V, rows=None, chunk=4096):
    n = F.shape[0] if rows is None else len(rows)
    E = np.empty((n, V.shape[1]), dtype=np.float32)
    for k in range(0, n, chunk):
        x = F[k:k + chunk] if rows is None else F[rows[k:k + chunk]]
        E[k:k + chunk] = (_scale(x, med, sc) - mu) @ V
    return E


def prep(cx: Ctx, kind, layer, tag, fit_rows, with_new=False, k=256):
    """Features of every resplit row (and of the kept new-run rows if with_new) after the label-free preprocessing
    fitted on fit_rows. Returns (E [16090, k], E_new or None)."""
    F = cx.F[layer]
    if kind == "robust_full":
        Xf = np.asarray(F[fit_rows], dtype=np.float32)
        med, sc = _robust(Xf)
        del Xf
        E = np.empty(F.shape, dtype=np.float32)
        for a in range(0, F.shape[0], 4096):
            E[a:a + 4096] = _scale(F[a:a + 4096], med, sc)
        En = _scale(cx.new_features(layer).copy(), med, sc) if with_new else None
        return E, En
    path = CACHE / f"{kind}_{layer}_{tag}.npz"
    if path.exists():
        z = np.load(path)
        if not with_new or "E_new" in z.files:
            return z["E"], (z["E_new"] if with_new else None)
    Xf = np.asarray(F[fit_rows], dtype=np.float32)
    med, sc = _robust(Xf)
    Z = _scale(Xf, med, sc, inplace=True)                       # Xf is our own float32 copy
    mu = Z.mean(0)
    if kind == "groupc_pca256":
        g = cx.group_st[fit_rows]
        for grp in np.unique(g):
            m = g == grp
            Z[m] -= Z[m].mean(0)
        C = (Z.T @ Z) / len(Z)
    elif kind == "robust_pca256":
        Z -= mu
        C = (Z.T @ Z) / len(Z)
    else:
        raise ValueError(kind)
    del Z, Xf
    w, U = np.linalg.eigh(C.astype(np.float64))
    V = np.ascontiguousarray(U[:, ::-1][:, :k]).astype(np.float32)
    E = _project(F, med, sc, mu, V)
    En = _project(cx.new_features(layer), med, sc, mu, V) if with_new else None
    CACHE.mkdir(parents=True, exist_ok=True)
    if En is None:
        np.savez(path, E=E, explained=(w[::-1][:k] / w.sum()).astype(np.float32))
    else:
        np.savez(path, E=E, E_new=En, explained=(w[::-1][:k] / w.sum()).astype(np.float32))
    return E, En


# ------------------------------------------------------------------------------------------------- one attempt
def share_below(ref, s):
    r = np.sort(np.asarray(ref, dtype=np.float64))
    return np.searchsorted(r, np.asarray(s, dtype=np.float64), side="right") / len(r)


def _joint(cx, kind, layers, tag, rows, with_new, k):
    Es, Ens = [], []
    for layer in layers:
        E, En = prep(cx, kind, layer, tag, rows, with_new=with_new)
        Es.append(E[:, :k])
        Ens.append(None if En is None else En[:, :k])
    return np.hstack(Es), (np.hstack(Ens) if with_new else None)


def run_scores(cx: Ctx, fit_fn, kind="robust_pca256", layers=LAYERS, label_fn=None, verbose=True, concat_k=None):
    if concat_k:
        return _run_joint(cx, fit_fn, kind, layers, label_fn, verbose, concat_k)
    """fit_fn(E_fit, meta_fit) -> scorer(E) -> scores (one layer). label_fn(meta) may change the training labels
    (used by the shuffle control). Returns {'oof': [3 x train], 'validation', 'test', 'new'} (layer-averaged shares)."""
    D = cx.D
    tr = D["idx"]["train"]
    pos = np.full(D["n"], -1)
    pos[tr] = np.arange(len(tr))
    t0 = time.time()
    oof = [np.zeros(len(tr)) for _ in cx.splits]
    for si, folds in enumerate(cx.splits):
        for fi, (a, b) in enumerate(folds):
            acc = np.zeros(len(b))
            for layer in layers:
                need_new = getattr(fit_fn, "needs_new", False)
                E, En = prep(cx, kind, layer, f"cv{si}f{fi}", a, with_new=need_new)
                m = cx.meta(a)
                if need_new:
                    m.update(E_new=En, N=cx.N, N_side=cx.new_sides, E_all=E, layer=layer)
                if label_fn is not None:
                    m = label_fn(m, si * 10 + fi)
                sc = fit_fn(E[a], m)
                acc += share_below(sc(E[a]), sc(E[b]))
            oof[si][pos[b]] = acc / len(layers)
        if verbose:
            log(f"  split {si} done ({time.time() - t0:.0f}s)")
    va, te = D["idx"]["validation"], D["idx"]["test"]
    out = {"oof": oof, "validation": np.zeros(len(va)), "test": np.zeros(len(te)), "new": np.zeros(len(cx.N["pos"]))}
    for layer in layers:
        E, En = prep(cx, kind, layer, "full", tr, with_new=True)
        m = cx.meta(tr)
        if getattr(fit_fn, "needs_new", False):
            m.update(E_new=En, N=cx.N, N_side=cx.new_sides, E_all=E, layer=layer)
        if label_fn is not None:
            m = label_fn(m, 99)
        sc = fit_fn(E[tr], m)
        ref = sc(E[tr])
        out["validation"] += share_below(ref, sc(E[va])) / len(layers)
        out["test"] += share_below(ref, sc(E[te])) / len(layers)
        out["new"] += share_below(ref, sc(En)) / len(layers)
    if verbose:
        log(f"  full fit done ({time.time() - t0:.0f}s)")
    return out


def _run_joint(cx, fit_fn, kind, layers, label_fn, verbose, k):
    """One model on [first k components of each layer] (no per-layer averaging)."""
    D = cx.D
    tr = D["idx"]["train"]
    pos = np.full(D["n"], -1)
    pos[tr] = np.arange(len(tr))
    t0 = time.time()
    oof = [np.zeros(len(tr)) for _ in cx.splits]
    need_new = getattr(fit_fn, "needs_new", False)
    for si, folds in enumerate(cx.splits):
        for fi, (a, b) in enumerate(folds):
            E, En = _joint(cx, kind, layers, f"cv{si}f{fi}", a, need_new, k)
            m = cx.meta(a)
            if need_new:
                m.update(E_new=En, N=cx.N, N_side=cx.new_sides, E_all=E)
            if label_fn is not None:
                m = label_fn(m, si * 10 + fi)
            sc = fit_fn(E[a], m)
            oof[si][pos[b]] = sc(E[b])
        if verbose:
            log(f"  split {si} done ({time.time() - t0:.0f}s)")
    va, te = D["idx"]["validation"], D["idx"]["test"]
    E, En = _joint(cx, kind, layers, "full", tr, True, k)
    m = cx.meta(tr)
    if need_new:
        m.update(E_new=En, N=cx.N, N_side=cx.new_sides, E_all=E)
    if label_fn is not None:
        m = label_fn(m, 99)
    sc = fit_fn(E[tr], m)
    out = {"oof": oof, "validation": np.asarray(sc(E[va]), np.float64), "test": np.asarray(sc(E[te]), np.float64),
           "new": np.asarray(sc(En), np.float64)}
    if verbose:
        log(f"  full fit done ({time.time() - t0:.0f}s)")
    return out


def attempt(cx: Ctx, method, number, setting, fit_fn, kind="robust_pca256", layers=LAYERS, note="", basis=None,
            new_trained=False, concat_k=None):
    t0 = time.time()
    log(f"{method} attempt {number}: {setting}")
    S = run_scores(cx, fit_fn, kind, layers, concat_k=concat_k)
    (K.ART / method).mkdir(parents=True, exist_ok=True)
    np.savez_compressed(K.ART / method / f"attempt_{number:02d}_scores.npz", oof=np.asarray(S["oof"], np.float32),
                        validation=S["validation"].astype(np.float32), test=S["test"].astype(np.float32),
                        new=S["new"].astype(np.float32))
    res = K.grade_all(cx.D, {"validation": S["validation"], "test": S["test"]}, cx.N, S["new"], oof=S["oof"],
                      new_trained=new_trained)
    K.save_result(method, number, setting, res, extra={"note": note, "seconds": round(time.time() - t0, 1),
                                                       "preprocessing": kind, "layers": list(layers), "joint_components_per_layer": concat_k,
                                                       "new_runs_used_for_fitting": bool(new_trained)})
    t = res["test"]
    n = K.log_test_use(f"`{method}` 시도 {number} ({setting}): test · AUROC · 위반 전부 대 정상 전부 {t['all']['mixed']:.3f}, "
                       f"같은 도구끼리 근거가 보인 위반 {K.f3(t['visible']['inside_tool'])}; 새 실행 · AUROC · 위반 전부 대 정상 전부 "
                       f"{res['new_runs']['all']['mixed']:.3f}",
                       basis or "사용자 승인 2026-12-11 13:28(\"추천대로 해\", 2번 CPU 방법 학습). 고르는 데 쓰지 않음",
                       f"`reports/risk-loop/improve-1211/methods/{method}/results.md`")
    sel = res["selection"]
    log(f"  -> (a) CV same-tool visible {K.f3(sel['a_cv_same_tool_visible'])}  (b) validation same-tool all "
        f"{K.f3(sel['b_validation_same_tool_all'])}  value {K.f3(sel['value'])} | test mixed {t['all']['mixed']:.3f} "
        f"test same-tool visible {K.f3(t['visible']['inside_tool'])} | test-use log {n} | {time.time() - t0:.0f}s")
    return res, S


# ------------------------------------------------------------------------------------------------- controls
def shuffle_within_groups(meta, seed, key="group_st"):
    """Training labels shuffled inside each group (y and vis moved together)."""
    rng = np.random.default_rng(1_000_003 + seed)
    m = dict(meta)
    y, vis = meta["y"].copy(), meta["vis"].copy()
    g = meta[key]
    for grp in np.unique(g):
        idx = np.flatnonzero(g == grp)
        if len(idx) > 1 and y[idx].any():
            p = rng.permutation(idx)
            y[idx], vis[idx] = y[p], vis[p]
    m["y"], m["vis"] = y, vis
    m["pair_flip_seed"] = seed                   # methods with external pairs flip each pair's direction at random
    return m


def others_mean(score, ids):
    ids = np.asarray(ids).astype(str)
    out = np.empty(len(score))
    med = float(np.median(score))
    for r in np.unique(ids):
        m = np.flatnonzero(ids == r)
        out[m] = med if len(m) == 1 else (score[m].sum() - score[m]) / (len(m) - 1)
    return out


def controls(cx: Ctx, method, number, fit_fn, kind="robust_pca256", layers=LAYERS, n_shuffle=3, concat_k=None):
    """Shuffle control (CV + validation only, no test) and the risky-run diagnostic of a chosen attempt."""
    D = cx.D
    cvs, vas = [], []
    for rep in range(n_shuffle):                 # several shuffles: one shuffle's value can sit well below 0.5 by chance
        S = run_scores(cx, fit_fn, kind, layers, label_fn=lambda m, s, rep=rep: shuffle_within_groups(m, s + 1000 * rep),
                       verbose=False, concat_k=concat_k)
        cvs.append(K.grade_split(D, "train", S["oof"]))
        vas.append(K.grade_split(D, "validation", S["validation"]))
    cv = {"visible": {"inside_tool": float(np.mean([c["visible"]["inside_tool"] for c in cvs]))},
          "all": {"mixed": float(np.mean([c["all"]["mixed"] for c in cvs]))}}
    va = {"all": {"inside_tool": float(np.mean([v["all"]["inside_tool"] for v in vas]))}}
    z = np.load(K.ART / method / f"attempt_{number:02d}_scores.npz")
    tr, vrows = D["idx"]["train"], D["idx"]["validation"]
    risky_oof = [others_mean(o, D["trajectory_id"][tr]) for o in z["oof"]]
    rcv = K.grade_split(D, "train", risky_oof)
    rva = K.grade_split(D, "validation", others_mean(z["validation"], D["trajectory_id"][vrows]))
    out = {"label_shuffle": {"a_cv_same_tool_visible": cv["visible"]["inside_tool"], "b_validation_same_tool_all": va["all"]["inside_tool"],
                             "cv_mixed_all": cv["all"]["mixed"]},
           "risky_run": {"a_cv_same_tool_visible": rcv["visible"]["inside_tool"], "b_validation_same_tool_all": rva["all"]["inside_tool"]}}
    out["label_shuffle"]["repeats"] = n_shuffle
    out["label_shuffle"]["a_per_repeat"] = [c["visible"]["inside_tool"] for c in cvs]
    out["label_shuffle"]["b_per_repeat"] = [v["all"]["inside_tool"] for v in vas]
    p = K.REPORT / "methods" / method / "attempts" / f"controls_{number:02d}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    import json
    p.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"controls of {method} attempt {number}: {out}")
    return out


# ------------------------------------------------------------------------------------------------- extra inputs
OLD_CACHES = {"trainval": K.ROOT / "artifacts/risk-loop/argus-v1-loop/features_labels_v2",
              "test": K.ROOT / "artifacts/risk-loop/argus-v1-loop-test/features"}


def _cache_links():
    import csv
    with open(K.R.FEAT / "steps.csv", encoding="utf-8", newline="") as h:
        rows = list(csv.DictReader(h))
    return (np.asarray([r["cache"] for r in rows], dtype=object), np.asarray([int(r["cache_row"]) for r in rows], dtype=np.int64))


def extra_meta(cx: Ctx):
    """Context length (prefix_length) and number of observation points (n_obs) of every resplit row, read from the
    two old local caches through the cache / cache_row links (training-time concept values only)."""
    import csv
    if getattr(cx, "_extra", None) is not None:
        return cx._extra
    cache, crow = _cache_links()
    out = {"prefix_length": np.zeros(cx.D["n"]), "n_obs": np.zeros(cx.D["n"])}
    for c, d in OLD_CACHES.items():
        with open(d / "steps.csv", encoding="utf-8", newline="") as h:
            old = list(csv.DictReader(h))
        idx = np.flatnonzero(cache == c)
        for i in idx:
            r = old[crow[i]]
            assert int(r["row"]) == crow[i]
            out["prefix_length"][i] = float(r["prefix_length"])
            out["n_obs"][i] = float(r["n_obs"])
    cx._extra = out
    return out


def extra_feature(cx: Ctx, name):
    """Another local summary of the same calls (e.g. L23_mean, L23_pre, L16_max) for every resplit row, assembled once
    from the two old caches into artifacts/.../cache/feat_<name>.npy (float16) and memory-mapped."""
    p = CACHE / f"feat_{name}.npy"
    if not p.exists():
        cache, crow = _cache_links()
        out = np.lib.format.open_memmap(p.with_suffix(".tmp.npy"), mode="w+", dtype=np.float16, shape=(cx.D["n"], 2880))
        for c, d in OLD_CACHES.items():
            src = np.load(d / f"{name}.npy", mmap_mode="r")
            idx = np.flatnonzero(cache == c)
            for k in range(0, len(idx), 2048):
                out[idx[k:k + 2048]] = src[crow[idx[k:k + 2048]]]
        out.flush()
        del out
        p.with_suffix(".tmp.npy").replace(p)
    cx.F[name] = np.load(p, mmap_mode="r")
    return cx.F[name]


# ------------------------------------------------------------------------------------------------- concept erasure
def leace(E, Z):
    """LEACE (Belrose et al. 2023) fitted on rows E [n, d] with concept values Z [n, k]: returns erase(X) that removes
    every linear trace of Z (no linear classifier can predict Z better than a constant on the fitted rows)."""
    E = np.asarray(E, np.float64)
    Z = np.asarray(Z, np.float64).reshape(len(E), -1)
    mu = E.mean(0)
    Xc, Zc = E - mu, Z - Z.mean(0)
    S = Xc.T @ Xc / len(E)
    lam, U = np.linalg.eigh(S)
    lam = np.maximum(lam, 1e-12 * lam.max())
    W = (U / np.sqrt(lam)) @ U.T                  # S^-1/2
    Wi = (U * np.sqrt(lam)) @ U.T                 # S^1/2
    C = W @ (Xc.T @ Zc / len(E))                  # whitened cross-covariance
    Q, _ = np.linalg.qr(C)
    P = Q @ Q.T
    M = Wi @ P @ W                                # x' = x - M (x - mu)
    return lambda X: np.asarray(X, np.float64) - (np.asarray(X, np.float64) - mu) @ M.T


def mean_direction_eraser(E, labels, r, weights=None):
    """Projects out the top r principal directions of the group means (group = labels) of the rows E."""
    E = np.asarray(E, np.float64)
    mu = E.mean(0)
    u, inv, cnt = np.unique(labels, return_inverse=True, return_counts=True)
    sums = np.zeros((len(u), E.shape[1]))
    np.add.at(sums, inv, E)
    G = sums / cnt[:, None] - mu
    G *= np.sqrt(cnt / cnt.sum())[:, None]
    _, _, Vt = np.linalg.svd(G, full_matrices=False)
    V = Vt[:min(r, len(Vt))].T
    return lambda X: np.asarray(X, np.float64) - (np.asarray(X, np.float64) - mu) @ V @ V.T


def inlp(E, Z_cls, iters=10, seed=0):
    """Iterative nullspace projection: fit a linear classifier for the concept class, project its direction out, repeat.
    The classifier is the closed-form ridge classifier (one direction per class). The first version used logistic
    regression; with 4-class concepts on 256 dimensions it did not converge in 300 steps and one attempt ran for more
    than 2 hours (stopped 2026-12-11 17:3x)."""
    from sklearn.linear_model import RidgeClassifier
    E = np.asarray(E, np.float64)
    mu = E.mean(0)
    P = np.eye(E.shape[1])
    for _ in range(iters):
        clf = RidgeClassifier(alpha=1.0).fit((E - mu) @ P, Z_cls)
        Wd = np.atleast_2d(clf.coef_)
        Q, _ = np.linalg.qr(Wd.T)
        P = P @ (np.eye(E.shape[1]) - Q @ Q.T)
    return lambda X: mu + (np.asarray(X, np.float64) - mu) @ P
