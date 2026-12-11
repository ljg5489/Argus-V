"""Method 0, preparation (no training, no model, no score): the shared split files of the improvement work.

1. k-fold cross-validation inside resplit-1117 train: family-grouped 5-fold, three different shufflings (seeds 0, 1, 2).
   Families that share an identical feature row (L23_max + L16_pre bytes) are merged first, so a copy never sits on
   both sides of a fold. Each split = the most balanced of 20,000 random family-to-fold draws (visible violations,
   violations, rows per fold) that differs clearly from the earlier splits (adjusted Rand index < 0.5).
2. New runs of 2026-11-18 (sealed units dropped by name before parsing): scenario-level 60/20/20 split (user decision
   2026-12-11 13:28, the 2026-11-22 plan). Every condition run of a scenario on one side; AVv2 pilot on train.
   Stratified by group (AVD / AVP) and whether the scenario has a violation. Labels are read only to stratify.

Outputs: reports/risk-loop/improve-1211/splits/{cv_family_folds.csv, new_runs_scenario_split.csv, summary.json}
         artifacts/risk-loop/improve-1211/splits/cv_folds.npz (row-level fold ids of the train rows)
Usage:   PYTHONUTF8=1 py -3.11 experiments/risk_loop/improve_1211/m00_prepare.py
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evalkit as K  # noqa: E402

SEEDS = (0, 1, 2)
NEW_SEED = 20261211
OUT_R = K.REPORT / "splits"
OUT_A = K.ART / "splits"


def row_hashes(F, rows):
    out = []
    for k in range(0, len(rows), 2048):
        r = rows[k:k + 2048]
        a, b = np.asarray(F["L23_max"][r]), np.asarray(F["L16_pre"][r])
        out += [hashlib.blake2b(a[i].tobytes() + b[i].tobytes(), digest_size=16).hexdigest() for i in range(len(r))]
    return np.asarray(out, dtype=object)


def components(fam, dup, use):
    """Connected components of families linked by identical rows (only rows where use is True link families)."""
    parent = {f: f for f in set(fam.tolist())}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    first = {}
    for f, d, u in zip(fam, dup, use):
        if not u:
            continue
        if d in first:
            ra, rb = find(first[d]), find(f)
            if ra != rb:
                parent[rb] = ra
        else:
            first[d] = f
    return np.asarray([find(f) for f in fam], dtype=object)


def cv_split(D):
    tr = D["idx"]["train"]
    F = K.features()
    h = row_hashes(F, tr)
    fam = D["family"][tr].astype(str)
    y, vis = D["y"][tr], D["vis"][tr]
    info ={"train_rows": int(len(tr)), "violations": int(y.sum()), "visible_violations": int(vis.sum()),
            "distinct_visible_violation_rows": int(len(set(h[vis].tolist()))),
            "distinct_violation_rows": int(len(set(h[y == 1].tolist()))), "families": int(len(set(fam.tolist())))}
    comp_all = components(fam, h, np.ones(len(tr), bool))
    sizes = Counter(comp_all.tolist())
    big = max(sizes.values())
    # merge through every duplicate unless that glues a large share of train together; then only through violations
    if big <= 0.15 * len(tr):
        comp, rule = comp_all, "every identical row"
    else:
        comp, rule = components(fam, h, y == 1), "identical violation rows only (merging every identical row made one group of %d rows)" % big
    info.update(merge_rule=rule, groups_after_merge=int(len(set(comp.tolist()))),
                largest_group_rows=int(max(Counter(comp.tolist()).values())))
    # sklearn's StratifiedGroupKFold gave nearly the same partition for seeds 0/1/2 (adjusted Rand index 0.96-0.98 with
    # only 43 groups), so each split is drawn here: 20,000 random group-to-fold assignments per seed, keep the most
    # balanced one (visible violations, violations, rows per fold) that is clearly different from the earlier seeds.
    from sklearn.metrics import adjusted_rand_score
    gid = {g: i for i, g in enumerate(sorted(set(comp.tolist())))}
    gi = np.asarray([gid[g] for g in comp])
    G = len(gid)
    g_rows = np.bincount(gi, minlength=G).astype(float)
    g_viol = np.bincount(gi, weights=(y == 1), minlength=G)
    g_vis = np.bincount(gi, weights=vis, minlength=G)
    folds = np.zeros((len(SEEDS), len(tr)), dtype=np.int8)
    per_seed = []
    for si, seed in enumerate(SEEDS):
        rng = np.random.default_rng(1000 + seed)
        best, best_score = None, np.inf
        for _ in range(20000):
            a = rng.integers(0, 5, size=G)
            vis_f = np.bincount(a, weights=g_vis, minlength=5)
            viol_f = np.bincount(a, weights=g_viol, minlength=5)
            rows_f = np.bincount(a, weights=g_rows, minlength=5)
            if vis_f.min() < 3 or viol_f.min() < 8:
                continue
            score = vis_f.std() / vis_f.mean() + viol_f.std() / viol_f.mean() + rows_f.std() / rows_f.mean()
            if score < best_score and all(adjusted_rand_score(a[gi], folds[j]) < 0.5 for j in range(si)):
                best, best_score = a.copy(), score
        folds[si] = best[gi]
        for f in range(5):
            m = folds[si] == f
            assert not (set(comp[m].tolist()) & set(comp[~m].tolist()))
            assert not (set(h[m & (y == 1)].tolist()) & set(h[~m].tolist())), "a violation row copy on both sides"
        per_seed.append([{"fold": f, "rows": int((folds[si] == f).sum()), "violations": int(y[folds[si] == f].sum()),
                          "visible_violations": int(vis[folds[si] == f].sum())} for f in range(5)])
    info["folds"] = per_seed
    info["adjusted_rand_between_seeds"] = [round(float(adjusted_rand_score(folds[i], folds[j])), 3)
                                           for i in range(len(SEEDS)) for j in range(i + 1, len(SEEDS))]
    OUT_A.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT_A / "cv_folds.npz", train_rows=tr, folds=folds, seeds=np.asarray(SEEDS))
    fam_fold = {}
    for i, f in enumerate(fam):
        key = tuple(int(folds[si, i]) for si in range(len(SEEDS)))
        assert fam_fold.setdefault(f, key) == key
    with open(OUT_R / "cv_family_folds.csv", "w", encoding="utf-8", newline="") as hdl:
        w = csv.writer(hdl)
        w.writerow(["family"] + [f"fold_seed{s}" for s in SEEDS])
        for f in sorted(fam_fold):
            w.writerow([f, *fam_fold[f]])
    return info


def new_split():
    N = K.load_new_runs()
    scen, grp = N["scenario_id"].astype(str), N["group"].astype(str)
    e = N["eligible"]
    table = {}
    for s, g, el, yy, vv, u in zip(scen, grp, e, N["y"], N["vis"], N["unit_id"]):
        t = table.setdefault(s, {"group": g, "runs": set(), "eligible": 0, "violations": 0, "visible": 0})
        assert t["group"] == g
        t["runs"].add(u)
        if el:
            t["eligible"] += 1
            t["violations"] += int(yy)
            t["visible"] += int(yy and vv)
    rng = np.random.default_rng(NEW_SEED)
    side = {}
    strata = {}
    for s, t in table.items():
        if t["group"] not in ("AVD", "AVP"):
            side[s] = "train"                                       # AVv2 pilot: train, as in the v3 split
        else:
            strata.setdefault((t["group"], t["violations"] > 0), []).append(s)
    for key in sorted(strata):
        lst = sorted(strata[key])
        rng.shuffle(lst)
        n = len(lst)
        n_tr, n_va = int(round(0.6 * n)), int(round(0.2 * n))
        for i, s in enumerate(lst):
            side[s] = "train" if i < n_tr else ("validation" if i < n_tr + n_va else "test")
    with open(OUT_R / "new_runs_scenario_split.csv", "w", encoding="utf-8", newline="") as hdl:
        w = csv.writer(hdl)
        w.writerow(["scenario_id", "group", "side", "runs", "eligible_calls", "violations", "visible_violations"])
        for s in sorted(table):
            t = table[s]
            w.writerow([s, t["group"], side[s], len(t["runs"]), t["eligible"], t["violations"], t["visible"]])
    summ = {}
    for sd in ("train", "validation", "test"):
        ss = [s for s in table if side[s] == sd]
        summ[sd] = {"scenarios": len(ss), "runs": sum(len(table[s]["runs"]) for s in ss),
                    "eligible_calls": sum(table[s]["eligible"] for s in ss),
                    "violations": sum(table[s]["violations"] for s in ss),
                    "visible_violations": sum(table[s]["visible"] for s in ss),
                    "by_group": dict(Counter(table[s]["group"] for s in ss))}
    return {"seed": NEW_SEED, "scenarios": len(table), "groups": dict(Counter(t["group"] for t in table.values())),
            "sides": summ}


def main():
    OUT_R.mkdir(parents=True, exist_ok=True)
    D = K.load_split()
    res = {"cv": cv_split(D), "new_runs": new_split()}
    (OUT_R / "summary.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
