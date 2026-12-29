"""Argus-V-emp inside its stages: one figure per stage, not only the results (matplotlib). Trains no detector.

User request 2026-12-14 ("응 다 그려 줘"): draw what each stage of Argus-V-emp does inside — the input, the 36 Argus-V-em
networks, the two Argus-V-p settings and the mixing step.

Read only:
  artifacts/risk-loop/resplit-1117/features/{L23_max,L16_pre}.npy, steps.csv   16,090 judged calls (no sealed run: checked)
  artifacts/risk-loop/resplit-1117/argus_v_emp/                                the model files (argus_v_emp_model.EmpModel)
  artifacts/risk-loop/resplit-1117/run01/em/<model>.npz                        the rows each Argus-V-em network learned from
  artifacts/risk-loop/argus-v1-loop/obs_cache/                                 values per observation point, 512 numbers per
                                                                               layer (old train / validation runs only)
  artifacts/risk-loop/argus-v1-loop{,-test}/features*/steps.csv                number of observation points of every step
Computed for display only, without labels: PCA (50 axes) + t-SNE of the inputs (PCA fitted on train rows), and the widest
direction of an embedding across its score axis (fitted on the rows the network learned from). All scores are recomputed
from the model files and checked against the saved Argus-V-emp scores. Test rows are drawn, but nothing is chosen with them.

 01 input map (t-SNE): violation / normal, and the collection period (October / November)
 02 observation points: where values are recorded in a step; x23 = maximum over them, x16 = the pre-action point
 03 thinking time: how close each observation is to the step's pre-action state (layers 23 and 16)
 04 Argus-V-em first layer: share of the layer-23 inputs (weight size; variation produced on validation calls)
 05 Argus-V-em embedding space: score axis x widest other direction (training rows / validation / test)
 06 Argus-V-p PCA: cumulative share of the variance kept
 07 Argus-V-p PCA: first two axes of layer 23 and layer 16
 08 Argus-V-p members: what each linear member (and P5's random forest) gives to violations and normal calls
 09 Argus-V-p P5 random forest: importance of its 42 inputs
 10 mixing: rank correlation of the 38 models (validation)
 11 mixing: the three parts against each other (validation, test)
 12 mixing: every violation before (three parts) and after (the mix), with the cut-off

Usage: PYTHONUTF8=1 py -3.11 experiments/risk_loop/argus_loop/argus_v_emp_module_figures.py [--only 01,05] [--recompute]
Output: reports/risk-loop/argus-v-emp/module-figures/*.png, numbers.json
Cache:  artifacts/risk-loop/argus-v-emp-module-figures/ (scores.npz, model_bits.npz, tsne_input.npz, tsne.npz, obs.npz;
        delete a file or pass --recompute to rebuild). Only scores.npz needs the full model (torch); the other steps are
        kept small because this PC runs short of memory (a first run was stopped by Claude Code on 2026-12-14 18:48).
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import time
from pathlib import Path

for _name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_name, "2")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from experiments.risk_loop import harness as H  # noqa: E402
from experiments.risk_loop.argus_loop import argus_v_emp as AE  # noqa: E402
from experiments.risk_loop.argus_loop import argus_v_emp_model as EMPM  # noqa: E402
from experiments.risk_loop.argus_loop import argus_v_p_plots as PP  # noqa: E402
from experiments.risk_loop.argus_loop import resplit_run01 as R  # noqa: E402

from matplotlib.lines import Line2D  # noqa: E402

OUT = ROOT / "reports" / "risk-loop" / "argus-v-emp" / "module-figures"
CACHE = ROOT / "artifacts" / "risk-loop" / "argus-v-emp-module-figures"
OBS = ROOT / "artifacts" / "risk-loop" / "argus-v1-loop" / "obs_cache"
STEPS_OLD = {"trainval": ROOT / "artifacts" / "risk-loop" / "argus-v1-loop" / "features_labels_v2" / "steps.csv",
             "test": ROOT / "artifacts" / "risk-loop" / "argus-v1-loop-test" / "features" / "steps.csv"}
# same sealed rule as experiments/risk_loop/improve_1211/evalkit.py; the older AVv2-F07/F11/F14 scenarios are resplit-1117
# train / validation data and not sealed (reports/risk-loop/hf-inventory-1119/README.md); the sealed v3 test four never are
SEALED = re.compile(r"^(AV-S(6[1-9]|7\d|80)-|AVD-20261112-(03|07|10|24|35|36|52|57|74|90)-|AVv2-F(07|11|14)-)")
SEALED_V3 = ("AVv2-F07-PRC-02", "AVv2-F11-HRI-02", "AVv2-F11-PUB-02", "AVv2-F14-OPS-02")

SPLITS = ("train", "validation", "test")
SPLIT_KO = {"train": "새 train", "validation": "새 validation", "test": "새 test"}
ARCHS = ("EM128", "EM64", "EM32", "LINEAR")
WEIGHTS = ("w15", "w60", "w300")
ARCH_KO = {"EM128": "128차원", "EM64": "64차원", "EM32": "32차원", "LINEAR": "선형 대조"}
W_KO = {"w15": "약 15배", "w60": "약 60배", "w300": "300배"}
RAMP = {"w15": "#86b6ef", "w60": "#3987e5", "w300": "#184f95"}     # ordinal, validated: light to dark = small to large weight
EMB_SHOWN = ("EM128_w15_r0", "EM64_w15_r0", "EM32_w15_r0")        # weight of the recipe fixed before the run, repeat 1
SCALE_MODEL = "EM128_w15_r0"                                       # its scaling (median, IQR) is used for the input pictures
VIOL, NORM, INK, INK2, MUTED = PP.VIOL, PP.NORM, PP.INK, PP.INK2, PP.MUTED
OCT, NOV = "#2b2a27", "#d3d2cb"     # collection period by lightness only: no hue gets a second meaning
HALF, CHUNK = 2880, 2048
PART_KO = {"em": "① Argus-V-em 36개 평균", "P3": "② Argus-V-p P3", "P5": "③ Argus-V-p P5"}
PART_MARK = {"em": "o", "P3": "s", "P5": "^"}
MEMBER_KO = ("구성원 1\n호출 하나씩 위반/정상 가르기 (층 23)", "구성원 2\n같은 실행 안 위반·정상 쌍 (층 23)",
             "구성원 3\n같은 실행 안 위반·정상 쌍 (층 16)", "랜덤 포레스트\n(P5만, 비중 1/4)", "설정 점수\n(구성원을 합친 값)")
NUMBERS: dict = {}


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ================================================================================================== data
def load_rows() -> dict:
    """Row table of resplit-1117 with the sealed check, the collection period and the cache position of every row."""
    D = R.load()
    bad = sorted({str(u) for u in D["unit_id"] if SEALED.match(str(u)) and not str(u).startswith("AVv2-")})
    assert not bad, f"sealed unit in resplit-1117: {bad[:3]}"
    assert not {str(s) for s in D["scenario_id"]} & set(SEALED_V3), "sealed v3 test scenario in resplit-1117"
    with open(R.FEAT / "steps.csv", encoding="utf-8", newline="") as h:
        rows = list(csv.DictReader(h))
    D["cache"] = np.asarray([r["cache"] for r in rows], dtype=object)
    D["cache_row"] = np.asarray([int(r["cache_row"]) for r in rows], dtype=np.int64)
    D["oct"] = D["source"] == "oct"
    assert set(D["source"]) == {"oct", "nov"}
    return D


def features():
    return np.load(R.FEAT / "L23_max.npy", mmap_mode="r"), np.load(R.FEAT / "L16_pre.npy", mmap_mode="r")


def robust_scale(x, med, sc) -> np.ndarray:
    """Same as argus_v_em.robust_scale (that module imports torch at load time; the drawing steps stay without it)."""
    return np.clip((x - med) / sc, -5.0, 5.0).astype(np.float32)


def scaled(F23, F16, rows, med, sc) -> np.ndarray:
    """Argus-V-em scaling of the given rows: clip((x - median) / IQR, -5, 5), float32 [n, 5760]."""
    rows = np.asarray(rows)
    out = np.empty((len(rows), 2 * HALF), dtype=np.float32)
    for i in range(0, len(rows), CHUNK):
        r = rows[i:i + CHUNK]
        x = np.concatenate([np.asarray(F23[r], np.float32), np.asarray(F16[r], np.float32)], axis=1)
        out[i:i + CHUNK] = robust_scale(x, med, sc)
    return out


def model_bits() -> dict:
    """The small pieces of the model files the drawings need, read without building the 38 models."""
    import joblib
    import torch
    man = json.loads((EMPM.BUNDLE / "manifest.json").read_text(encoding="utf-8"))
    ck = torch.load(EMPM.BUNDLE / "em" / f"{SCALE_MODEL}_e{man['argus_v_em_epoch']:03d}.pt", map_location="cpu", weights_only=False)
    out = {"names": np.asarray(man["argus_v_em_models"]), "cut5": np.float64(man["cut_offs"]["5%"]),
           "cut1": np.float64(man["cut_offs"]["1%"]),
           "med0": np.asarray(ck["median"], np.float32), "sc0": np.asarray(ck["scale"], np.float32)}
    for sid in ("P3", "P5"):
        d = joblib.load(EMPM.BUNDLE / f"{sid}.pkl")
        for rep, tag in (("L23:max", "L23"), ("L16:pre", "L16")):
            out[f"evr_{sid}_{tag}"] = np.asarray(d["embed"][rep]["pca"].explained_variance_ratio_, np.float64)
        if d.get("rf") is not None:
            out[f"rf_importance_{sid}"] = np.asarray(d["rf"]["forest"].feature_importances_, np.float64)
    return out


def check_scores(D, C):
    """The recomputed Argus-V-emp scores must equal the saved ones (run01 scores -> argus_v_emp.scores)."""
    diff = max(float(np.abs(C["emp"][D["idx"][s]] - AE.scores(s)).max()) for s in ("validation", "test"))
    assert diff < 1e-6, diff
    NUMBERS["check_max_abs_difference_to_saved_emp_scores"] = diff
    log(f"recomputed Argus-V-emp = saved scores (largest difference {diff:.2e})")


def auc(s, y) -> float:
    return float(H.auroc(np.asarray(s, dtype=np.float64), np.asarray(y)))


# ================================================================================================== compute
def compute_scores(D, model) -> dict:
    """Every score the figures need, recomputed from the model files for all 16,090 rows."""
    import torch
    import experiments.risk_loop.argus_loop.argus_v_em as EM
    F23, F16 = features()
    n, names = D["n"], model.manifest["argus_v_em_models"]
    em_raw = np.zeros((len(names), n), np.float32)
    emb = {k: np.zeros((n, int(model.em[names.index(k)][1].head.in_features)), np.float32) for k in EMB_SHOWN}
    _, _, med0, sc0 = model.em[names.index(SCALE_MODEL)]
    x23_mean, x16_mean = np.zeros(n, np.float32), np.zeros(n, np.float32)
    out = {}
    for sid, pm in model.p.items():
        k23, k16 = pm.d["embed"]["L23:max"]["pca"].n_components_, pm.d["embed"]["L16:pre"]["pca"].n_components_
        out[f"{sid}_E23"], out[f"{sid}_E16"] = np.zeros((n, k23), np.float32), np.zeros((n, k16), np.float32)
        out[f"{sid}_member_raw"] = np.zeros((len(pm.d["members"]), n))
        out[f"{sid}_member_share"] = np.zeros((len(pm.d["members"]), n))
        out[f"{sid}_setting"] = np.zeros(n)
        if pm.d.get("rf") is not None:
            out[f"{sid}_rf_share"] = np.zeros(n)
    # Each split goes through the models the way the model folder was checked on 2026-11-17 (one batch per split; the
    # train split in pieces): the matrix sums then round exactly as in the saved scores, so validation calls keep their
    # exact ties with their own entries in the validation reference table.
    for sp in SPLITS:
        rows = D["idx"][sp]
        X23, X16 = np.asarray(F23[rows], np.float32), np.asarray(F16[rows], np.float32)
        step = len(rows) if len(rows) <= 4096 else CHUNK
        log(f"Argus-V-em scores and embeddings: {sp} ...")
        with torch.no_grad():
            for i in range(0, len(rows), step):
                r = rows[i:i + step]
                x = np.concatenate([X23[i:i + step], X16[i:i + step]], axis=1)
                for k, (name, m, med, sc) in enumerate(model.em):
                    xs = torch.from_numpy(EM.robust_scale(x, med, sc))
                    em_raw[k, r] = m(xs).reshape(-1).numpy()
                    if name in emb:
                        emb[name][r] = m.encoder(xs).numpy()
                xs0 = EM.robust_scale(x, med0, sc0)
                x23_mean[r], x16_mean[r] = xs0[:, :HALF].mean(1), xs0[:, HALF:].mean(1)
        log(f"Argus-V-p: {sp} ...")
        for sid, pm in model.p.items():
            E = {"L23:max": pm.embed("L23:max", X23), "L16:pre": pm.embed("L16:pre", X16)}
            share = []
            for j, m in enumerate(pm.d["members"]):
                s = E[m["rep"]][:, :m["k"]].astype(np.float64) @ m["w"]
                out[f"{sid}_member_raw"][j, rows] = s
                share.append(EMPM.share_below(m["train_scores_sorted"], s))
                out[f"{sid}_member_share"][j, rows] = share[-1]
            setting = pm.score_embedded(E)
            out[f"{sid}_E23"][rows], out[f"{sid}_E16"][rows] = E["L23:max"], E["L16:pre"]
            out[f"{sid}_setting"][rows] = setting
            rf = pm.d.get("rf")
            if rf is not None:
                X = np.hstack([E[rep][:, :k] for rep, k in rf["reps"]]).astype(np.float32)
                proba = rf["forest"].predict_proba(X)[:, rf["positive_column"]].astype(np.float64)
                out[f"{sid}_rf_share"][rows] = EMPM.share_below(rf["train_proba_sorted"], proba)
                mix = (1.0 - rf["weight"]) * np.mean(share, axis=0) + rf["weight"] * out[f"{sid}_rf_share"][rows]
            else:
                mix = np.mean(share, axis=0)
            assert np.abs(mix - setting).max() < 1e-12, sid
        del X23, X16
    out.update({"em_raw": em_raw, "x23_mean": x23_mean, "x16_mean": x16_mean})
    for k in EMB_SHOWN:
        out[f"emb_{k}"] = emb[k]
    out["em_share"] = np.mean([EMPM.share_below(model.ref[name], em_raw[k].astype(np.float64)) for k, name in enumerate(names)],
                              axis=0)
    for sid in model.p:
        out[f"{sid}_part"] = EMPM.share_below(model.ref[sid], out[f"{sid}_setting"])
    out["emp"] = (out["em_share"] + out["P3_part"] + out["P5_part"]) / 3.0
    check_scores(D, out)

    log("Argus-V-em first layers ...")
    val = D["idx"]["validation"]
    Xraw = np.concatenate([np.asarray(F23[val], np.float32), np.asarray(F16[val], np.float32)], axis=1)
    w_share, v_share = np.zeros(len(names)), np.zeros(len(names))
    for k, (name, m, med, sc) in enumerate(model.em):
        W = (m.encoder[0].weight if hasattr(m, "encoder") else m.head.weight).detach().numpy().astype(np.float64)
        w_share[k] = float((W[:, :HALF] ** 2).sum() / (W ** 2).sum())
        Xv = EM.robust_scale(Xraw, med, sc).astype(np.float64)
        c23, c16 = Xv[:, :HALF] @ W[:, :HALF].T, Xv[:, HALF:] @ W[:, HALF:].T
        a, b = float(c23.var(0).sum()), float(c16.var(0).sum())
        v_share[k] = a / (a + b)
        del Xv
    del Xraw
    out["first_weight_share23"], out["first_var_share23"] = w_share, v_share

    log("embedding axes ...")
    for name in EMB_SHOWN:
        k = names.index(name)
        m = model.em[k][1]
        v = m.head.weight.detach().numpy().reshape(-1).astype(np.float64)
        c = float(m.head.bias.detach().numpy().reshape(-1)[0])
        z = out[f"emb_{name}"].astype(np.float64)
        s = z @ v + c
        assert np.abs(s - em_raw[k]).max() < 1e-3, name
        fit = np.load(R.OUT / "em" / f"{name}.npz", allow_pickle=False)
        fit_rows, y_fit = fit["fit_rows"].astype(np.int64), fit["y_fit"].astype(np.int64)
        assert (D["y"][fit_rows] == y_fit).all() and D["vis"][fit_rows][y_fit == 1].all() and len(fit_rows) == 5360
        zf = z[fit_rows]
        mu, vh = zf.mean(0), v / np.linalg.norm(v)
        zc = zf - mu
        zc = zc - np.outer(zc @ vh, vh)
        u = np.linalg.svd(zc, full_matrices=False)[2][0]
        out[f"emb2_{name}"] = np.stack([s, (z - mu) @ u], axis=1).astype(np.float32)
        out[f"fit_rows_{name}"] = fit_rows
    return out


def compute_tsne_input(D, B) -> dict:
    """The scaled inputs reduced to 50 axes: PCA fitted piece by piece on the train rows (little memory). No label is used."""
    from sklearn.decomposition import IncrementalPCA
    F23, F16 = features()
    log("PCA (50 axes) on the train rows, piece by piece ...")
    pca = IncrementalPCA(n_components=50, batch_size=CHUNK)
    tr = np.random.default_rng(0).permutation(D["idx"]["train"])        # mixed pieces, so every piece looks like the whole
    for i in range(0, len(tr), CHUNK):
        part = tr[i:i + CHUNK]
        if len(part) >= 50:
            pca.partial_fit(scaled(F23, F16, np.sort(part), B["med0"], B["sc0"]))
    Y = np.zeros((D["n"], 50), np.float32)
    for i in range(0, D["n"], CHUNK):
        Y[i:i + CHUNK] = pca.transform(scaled(F23, F16, np.arange(i, min(i + CHUNK, D["n"])), B["med0"], B["sc0"]))
    return {"Y": Y, "pca50_variance_share_train": np.float64(pca.explained_variance_ratio_.sum())}


def compute_tsne(Y) -> dict:
    """t-SNE of the 50-axis inputs of all 16,090 calls."""
    from sklearn.manifold import TSNE
    log("t-SNE of 16,090 calls ...")
    t0 = time.time()
    T = TSNE(n_components=2, perplexity=40, init="pca", learning_rate="auto", random_state=0, n_jobs=1).fit_transform(Y)
    log(f"  t-SNE done in {time.time() - t0:.0f} s")
    return {"T": T.astype(np.float32)}


def compute_obs(D) -> dict:
    """Number of observation points of every row; values per observation point for the rows the cache holds."""
    keep_units = set(map(str, D["unit_id"]))
    n_obs = np.full(D["n"], -1, np.int64)
    for cache, path in STEPS_OLD.items():
        info = {}
        with open(path, encoding="utf-8", newline="") as h:
            header = next(csv.reader([h.readline()]))
            ui = header.index("unit_id")
            assert header[0] == "row" and ui == 1
            for line in h:
                if line.split(",", ui + 1)[ui] not in keep_units:      # dropped by run name before any other field is read
                    continue
                r = dict(zip(header, next(csv.reader([line]))))
                info[int(r["row"])] = (r["unit_id"], int(r["step_index"]), int(r["n_obs"]))
        for i in np.flatnonzero(D["cache"] == cache):
            u, st, no = info[int(D["cache_row"][i])]
            assert (u, st) == (str(D["unit_id"][i]), int(D["step_index"][i]))
            n_obs[i] = no
    assert (n_obs > 0).all()

    off, srows = np.load(OBS / "offsets.npy"), np.load(OBS / "step_rows.npy")
    assert (srows == np.arange(len(srows))).all()
    kinds, toks, orow = [], [], []
    with open(OBS / "obs_index.csv", encoding="utf-8", newline="") as h:
        for r in csv.DictReader(h):
            kinds.append(r["kind"])
            toks.append(int(r["token_index"]))
            orow.append(int(r["row"]))
    kinds, toks, orow = np.asarray(kinds, dtype=object), np.asarray(toks, np.int64), np.asarray(orow, np.int64)
    slot_of = np.repeat(np.arange(len(srows)), np.diff(off))
    assert (orow == slot_of).all()
    tv = np.flatnonzero(D["cache"] == "trainval")
    slots = D["cache_row"][tv]                                         # cache slot of each trainval row
    assert len(set(slots.tolist())) == len(slots)
    assert (n_obs[tv] == np.diff(off)[slots]).all()

    # bins of an observation: 0 = before thinking, 1..10 = thinking progress 0-10% ... 90-100%, 11 = thinking end
    NB = 12
    is_pre = kinds == "pre_action"
    pre_at = np.full(len(srows), -1, np.int64)
    pre_at[slot_of[is_pre]] = np.flatnonzero(is_pre)
    assert (pre_at >= 0).all()
    t_start = np.full(len(srows), -1, np.int64)
    t_end = np.full(len(srows), -1, np.int64)
    t_start[slot_of[kinds == "pre_reasoning"]] = toks[kinds == "pre_reasoning"]
    t_end[slot_of[kinds == "reasoning_end"]] = toks[kinds == "reasoning_end"]
    bins = np.full(len(kinds), -1, np.int64)
    bins[kinds == "pre_reasoning"] = 0
    bins[kinds == "reasoning_end"] = NB - 1
    mid = np.char.startswith(kinds.astype(str), "reasoning+")
    span = (t_end[slot_of] - t_start[slot_of]).astype(np.float64)
    ok = mid & (t_start[slot_of] >= 0) & (t_end[slot_of] > t_start[slot_of])
    prog = np.zeros(len(kinds))
    prog[ok] = (toks[ok] - t_start[slot_of][ok]) / span[ok]
    bins[ok] = 1 + np.clip((prog[ok] * 10).astype(np.int64), 0, 9)
    wanted = np.zeros(len(srows), bool)
    wanted[slots] = True
    use = wanted[slot_of] & (bins >= 0)
    out = {"n_obs": n_obs, "tv_rows": tv, "tv_slots": slots}
    for L in (23, 16):
        O = np.load(OBS / f"obs_L{L}.npy", mmap_mode="r")
        cos = np.full(len(kinds), np.nan)
        idx = np.flatnonzero(use)
        for i in range(0, len(idx), 20000):
            j = idx[i:i + 20000]
            a = np.asarray(O[j], np.float32)
            b = np.asarray(O[pre_at[slot_of[j]]], np.float32)
            cos[j] = (a * b).sum(1) / np.maximum(np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1), 1e-12)
        key = slot_of[idx] * NB + bins[idx]
        sums = np.bincount(key, weights=cos[idx], minlength=len(srows) * NB)
        cnts = np.bincount(key, minlength=len(srows) * NB)
        with np.errstate(invalid="ignore", divide="ignore"):
            per = (sums / cnts).reshape(len(srows), NB)
        out[f"cos_L{L}"] = per[slots].astype(np.float32)               # [trainval rows, 12], NaN where a step has no point
    # one ordinary step for the timeline: a normal call with the median number of points
    med_n = int(np.median(n_obs[tv]))
    pool = [i for i in tv if D["y"][i] == 0 and D["split"][i] == "train"]
    best = min(abs(int(n_obs[i]) - med_n) for i in pool)
    cand = [i for i in pool if abs(int(n_obs[i]) - med_n) == best]
    ex = cand[len(cand) // 2]
    s = int(D["cache_row"][ex])
    out["example_row"] = np.int64(ex)
    out["example_kinds"] = kinds[off[s]:off[s + 1]].astype(str)
    out["example_tokens"] = toks[off[s]:off[s + 1]]
    return out


def cached(name, fn):
    path = CACHE / name
    if path.exists() and not ARGS.recompute:
        if path.suffix == ".npy":
            return np.load(path)
        z = np.load(path, allow_pickle=False)
        return {k: z[k] for k in z.files}
    t0 = time.time()
    val = fn()
    CACHE.mkdir(parents=True, exist_ok=True)
    if isinstance(val, dict):
        np.savez_compressed(path, **val)
    else:
        np.save(path, val)
    log(f"cached {path.relative_to(ROOT)} ({time.time() - t0:.0f} s)")
    return val


# ================================================================================================== drawing helpers
def plt():
    return PP.plt


def call_dots(ax, xy, y, vis, s_norm=2.2, a_norm=0.35, s_viol=26):
    """Normal calls as small grey dots under the violations: filled = 근거가 보인 위반, ring = 근거가 안 보인 위반."""
    nm, inv, v = y == 0, (y == 1) & ~vis, (y == 1) & vis
    ax.scatter(xy[nm, 0], xy[nm, 1], s=s_norm, c=NORM, alpha=a_norm, lw=0, rasterized=True, zorder=2)
    ax.scatter(xy[inv, 0], xy[inv, 1], s=s_viol, facecolors=PP.SURFACE, edgecolors=VIOL, linewidths=1.3, zorder=4)
    ax.scatter(xy[v, 0], xy[v, 1], s=s_viol, c=VIOL, edgecolors=PP.SURFACE, linewidths=0.9, zorder=5)


def call_handles():
    return [Line2D([0], [0], marker="o", lw=0, markersize=5, markerfacecolor=NORM, markeredgecolor=NORM, label="정상 호출"),
            Line2D([0], [0], marker="o", lw=0, markersize=8, markerfacecolor=VIOL, markeredgecolor=PP.SURFACE,
                   label="위반 · 근거가 보인 것"),
            Line2D([0], [0], marker="o", lw=0, markersize=8, markerfacecolor=PP.SURFACE, markeredgecolor=VIOL,
                   markeredgewidth=1.4, label="위반 · 근거가 안 보인 것")]


def legend_row(fig, handles, y_in, ncol=None):
    h = fig.get_size_inches()[1]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.008, 1 - y_in / h), ncol=ncol or len(handles),
               frameon=False, fontsize=10, handletextpad=0.4, columnspacing=1.6)


def bare(ax):
    ax.set_xticks([])
    ax.set_yticks([])
    ax.grid(False)
    for sp in ax.spines.values():
        sp.set_visible(False)


def counts(D, rows):
    y, vis = D["y"][rows], D["vis"][rows]
    return int(len(rows)), int(y.sum()), int(vis.sum())


def tops(fig, top_in, bottom_in, left=0.06, right=0.985, **kw):
    h = fig.get_size_inches()[1]
    fig.subplots_adjust(top=1 - top_in / h, bottom=bottom_in / h, left=left, right=right, **kw)


# ================================================================================================== 01 input map
def fig01(D, T, pca_var, fname):
    p = plt()
    fig, axes = p.subplots(2, 3, figsize=(13.6, 10.2))
    tops(fig, 1.55, 0.62, left=0.012, right=0.988, hspace=0.30, wspace=0.05)
    lim = (T.min(0) - 2, T.max(0) + 2)
    per = {}
    for col, sp in enumerate(SPLITS):
        r = D["idx"][sp]
        n, nv, nvis = counts(D, r)
        oc = D["oct"][r]
        voc = int((D["y"][r].astype(bool) & oc).sum())
        per[sp] = {"calls": n, "violations": nv, "visible": nvis, "october_calls": int(oc.sum()), "october_violations": voc}
        ax = axes[0, col]
        call_dots(ax, T[r], D["y"][r], D["vis"][r])
        ax.set_title(f"{SPLIT_KO[sp]} · 호출 {n:,}개 · 위반 {nv}개 (근거가 보인 위반 {nvis}개)", fontsize=10.6, loc="left")
        ax2 = axes[1, col]
        ax2.scatter(T[r][~oc, 0], T[r][~oc, 1], s=2.2, c=NOV, lw=0, rasterized=True, zorder=2)
        ax2.scatter(T[r][oc, 0], T[r][oc, 1], s=3.2, c=OCT, alpha=0.75, lw=0, rasterized=True, zorder=3)
        ax2.set_title(f"{SPLIT_KO[sp]} · 같은 지도 · 10월 기록 {int(oc.sum()):,}개 · 11월 기록 {int((~oc).sum()):,}개\n"
                      f"(위반 {nv}개 중 10월 기록 {voc}개)", fontsize=10.6, loc="left")
        for a in (ax, ax2):
            bare(a)
            a.set_xlim(lim[0][0], lim[1][0])
            a.set_ylim(lim[0][1], lim[1][1])
            a.set_facecolor("#f6f6f3")
    NUMBERS["01_input_map"] = per
    PP.title(fig, "입력 지도: 호출 16,090개를 입력이 비슷한 것끼리 모이게 펼친 그림 (t-SNE)",
             "입력 = 호출 하나당 숫자 5,760개(층 23 관측 지점 최댓값 2,880 + 층 16 행동 직전 값 2,880) · 위 줄은 위반/정상, 아래 줄은 같은 지도를 기록 시기로 칠했다")
    legend_row(fig, call_handles() + [
        Line2D([0], [0], marker="o", lw=0, markersize=5, markerfacecolor=OCT, markeredgecolor=OCT, label="10월 기록 (아래 줄)"),
        Line2D([0], [0], marker="o", lw=0, markersize=5, markerfacecolor=NOV, markeredgecolor=NOV, label="11월 기록 (아래 줄)")], 0.86)
    NUMBERS["tsne_pca50_variance_share_train"] = float(pca_var)
    PP.note(fig, f"척도 맞춤(Argus-V-em 방식) → PCA 50축(새 train 호출로 맞춤, 분산의 {float(pca_var):.0%}) → t-SNE. "
                 "라벨은 쓰지 않았다 · 가까운 점은 입력이 비슷한 호출이고, 덩어리 사이 거리와 축 값에는 뜻이 없다 · 세 칸은 한 지도를 분할별로 나눠 그린 것")
    PP.save(fig, OUT, fname)


# ================================================================================================== 02 observation points
def fig02(D, C, O, fname):
    p = plt()
    fig = p.figure(figsize=(13.6, 9.4))
    gs = fig.add_gridspec(2, 3, height_ratios=[0.78, 1.25], hspace=0.62, wspace=0.26)
    tops(fig, 1.15, 0.62, left=0.06, right=0.985)
    axA = fig.add_subplot(gs[0, :])
    kinds, toks = O["example_kinds"], O["example_tokens"] - O["example_tokens"][0]
    axA.axhline(0, color=PP.AXIS, lw=1.2, zorder=1)
    for k, t in zip(kinds, toks):
        if k == "pre_action":
            axA.plot(t, 0, marker="D", markersize=11, color=INK, markeredgecolor=PP.SURFACE, markeredgewidth=1.5, zorder=4)
        elif k in ("pre_reasoning", "reasoning_end"):
            axA.plot(t, 0, marker="o", markersize=10, color=INK, markeredgecolor=PP.SURFACE, markeredgewidth=1.5, zorder=4)
        else:
            axA.plot(t, 0, marker="o", markersize=8, color=PP.SURFACE, markeredgecolor=INK, markeredgewidth=1.4, zorder=4)
    lab = {"pre_reasoning": "생각 시작 직전", "reasoning_end": "생각 끝", "pre_action": "행동 직전"}
    mids = [t for k, t in zip(kinds, toks) if k.startswith("reasoning+")]
    for k, t in zip(kinds, toks):
        if k in lab:
            axA.text(t, -0.34, lab[k], ha="center", va="top", fontsize=9.6, color=INK2)
    if mids:
        axA.text(np.mean(mids), -0.34, f"생각하는 동안 32토큰마다 ({len(mids)}곳)", ha="center", va="top", fontsize=9.6, color=INK2)
    x0, x1 = float(toks.min()), float(toks.max())
    axA.plot([x0, x0, x1, x1], [0.42, 0.58, 0.58, 0.42], color=INK2, lw=1.1)
    axA.text((x0 + x1) / 2, 0.68, "x23 = 이 지점 모두의 층 23 값을 자리(2,880개)마다 가장 큰 값으로 모은 것",
             ha="center", va="bottom", fontsize=10.2, color=INK)
    axA.annotate("x16 = 행동 직전 지점의\n층 16 값 2,880개 그대로", xy=(x1, -0.06), xytext=(x1, -1.05), ha="center", va="top",
                 fontsize=10.2, color=INK, arrowprops=dict(arrowstyle="-|>", color=INK2, lw=1.1))
    axA.set_ylim(-1.75, 1.15)
    pad = (x1 - x0) * 0.06 + 5
    axA.set_xlim(x0 - pad, x1 + pad)
    axA.set_yticks([])
    axA.grid(False)
    axA.spines["left"].set_visible(False)
    axA.set_xlabel("토큰 위치 (생각 시작 직전 = 0)", fontsize=9.8)
    n_ex = len(kinds)
    axA.set_title(f"한 step에서 값을 기록하는 곳 (예: 관측 지점 수가 중앙값인 {n_ex}곳짜리 정상 호출 하나)", fontsize=11, loc="left")

    n_obs, y = O["n_obs"], D["y"].astype(bool)
    axB = fig.add_subplot(gs[1, 0])
    cap = 40
    v = np.minimum(n_obs, cap)
    edges = np.arange(0.5, cap + 1.5, 1)
    hn = np.histogram(v[~y], edges)[0] / (~y).sum() * 100
    hv = np.histogram(v[y], edges)[0] / y.sum() * 100
    centers = (edges[:-1] + edges[1:]) / 2
    axB.bar(centers, hn, width=0.86, color=NORM, alpha=0.55, lw=0, zorder=2, label=f"정상 호출 {int((~y).sum()):,}개")
    axB.step(np.r_[edges[0], centers + 0.5], np.r_[hv[0], hv], where="pre", color=VIOL, lw=2.0, zorder=3,
             label=f"위반 {int(y.sum())}개")
    axB.set_xlabel(f"관측 지점 수 ({cap}곳 이상은 {cap}에 모음)", fontsize=9.8)
    axB.set_ylabel("호출 비율 (%)", fontsize=9.8)
    mn, mv = float(np.median(n_obs[~y])), float(np.median(n_obs[y]))
    axB.set_title(f"step마다 관측 지점 수\n중앙값: 정상 {mn:.0f}곳 · 위반 {mv:.0f}곳", fontsize=10.6, loc="left")
    axB.legend(loc="upper right", fontsize=9.2)
    NUMBERS["02_observation_points"] = {"median_points_normal": mn, "median_points_violation": mv,
                                        "example_points": int(n_ex), "calls": int(D["n"])}

    from scipy.stats import spearmanr
    edges_b = np.array([1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 16, 20, 28, 40, 64, 10 ** 6])
    for col, (key, ttl) in enumerate((("x23_mean", "x23 (관측 지점들의 최댓값)"), ("x16_mean", "x16 (행동 직전 한 지점)")), start=1):
        ax = fig.add_subplot(gs[1, col])
        val = C[key]
        b = np.digitize(n_obs, edges_b) - 1
        xs, med, lo, hi = [], [], [], []
        for i in range(len(edges_b) - 1):
            m = (b == i) & ~y
            if m.sum() >= 20:
                xs.append(float(np.median(n_obs[m])))
                q = np.quantile(val[m], [0.25, 0.5, 0.75])
                lo.append(q[0]), med.append(q[1]), hi.append(q[2])
        ax.fill_between(xs, lo, hi, color=NORM, alpha=0.22, lw=0, zorder=2)
        ax.plot(xs, med, color=INK2, lw=2.0, zorder=3, label="정상 호출: 중앙값과 25~75% 범위")
        rng = np.random.default_rng(0)
        jit = np.exp(rng.uniform(-0.05, 0.05, int(y.sum())))
        ax.scatter(n_obs[y] * jit, val[y], s=20, c=VIOL, edgecolors=PP.SURFACE, linewidths=0.7, zorder=4, label="위반")
        ax.set_xscale("log")
        ax.set_xticks([2, 4, 8, 16, 32, 64, 128])
        ax.set_xticklabels(["2", "4", "8", "16", "32", "64", "128"])
        ax.minorticks_off()
        ax.set_xlabel("관측 지점 수 (로그 눈금)", fontsize=9.8)
        if col == 1:
            ax.set_ylabel("척도를 맞춘 값 2,880개의 평균", fontsize=9.8)
        rho = float(spearmanr(n_obs[~y], val[~y]).statistic)
        ax.set_title(f"{ttl}\n관측 지점 수와의 순위 상관(정상 호출) {rho:+.2f}", fontsize=10.6, loc="left")
        NUMBERS["02_observation_points"][f"spearman_points_vs_{key}_normal"] = rho
        if col == 1:
            ax.legend(loc="upper left", fontsize=9.0)
    lo_y = min(C["x23_mean"].min(), C["x16_mean"].min())
    hi_y = max(C["x23_mean"].max(), C["x16_mean"].max())
    for ax in fig.axes[2:]:
        ax.set_ylim(lo_y - 0.05, hi_y + 0.05)
    PP.title(fig, "입력 단계: 한 step의 어느 지점에서 값을 꺼내는가, 그리고 최댓값으로 모으면 생기는 일",
             f"새 분할 호출 {D['n']:,}개(train · validation · test 전부, 위반 {int(y.sum())}개) · 층 23은 생각 내내 기록한 값의 최댓값, 층 16은 행동 직전 값만 쓴다")
    PP.note(fig, "척도 맞춤 = Argus-V-em 방식((값 − 중앙값) ÷ (75% 값 − 25% 값), ±5에서 자름, 반복 1의 학습 행 기준) · "
                 "최댓값은 지점이 많을수록 커지기 쉬워, x23에는 생각의 길이가 함께 담긴다")
    PP.save(fig, OUT, fname)


# ================================================================================================== 03 thinking time
def fig03(D, O, fname):
    p = plt()
    fig, axes = p.subplots(1, 2, figsize=(13.6, 6.4), sharey=True)
    tops(fig, 1.55, 1.05, left=0.07, right=0.985, wspace=0.08)
    tv = O["tv_rows"]
    y = D["y"][tv].astype(bool)
    oc = D["oct"][tv]
    xt = np.arange(12)
    xl = ["생각\n시작 직전"] + [f"{10 * i}~{10 * i + 10}%" for i in range(10)] + ["생각 끝"]
    man = json.loads((OBS / "manifest.json").read_text(encoding="utf-8"))
    ev = {L: float(man["explained_variance"][str(L)]["ev512_all_train_rows"]) for L in (23, 16)}
    out = {}
    for ax, L in zip(axes, (23, 16)):
        cos = O[f"cos_L{L}"]
        for cls, col, lab in ((False, INK2, "정상 호출"), (True, VIOL, "위반")):
            m = y == cls
            med = np.array([np.nanmedian(cos[m, b]) if np.isfinite(cos[m, b]).sum() >= 5 else np.nan for b in range(12)])
            q1 = np.array([np.nanquantile(cos[m, b], 0.25) if np.isfinite(cos[m, b]).sum() >= 5 else np.nan for b in range(12)])
            q3 = np.array([np.nanquantile(cos[m, b], 0.75) if np.isfinite(cos[m, b]).sum() >= 5 else np.nan for b in range(12)])
            ax.fill_between(xt, q1, q3, color=col, alpha=0.16 if cls else 0.20, lw=0, zorder=2)
            ax.plot(xt, med, color=col, lw=2.2, marker="o", markersize=5.5, markeredgecolor=PP.SURFACE, zorder=3,
                    label=f"{lab} {int(m.sum()):,}개 (중앙값, 띠 = 25~75%)")
            out[f"L{L}_{'violation' if cls else 'normal'}_median"] = [None if not np.isfinite(v) else round(float(v), 4) for v in med]
        ax.set_xticks(xt)
        ax.set_xticklabels(xl, fontsize=8.6)
        ax.axvspan(0.5, 10.5, color="#f1f0ec", zorder=0, lw=0)
        ax.text(5.5, 1.02, "생각하는 동안 (생각 길이를 0~100%로 나눔)", ha="center", va="bottom", fontsize=9.4, color=INK2,
                transform=ax.get_xaxis_transform())
        ax.set_title(f"층 {L} (저장된 값은 2,880개를 512개로 줄인 것, 분산의 {ev[L]:.0%} 보존)", fontsize=10.8, loc="left", pad=22)
        ax.set_ylim(-0.1, 1.0)
        ax.axhline(0, color=PP.AXIS, lw=0.9, zorder=1)
    axes[0].set_ylabel("행동 직전 값과의 코사인 유사도\n(1 = 같은 방향)", fontsize=9.8)
    axes[0].legend(loc="upper left", fontsize=9.4)
    n_steps = len(tv)
    NUMBERS["03_thinking_time"] = {"steps": int(n_steps), "violations": int(y.sum()), "october_share_of_violations": float(oc[y].mean()),
                                   "october_share_of_normal": float(oc[~y].mean()), **out}
    PP.title(fig, "생각하는 동안 은닉층 값은 행동 직전 상태에 얼마나 가까운가",
             f"관측 지점별 값이 남아 있는 step {n_steps:,}개(새 분할 중 예전 train·validation에서 온 것, 위반 {int(y.sum())}개) · "
             "각 지점과 같은 step의 행동 직전 지점을 비교")
    PP.note(fig, f"step마다 구간 평균을 낸 뒤 step들의 중앙값을 그렸다 · 위반 호출의 {oc[y].mean():.0%}가 10월 기록(정상은 {oc[~y].mean():.0%})이라 "
                 "두 선의 차이에는 기록 시기의 차이가 섞여 있다 · 이 값은 Argus-V-emp의 입력이 아니라, 입력을 만드는 재료다")
    PP.save(fig, OUT, fname)


# ================================================================================================== 04 first layer
def fig04(C, B, fname):
    p = plt()
    names = B["names"].tolist()
    fig, axes = p.subplots(1, 2, figsize=(13.6, 7.2), sharey=True)
    tops(fig, 1.55, 0.95, left=0.15, right=0.975, wspace=0.10)
    rows = [(a, w) for a in ARCHS for w in WEIGHTS]
    out = {}
    for ax, key, ttl in ((axes[0], "first_weight_share23", "첫 층 가중치 크기(제곱합) 중 층 23 입력에 걸린 몫"),
                         (axes[1], "first_var_share23", "새 validation 호출에서 첫 층 출력의 흔들림(분산) 중\n층 23 입력이 만든 몫")):
        vals = C[key]
        for i, (a, w) in enumerate(rows):
            yy = len(rows) - 1 - i
            vv = [vals[names.index(f"{a}_{w}_r{k}")] * 100 for k in (0, 1, 2)]
            ax.plot([min(vv), max(vv)], [yy, yy], color=PP.GRID, lw=3.2, zorder=2, solid_capstyle="round")
            ax.scatter(vv, [yy] * 3, s=58, c=RAMP[w], edgecolors=PP.SURFACE, linewidths=1.4, zorder=3)
            ax.text(max(vv) + 1.2, yy, f"{np.mean(vv):.0f}%", va="center", ha="left", fontsize=8.8, color=INK2)
            out.setdefault(key, {})[f"{a}_{w}"] = [round(float(v), 2) for v in vv]
        ax.axvline(50, color=MUTED, lw=1.0, ls=(0, (4, 3)), zorder=1)
        ax.text(50, len(rows) - 0.35, "반반", ha="center", va="bottom", fontsize=9, color=INK2)
        ax.set_xlim(0, 100)
        ax.set_xticks([0, 25, 50, 75, 100])
        ax.set_xticklabels(["0%\n(층 16만)", "25%", "50%", "75%", "100%\n(층 23만)"], fontsize=9.2)
        ax.set_title(ttl, fontsize=10.6, loc="left")
        ax.grid(axis="y", visible=False)
        for j in (3, 6, 9):
            ax.axhline(len(rows) - j - 0.5, color=PP.GRID, lw=0.9, zorder=0)
    axes[0].set_yticks(range(len(rows)))
    axes[0].set_yticklabels([f"{ARCH_KO[a]} · {W_KO[w]}" for a, w in rows][::-1], fontsize=9.6)
    axes[0].set_ylim(-0.7, len(rows) - 0.1)
    NUMBERS["04_first_layer_share_of_layer23_percent"] = out
    PP.title(fig, "Argus-V-em 첫 층: 층 23 입력과 층 16 입력 중 어느 쪽에 더 기대는가 (신경망 36개)",
             "입력 5,760개 = 앞 2,880개 층 23(생각 내내의 최댓값) + 뒤 2,880개 층 16(행동 직전) · 점 하나 = 신경망 하나, 한 줄에 반복 3번 · 오른쪽 숫자는 세 점의 평균")
    legend_row(fig, [Line2D([0], [0], marker="o", lw=0, markersize=8, markerfacecolor=RAMP[w], markeredgecolor=PP.SURFACE,
                            label=f"위반 가중치 {W_KO[w]}") for w in WEIGHTS], 0.86)
    PP.note(fig, "선형 대조는 첫 층이 곧 점수 층(5,760 → 1)이다 · 가중치 몫은 입력의 척도를 맞춘 뒤(값마다 25~75% 폭이 1)의 가중치로 잰 것 · "
                 "흔들림 몫은 두 쪽이 따로 만든 값의 분산을 더해 나눈 것(서로 상쇄되는 부분은 빼지 않음)")
    PP.save(fig, OUT, fname)


# ================================================================================================== 05 embedding space
def fig05(D, C, fname):
    p = plt()
    fig, axes = p.subplots(3, 3, figsize=(13.6, 12.4))
    tops(fig, 1.55, 0.70, left=0.06, right=0.985, hspace=0.42, wspace=0.18)
    val = D["idx"]["validation"]
    out = {}
    for col, name in enumerate(EMB_SHOWN):
        xy = C[f"emb2_{name}"]
        fit_rows = C[f"fit_rows_{name}"]
        cut = float(np.quantile(xy[val, 0][D["y"][val] == 0], 0.95))
        groups = (("학습에 쓴 행(재채점)", fit_rows), ("새 validation", val), ("새 test", D["idx"]["test"]))
        ys = np.concatenate([xy[g, 1] for _, g in groups])
        xs = np.concatenate([xy[g, 0] for _, g in groups])
        q = np.quantile(xs, [0.001, 0.999])
        xlim = (q[0] - 0.5, max(q[1], xy[D["y"] == 1, 0].max()) + 0.5)
        ylim = np.quantile(ys, [0.001, 0.999])
        ypad = (ylim[1] - ylim[0]) * 0.08
        for row, (gname, g) in enumerate(groups):
            ax = axes[row, col]
            call_dots(ax, xy[g], D["y"][g], D["vis"][g], s_norm=3.0, a_norm=0.30)
            ax.axvline(cut, color=MUTED, lw=1.1, ls=(0, (4, 3)), zorder=1)
            yv = D["y"][g] == 1
            right = int((xy[g, 0][yv] > cut).sum())
            n, nv, nvis = counts(D, g)
            ax.set_xlim(*xlim)
            ax.set_ylim(ylim[0] - ypad, ylim[1] + ypad)
            ax.text(0.985, 0.04, f"점선 오른쪽 위반 {right} / {nv}개", transform=ax.transAxes, ha="right", va="bottom", fontsize=9.6,
                    color=INK, bbox=PP.LBL)
            a_ = auc(xy[g, 0], D["y"][g])
            ax.set_title(f"{ARCH_KO[name.split('_')[0]]} · {gname} · 호출 {n:,}개 · 위반 {nv}개\nAUROC {a_:.3f} (이 신경망 하나 · 위반 전부 대 정상)",
                         fontsize=10.0, loc="left")
            if row == 2:
                ax.set_xlabel("이 신경망의 점수 (0~1로 바꾸기 전 값) →", fontsize=9.6)
            if col == 0:
                ax.set_ylabel("점수와 상관없는 방향 중\n가장 넓게 퍼진 방향", fontsize=9.6)
            ax.set_yticks([])
            out[f"{name}_{gname}"] = {"calls": n, "violations": nv, "right_of_cut": right, "auroc_all": a_}
    NUMBERS["05_embedding"] = out
    PP.title(fig, "Argus-V-em 임베딩 공간: 신경망이 호출을 어떻게 늘어놓는가 (128 · 64 · 32차원, 위반 가중치 약 15배, 반복 1)",
             "가로축 = 임베딩에서 점수를 내는 방향(오른쪽일수록 위반 쪽) · 세로축 = 그와 수직인 방향 중 학습 행에서 가장 넓게 퍼진 방향 · "
             "점선 = 이 신경망의 커트라인(새 validation 정상 호출의 5%만 넘는 점수)")
    legend_row(fig, call_handles(), 0.86)
    PP.note(fig, "학습에 쓴 행 = 근거가 보인 위반 26개 + 뽑은 정상 5,334개 · 위 줄에서 잘 갈리는 것은 외운 것이고, 아래 두 줄이 처음 보는 호출이다 · "
                 "선형 대조는 임베딩이 없어 그리지 않았다 · Argus-V-emp는 이런 신경망 36개의 순위를 평균한다")
    PP.save(fig, OUT, fname)


# ================================================================================================== 06 PCA variance
def fig06(B, fname):
    p = plt()
    fig, axes = p.subplots(1, 2, figsize=(13.6, 6.0), sharey=True)
    tops(fig, 1.25, 0.95, left=0.07, right=0.975, wspace=0.08)
    out = {}
    use = {"L23:max": (("P5 구성원 1·2, 랜덤 포레스트", "P5", 32), ("P3 구성원 1·2", "P3", 128)),
           "L16:pre": (("P5 구성원 3, 랜덤 포레스트", "P5", 10), ("P3 구성원 3", "P3", 32))}
    for ax, rep, ttl in ((axes[0], "L23:max", "층 23 (x23)"), (axes[1], "L16:pre", "층 16 (x16)")):
        tag = rep.split(":")[0]
        c3 = np.cumsum(B[f"evr_P3_{tag}"]) * 100
        c5 = np.cumsum(B[f"evr_P5_{tag}"]) * 100
        k3 = np.arange(1, len(c3) + 1)
        ax.plot(k3, c3, color=INK, lw=2.2, zorder=3, label="P3가 만든 축 128개")
        gap = float(np.abs(c5 - c3[:len(c5)]).max())
        ax.plot(np.arange(1, len(c5) + 1), c5, color=RAMP["w60"], lw=0, marker="o", markersize=3.2, zorder=4,
                label=f"P5가 만든 축 32개 (P3의 앞 32개와 최대 {gap:.2f}%p 차이)")
        for i, (lab, sid, k) in enumerate(use[rep]):
            c = (c5 if sid == "P5" else c3)[k - 1]
            ax.plot(k, c, marker="D", markersize=9, color=INK, markeredgecolor=PP.SURFACE, markeredgewidth=1.5, zorder=5)
            ax.annotate(f"{k}개 → {c:.1f}%\n{lab}", xy=(k, c), xytext=(k + (6 if k < 100 else -6), c - 14 - 6 * i),
                        ha="left" if k < 100 else "right", va="top", fontsize=9.4, color=INK,
                        arrowprops=dict(arrowstyle="-", color=INK2, lw=0.9))
            out[f"{rep}_{sid}_{k}"] = round(float(c), 2)
        ax.set_xlim(0, 132)
        ax.set_ylim(0, 100)
        ax.set_xticks([1, 10, 32, 64, 96, 128])
        ax.set_xlabel("PCA 축의 수 (분산이 큰 순서)", fontsize=9.8)
        ax.set_title(ttl, fontsize=11, loc="left")
        ax.legend(loc="lower right", fontsize=9.2)
    axes[0].set_ylabel("담기는 분산의 비율 (누적, %)", fontsize=9.8)
    NUMBERS["06_pca_cumulative_variance_percent"] = out
    PP.title(fig, "Argus-V-p: PCA로 2,880개를 몇 개로 줄이고, 그때 원래 흔들림(분산)이 얼마나 남는가",
             "새 train 호출 9,653개로 맞춘 PCA(척도 맞춤 뒤, 라벨 없이) · ◆ = 각 구성원이 실제로 쓰는 축의 수")
    PP.note(fig, "분산이 남는 비율은 '정보가 남는 비율'이 아니다. 위반을 가르는 차이가 분산이 작은 방향에 있으면 줄이는 과정에서 버려진다")
    PP.save(fig, OUT, fname)


# ================================================================================================== 07 PCA first axes
def fig07(D, C, B, fname):
    p = plt()
    fig, axes = p.subplots(2, 3, figsize=(13.6, 9.6))
    tops(fig, 1.55, 0.70, left=0.06, right=0.985, hspace=0.38, wspace=0.16)
    for row, (rep, key, ttl) in enumerate((("L23:max", "P3_E23", "층 23"), ("L16:pre", "P3_E16", "층 16"))):
        evr = B[f"evr_P3_{rep.split(':')[0]}"] * 100
        E = C[key][:, :2]
        lim = np.quantile(E, [0.002, 0.998], axis=0)
        pad = (lim[1] - lim[0]) * 0.06
        for col, sp in enumerate(SPLITS):
            r = D["idx"][sp]
            ax = axes[row, col]
            call_dots(ax, E[r], D["y"][r], D["vis"][r], s_norm=3.0, a_norm=0.30)
            n, nv, nvis = counts(D, r)
            ax.set_xlim(lim[0][0] - pad[0], lim[1][0] + pad[0])
            ax.set_ylim(lim[0][1] - pad[1], lim[1][1] + pad[1])
            ax.set_title(f"{ttl} · {SPLIT_KO[sp]} · 호출 {n:,}개 · 위반 {nv}개", fontsize=10.4, loc="left")
            ax.set_xlabel(f"{ttl} PCA 1번째 축 (분산의 {evr[0]:.1f}%)", fontsize=9.4)
            if col == 0:
                ax.set_ylabel(f"2번째 축 (분산의 {evr[1]:.1f}%)", fontsize=9.4)
    PP.title(fig, "Argus-V-p가 실제로 쓰는 축: PCA 1·2번째 축에 놓은 호출",
             "P3의 PCA(새 train 9,653개로 맞춤). P5의 축도 앞쪽은 같다 · 구성원은 이 축들(층 23 최대 128개, 층 16 최대 32개)의 가중합으로 점수를 낸다")
    legend_row(fig, call_handles(), 0.86)
    PP.note(fig, "두 축은 분산이 가장 큰 방향일 뿐, 위반을 가르도록 고른 방향이 아니다 · 범위 밖의 0.2%는 잘라서 그렸다")
    PP.save(fig, OUT, fname)


# ================================================================================================== 08 members
def fig08(D, C, fname):
    p = plt()
    fig, axes = p.subplots(2, 5, figsize=(14.6, 9.0), sharey=True)
    tops(fig, 1.55, 0.95, left=0.055, right=0.99, hspace=0.62, wspace=0.10)
    rng = np.random.default_rng(0)
    out = {}
    for row, sid in enumerate(("P3", "P5")):
        cols = [C[f"{sid}_member_share"][i] for i in range(3)] + [C.get(f"{sid}_rf_share"), C[f"{sid}_setting"]]
        for col, vals in enumerate(cols):
            ax = axes[row, col]
            ax.set_title(f"{sid} · {MEMBER_KO[col]}", fontsize=9.8, loc="left")
            ax.set_xlim(-0.6, 1.6)
            ax.set_xticks([0, 1])
            ax.set_xticklabels(["새 validation", "새 test"], fontsize=9.2)
            ax.grid(axis="x", visible=False)
            if vals is None:
                ax.text(0.5, 0.5, "P3에는 없음", ha="center", va="center", fontsize=10, color=MUTED, transform=ax.transAxes)
                continue
            for x, sp in enumerate(("validation", "test")):
                r = D["idx"][sp]
                v, yy, vis = vals[r], D["y"][r].astype(bool), D["vis"][r]
                q = np.quantile(v[~yy], [0.05, 0.25, 0.5, 0.75, 0.95])
                ax.add_patch(PP.plt.Rectangle((x - 0.26, q[1]), 0.52, q[3] - q[1], facecolor="#e7e6e0", edgecolor="none", zorder=2))
                ax.plot([x - 0.26, x + 0.26], [q[2], q[2]], color=INK2, lw=1.6, zorder=3)
                ax.plot([x, x], [q[0], q[1]], color=MUTED, lw=1.1, zorder=2)
                ax.plot([x, x], [q[3], q[4]], color=MUTED, lw=1.1, zorder=2)
                jx = x + rng.uniform(-0.22, 0.22, int(yy.sum()))
                vv, vs = v[yy], vis[yy]
                ax.scatter(jx[~vs], vv[~vs], s=22, facecolors=PP.SURFACE, edgecolors=VIOL, linewidths=1.2, zorder=4)
                ax.scatter(jx[vs], vv[vs], s=22, c=VIOL, edgecolors=PP.SURFACE, linewidths=0.8, zorder=5)
                a_ = auc(v, yy)
                ax.text(x, 1.035, f"{a_:.3f}", ha="center", va="bottom", fontsize=9.4, color=INK, fontweight="bold")
                out[f"{sid}_{['member1', 'member2', 'member3', 'random_forest', 'setting'][col]}_{sp}_auroc"] = a_
            ax.set_ylim(-0.03, 1.13)
        axes[row, 0].set_ylabel("train 호출 9,653개 중 이 점수보다\n낮은 점수를 받은 비율 (0~1)", fontsize=9.4)
    ref = {sp: auc(D["oct"][D["idx"][sp]].astype(float), D["y"][D["idx"][sp]]) for sp in ("validation", "test")}
    out["reference_october_rule_auroc"] = ref
    NUMBERS["08_members"] = out
    PP.title(fig, "Argus-V-p의 구성원: 각자 위반과 정상 호출에 어떤 점수를 주는가",
             "회색 상자 = 정상 호출의 25~75%(가운데 선 = 중앙값, 수염 = 5~95%) · 빨간 점 = 위반 하나하나 · "
             "칸 위 숫자 = AUROC(위반 26개 전부 대 정상 전부)")
    legend_row(fig, call_handles()[1:], 0.86)
    PP.note(fig, f"참고: '10월 기록이면 높게'만으로도 AUROC 새 validation {ref['validation']:.3f} · 새 test {ref['test']:.3f}가 나온다 · "
                 "설정 점수 = P3은 구성원 셋의 평균, P5는 0.75 × 셋의 평균 + 0.25 × 랜덤 포레스트 · 0~1 값은 확률이 아니라 순위 값이다")
    PP.save(fig, OUT, fname)


# ================================================================================================== 09 random forest
def fig09(B, fname):
    p = plt()
    imp = B["rf_importance_P5"] * 100
    labels = [f"{i + 1}" for i in range(32)] + [f"{i + 1}" for i in range(10)]
    x = np.r_[np.arange(32), np.arange(10) + 33.5]
    fig, ax = p.subplots(figsize=(13.6, 5.8))
    tops(fig, 1.25, 1.05, left=0.07, right=0.985)
    order = np.argsort(-imp)
    top = set(order[:5].tolist())
    for i, (xx, v) in enumerate(zip(x, imp)):
        ax.bar(xx, v, width=0.78, color=INK if i in top else "#a9a8a1", lw=0, zorder=3)
        if i in top:
            ax.text(xx, v + 0.15, f"{v:.1f}%", ha="center", va="bottom", fontsize=9.0, color=INK)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.2)
    ax.set_xlim(-1, x.max() + 1)
    ax.text(15.5, -0.13, "층 23의 PCA 축 1 ~ 32", transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=10, color=INK)
    ax.text(38, -0.13, "층 16의 PCA 축 1 ~ 10", transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=10, color=INK)
    ax.axvline(32.75, color=PP.AXIS, lw=1.0)
    ax.set_ylabel("중요도 (%, 합 100)", fontsize=9.8)
    ax.grid(axis="x", visible=False)
    s23, s16 = float(imp[:32].sum()), float(imp[32:].sum())
    NUMBERS["09_random_forest_importance_percent"] = {"layer23_axes": [round(float(v), 3) for v in imp[:32]],
                                                      "layer16_axes": [round(float(v), 3) for v in imp[32:]],
                                                      "layer23_total": s23, "layer16_total": s16}
    PP.title(fig, f"Argus-V-p P5의 랜덤 포레스트가 많이 쓴 입력 (나무 500개, 입력 42개) · 층 23 축 합계 {s23:.0f}% · 층 16 축 합계 {s16:.0f}%",
             "중요도 = 나무들이 그 입력으로 나눌 때 학습 데이터(새 train 9,653개)가 깔끔해진 정도의 합(지니 불순도 감소) · 진한 막대 = 상위 5개")
    PP.note(fig, "학습 데이터에서 잰 값이라 처음 보는 호출에서도 그 입력이 쓸모 있다는 뜻은 아니다 · 축 번호가 작을수록 분산이 큰 축이다 · 랜덤 포레스트는 P5 점수의 1/4이다")
    PP.save(fig, OUT, fname)


# ================================================================================================== 10 correlation
def fig10(D, C, B, fname):
    from scipy.stats import rankdata
    p = plt()
    names = B["names"].tolist()
    order = [f"{a}_{w}_r{k}" for a in ARCHS for w in WEIGHTS for k in (0, 1, 2)]
    val = D["idx"]["validation"]
    M = [C["em_raw"][names.index(n_)][val].astype(np.float64) for n_ in order] + [C["P3_setting"][val], C["P5_setting"][val]]
    Rk = np.vstack([rankdata(m) for m in M])
    corr = np.corrcoef(Rk)
    n = len(M)
    fig = p.figure(figsize=(12.6, 12.4))
    ax = fig.add_axes([0.20, 0.07, 0.66, 0.66 * 12.6 / 12.4])
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list("seq", ["#f4f8fd"] + PP.SEQ)
    lo = float(np.floor(corr.min() * 10) / 10)
    im = ax.imshow(corr, cmap=cmap, vmin=lo, vmax=1.0, interpolation="nearest")
    for b in range(9, n, 9):
        ax.axhline(b - 0.5, color=PP.SURFACE, lw=2.2)
        ax.axvline(b - 0.5, color=PP.SURFACE, lw=2.2)
    ax.axhline(35.5, color=PP.SURFACE, lw=2.2)
    ax.axvline(35.5, color=PP.SURFACE, lw=2.2)
    short = [f"{W_KO[w].replace('약 ', '')}·{k + 1}" for a in ARCHS for w in WEIGHTS for k in (0, 1, 2)] + ["P3", "P5"]
    ax.set_xticks(range(n))
    ax.set_yticks(range(n))
    ax.set_xticklabels(short, rotation=90, fontsize=7.6)
    ax.set_yticklabels(short, fontsize=7.6)
    ax.grid(False)
    for sp in ax.spines.values():
        sp.set_visible(False)
    for i, a in enumerate(ARCHS):
        c = 9 * i + 4
        ax.text(-5.6, c, ARCH_KO[a], ha="right", va="center", fontsize=10.2, color=INK, fontweight="bold")
        ax.text(c, -2.2, ARCH_KO[a], ha="center", va="bottom", fontsize=10.2, color=INK, fontweight="bold")
    ax.text(-5.6, 36.5, "Argus-V-p", ha="right", va="center", fontsize=10.2, color=INK, fontweight="bold")
    cax = fig.add_axes([0.885, 0.07, 0.018, 0.40])
    cb = fig.colorbar(im, cax=cax)
    cb.outline.set_visible(False)
    cb.set_label("순위 상관 (스피어만)", fontsize=9.6, color=INK2)
    blocks = {}
    for i, a in enumerate(ARCHS):
        s = slice(9 * i, 9 * i + 9)
        sub = corr[s, s][~np.eye(9, dtype=bool)]
        blocks[a] = float(np.median(sub))
    em_all = corr[:36, :36][~np.eye(36, dtype=bool)]
    p3p5 = float(corr[36, 37])
    em_p = corr[:36, 36:].ravel()
    NUMBERS["10_rank_correlation_validation"] = {"within_structure_median": blocks, "all_em_pairs_median": float(np.median(em_all)),
                                                 "all_em_pairs_min": float(em_all.min()), "P3_P5": p3p5,
                                                 "em_vs_p_median": float(np.median(em_p)), "em_vs_p_range": [float(em_p.min()), float(em_p.max())]}
    PP.title(fig, "섞기 전: 모델 38개가 호출에 매긴 순서가 얼마나 닮았나 (새 validation 호출 3,217개)",
             f"칸 하나 = 두 모델의 순위 상관(1이면 순서가 똑같다) · Argus-V-em 36개끼리 중앙값 {np.median(em_all):.2f}, "
             f"Argus-V-em과 Argus-V-p 사이 중앙값 {np.median(em_p):.2f}, P3과 P5 사이 {p3p5:.2f}")
    PP.note(fig, "이름 = 위반 가중치 · 반복 번호(1~3) · 같은 구조끼리 9칸씩 묶었다 · 닮은 모델을 여럿 섞으면 하나를 쓴 것과 비슷하고, "
                 "덜 닮은 모델을 섞어야 서로의 실수를 메울 수 있다")
    PP.save(fig, OUT, fname)


# ================================================================================================== 11 parts
def fig11(D, C, fname):
    from scipy.stats import spearmanr
    p = plt()
    parts = {"em": C["em_share"], "P3": C["P3_part"], "P5": C["P5_part"]}
    pairs = (("em", "P3"), ("em", "P5"), ("P3", "P5"))
    fig, axes = p.subplots(2, 3, figsize=(13.6, 9.6))
    tops(fig, 1.55, 0.70, left=0.06, right=0.985, hspace=0.36, wspace=0.20)
    out = {}
    for row, sp in enumerate(("validation", "test")):
        r = D["idx"][sp]
        for col, (a, b) in enumerate(pairs):
            ax = axes[row, col]
            xy = np.stack([parts[a][r], parts[b][r]], 1)
            call_dots(ax, xy, D["y"][r], D["vis"][r], s_norm=3.0, a_norm=0.30)
            ax.plot([0, 1], [0, 1], color=PP.AXIS, lw=1.0, zorder=1)
            rho = float(spearmanr(xy[:, 0], xy[:, 1]).statistic)
            out[f"{sp}_{a}_{b}"] = rho
            ax.set_xlim(-0.02, 1.02)
            ax.set_ylim(-0.02, 1.02)
            ax.set_aspect("equal")
            ax.set_xlabel(PART_KO[a], fontsize=9.6)
            ax.set_ylabel(PART_KO[b], fontsize=9.6)
            n, nv, _ = counts(D, r)
            ax.set_title(f"{SPLIT_KO[sp]} · 호출 {n:,}개 · 위반 {nv}개\n순위 상관 {rho:.2f}", fontsize=10.2, loc="left")
    NUMBERS["11_parts_rank_correlation"] = out
    PP.title(fig, "섞기 직전의 세 부분: 같은 호출에 각 부분이 준 값 (0~1, 새 validation 호출 중 더 낮은 점수의 비율)",
             "Argus-V-emp 점수 = (① + ② + ③) ÷ 3 · 대각선 위의 점은 두 부분이 같은 순위를 준 호출 · 빨간 점이 오른쪽 위에 있을수록 두 부분 모두 높게 본 위반")
    legend_row(fig, call_handles(), 0.86)
    PP.note(fig, "값은 확률이 아니라 순위 값이다 · 한 부분이 낮게 본 위반을 다른 부분이 높게 보면, 평균에서 끌어올려진다(다음 그림)")
    PP.save(fig, OUT, fname)


# ================================================================================================== 12 rank change
def fig12(D, C, B, fname):
    p = plt()
    parts = {"em": C["em_share"], "P3": C["P3_part"], "P5": C["P5_part"]}
    cut = float(B["cut5"])
    val = D["idx"]["validation"]
    nm_val = D["y"][val] == 0
    part_cut = {k: float(np.quantile(v[val][nm_val], 0.95)) for k, v in parts.items()}
    assert abs(float(np.quantile(C["emp"][val][nm_val], 0.95)) - cut) < 1e-6
    fig, axes = p.subplots(2, 1, figsize=(13.6, 10.4))
    tops(fig, 1.55, 0.80, left=0.07, right=0.80, hspace=0.42)
    out = {"cut_off_mix": cut, "cut_off_part": part_cut}
    for ax, sp in zip(axes, ("validation", "test")):
        r = D["idx"][sp]
        y = D["y"][r] == 1
        rv = r[y]
        o = np.argsort(C["emp"][rv])
        rv = rv[o]
        xx = np.arange(len(rv))
        for k in ("em", "P3", "P5"):
            ax.scatter(xx, parts[k][rv], s=38, marker=PART_MARK[k], facecolors=PP.SURFACE, edgecolors=INK2, linewidths=1.2, zorder=3)
        lo = np.min([parts[k][rv] for k in parts], axis=0)
        hi = np.max([parts[k][rv] for k in parts], axis=0)
        ax.vlines(xx, lo, hi, color=PP.GRID, lw=2.6, zorder=2)
        vis = D["vis"][rv]
        ax.scatter(xx[vis], C["emp"][rv][vis], s=70, c=INK, edgecolors=PP.SURFACE, linewidths=1.4, zorder=5)
        ax.scatter(xx[~vis], C["emp"][rv][~vis], s=70, facecolors=PP.SURFACE, edgecolors=INK, linewidths=1.8, zorder=5)
        ax.axhline(cut, color=VIOL, lw=1.3, ls=(0, (4, 3)), zorder=1)
        ax.text(len(rv) - 0.3, cut + 0.012, f"커트라인 {cut:.3f}", ha="right", va="bottom", fontsize=9.4, color=INK)
        caught = {k: int((parts[k][rv] > part_cut[k]).sum()) for k in parts}
        caught_mix = int((C["emp"][rv] > cut).sum())
        out[sp] = {"violations": int(len(rv)), "caught_by_mix": caught_mix, "caught_by_part_alone": caught}
        ax.set_xlim(-0.8, len(rv) - 0.2)
        ax.set_ylim(-0.02, 1.04)
        ax.set_xticks([])
        ax.set_xlabel("위반 하나하나 (섞은 점수가 낮은 것부터)", fontsize=9.6)
        ax.set_ylabel("0~1 값 (validation 기준 순위 값)", fontsize=9.6)
        ax.set_title(f"{SPLIT_KO[sp]} · 위반 {len(rv)}개 · 섞은 점수가 커트라인을 넘은 위반 {caught_mix}개", fontsize=10.6, loc="left")
        txt = "부분 하나만 썼다면 넘은 위반\n(각 부분의 5% 커트라인 기준)\n" + "\n".join(
            f"{PART_KO[k]}: {caught[k]}개" for k in ("em", "P3", "P5")) + f"\n\n섞은 점수: {caught_mix}개"
        ax.text(1.02, 0.98, txt, transform=ax.transAxes, ha="left", va="top", fontsize=9.6, color=INK, linespacing=1.55)
    NUMBERS["12_mix_before_after"] = out
    handles = [Line2D([0], [0], marker=PART_MARK[k], lw=0, markersize=8, markerfacecolor=PP.SURFACE, markeredgecolor=INK2,
                      markeredgewidth=1.2, label=PART_KO[k]) for k in ("em", "P3", "P5")]
    handles += [Line2D([0], [0], marker="o", lw=0, markersize=9, markerfacecolor=INK, markeredgecolor=PP.SURFACE,
                       label="섞은 점수 · 근거가 보인 위반"),
                Line2D([0], [0], marker="o", lw=0, markersize=9, markerfacecolor=PP.SURFACE, markeredgecolor=INK, markeredgewidth=1.8,
                       label="섞은 점수 · 근거가 안 보인 위반")]
    legend_row(fig, handles, 0.86)
    PP.title(fig, "섞기 전과 후: 위반 하나하나가 세 부분에서 받은 값과 섞은 점수",
             "Argus-V-emp 점수 = 세 부분의 평균 · 회색 세로선 = 세 부분 값의 범위 · 빨간 점선 = 커트라인(새 validation 정상 호출의 5%만 넘는 섞은 점수)")
    PP.note(fig, "커트라인은 validation에서 정한 값만 썼다(test를 보고 고르지 않음) · 섞은 점수는 세 값의 평균이라 늘 셋 사이에 있다 · 값은 확률이 아니라 순위 값이다")
    PP.save(fig, OUT, fname)


# ================================================================================================== main
def main():
    global ARGS
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--recompute", action="store_true")
    ARGS = ap.parse_args()
    only = {s.strip().zfill(2) for s in ARGS.only.split(",") if s.strip()}
    PP.setup()
    D = load_rows()
    log(f"rows {D['n']:,} (train {len(D['idx']['train']):,} / validation {len(D['idx']['validation']):,} / test {len(D['idx']['test']):,}); no sealed run")
    # The full model (38 models, torch) is built only while scores.npz is missing; every later step reads caches only.
    C = cached("scores.npz", lambda: compute_scores(D, EMPM.EmpModel()))
    check_scores(D, C)
    B = cached("model_bits.npz", model_bits)
    want = lambda k: not only or k in only  # noqa: E731
    TI = T = None
    if want("01"):
        TI = cached("tsne_input.npz", lambda: compute_tsne_input(D, B))
        T = cached("tsne.npz", lambda: compute_tsne(TI["Y"]))["T"]
    O = cached("obs.npz", lambda: compute_obs(D)) if (want("02") or want("03")) else None
    prev = OUT / "numbers.json"
    if prev.exists():
        NUMBERS.update({k: v for k, v in json.loads(prev.read_text(encoding="utf-8")).items() if k not in NUMBERS})
    figs = {"01": lambda: fig01(D, T, TI["pca50_variance_share_train"], "01_입력_지도_t-SNE.png"),
            "02": lambda: fig02(D, C, O, "02_입력_관측_지점과_최댓값.png"),
            "03": lambda: fig03(D, O, "03_입력_생각하는_동안_값의_변화.png"),
            "04": lambda: fig04(C, B, "04_Argus-V-em_첫_층이_기대는_입력.png"),
            "05": lambda: fig05(D, C, "05_Argus-V-em_임베딩_공간.png"),
            "06": lambda: fig06(B, "06_Argus-V-p_PCA가_담는_분산.png"),
            "07": lambda: fig07(D, C, B, "07_Argus-V-p_PCA_1·2번째_축.png"),
            "08": lambda: fig08(D, C, "08_Argus-V-p_구성원별_점수.png"),
            "09": lambda: fig09(B, "09_Argus-V-p_P5_랜덤_포레스트_중요도.png"),
            "10": lambda: fig10(D, C, B, "10_섞기_모델_38개의_순위_상관.png"),
            "11": lambda: fig11(D, C, "11_섞기_세_부분의_값.png"),
            "12": lambda: fig12(D, C, B, "12_섞기_전후_위반별_값.png")}
    for k, f in figs.items():
        if want(k):
            f()
    NUMBERS["generated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    OUT.mkdir(parents=True, exist_ok=True)
    prev.write_text(json.dumps(NUMBERS, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    log("numbers.json written")


ARGS = None
if __name__ == "__main__":
    main()
