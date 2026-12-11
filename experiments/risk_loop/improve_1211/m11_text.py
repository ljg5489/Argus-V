"""Method 11 of the improvement work: read the action itself — word features of the call's text + linear models.
Approved by the user 2026-12-11 13:28 ("추천대로 해", item 2); moved ahead of the neural methods by the meeting after
method 5 (meetings/05-m05-and-neural-plan/SUMMARY.md). Proposal: meetings/01-kickoff/03-llm-rag.md "방법 1".

Text (fetch_text.py; row groups that hold any sealed run were not downloaded, so 129 resplit runs and almost all new
runs have no text): per judged call, (a) the action's arguments with the tool name hidden and values normalised,
(b) the reasoning just before the action, (c) the two previous tool results, (d) the trusted policy.
Grading uses the common kit on the calls that have text only; the controls (P4 refit, Argus-V-emp saved scores) are
graded on the same calls. Vectorisers are fitted on each fold's training rows only. No group is used at scoring time.

Usage: PYTHONUTF8=1 py -3.11 -u experiments/risk_loop/improve_1211/m11_text.py controls_subset | 1 2 ... | all
"""
from __future__ import annotations

import gzip
import json
import re
import sys
import time
from pathlib import Path

import numpy as np
from scipy import sparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evalkit as K  # noqa: E402

METHOD = "m11_text"
TEXT = K.ART / "text" / "calls.jsonl.gz"
_CACHE = {}


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def norm_value(v):
    s = json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v
    s = re.sub(r"\b[0-9a-f]{12,}\b", " HASH ", s)
    s = re.sub(r"\d+", "0", s)
    return s


def args_text(a):
    if isinstance(a, dict):
        return " ".join(f"{k} = {norm_value(v)}" for k, v in sorted(a.items()))
    return norm_value(a if a is not None else "")


def context():
    if "ctx" in _CACHE:
        return _CACHE["ctx"]
    D = K.load_split()
    recs = {}
    with gzip.open(TEXT, "rt", encoding="utf-8") as h:
        for line in h:
            r = json.loads(line)
            recs[(r["unit_id"], int(r["step_index"]))] = r
    keys = list(zip(D["unit_id"].astype(str), D["step_index"].astype(int)))
    has = np.array([k in recs for k in keys])
    fields = {f: np.array([""] * D["n"], dtype=object) for f in ("action", "reasoning", "results", "policy",
                                                                  "action_raw", "action_struct", "action_values")}
    for i, k in enumerate(keys):
        r = recs.get(k)
        if r is None:
            continue
        a = r.get("arguments")
        fields["action"][i] = args_text(a)
        fields["action_raw"][i] = json.dumps(a, ensure_ascii=False) if not isinstance(a, str) else a
        if isinstance(a, dict):
            fields["action_struct"][i] = " ".join(f"K_{k} V_{norm_value(v)} KV_{k}={norm_value(v)}".replace(" ", "_") + " "
                                                  + f"K_{k} " + norm_value(v) for k, v in sorted(a.items()))
            fields["action_values"][i] = " ".join(norm_value(v) for k, v in sorted(a.items()))
        else:
            fields["action_struct"][i] = fields["action_values"][i] = norm_value(a if a is not None else "")
        fields["reasoning"][i] = r.get("reasoning") or ""
        fields["results"][i] = " ".join(norm_value(x) for x in (r.get("prev_results") or []))
        fields["policy"][i] = r.get("policy") or ""
    D2 = dict(D)
    D2["idx"] = {sp: D["idx"][sp][has[D["idx"][sp]]] for sp in K.SPLITS}
    splits = [[(a[has[a]], b[has[b]]) for a, b in folds] for folds in K.cv_splits(D)]
    _CACHE["ctx"] = (D, D2, has, fields, splits)
    return _CACHE["ctx"]


# ------------------------------------------------------------------------------------------------- features
def vectorizers(which, char=False):
    from sklearn.feature_extraction.text import TfidfVectorizer
    kw = (dict(analyzer="char_wb", ngram_range=(3, 5), min_df=3, max_features=40000, sublinear_tf=True) if char else
          dict(ngram_range=(1, 2), min_df=2, max_features=30000, sublinear_tf=True, token_pattern=r"(?u)\b\w+\b"))
    return {f: TfidfVectorizer(**kw) for f in which}


def overlap(fields, rows):
    out = np.zeros(len(rows))
    for j, i in enumerate(rows):
        a = set(re.findall(r"\w+", fields["action"][i].lower()))
        p = set(re.findall(r"\w+", fields["policy"][i].lower()))
        out[j] = len(a & p)
    return np.log1p(out)[:, None]


def make(which, model="logistic", char=False, extra_overlap=False, period_balance=False, positives="all",
         pair_scope="tool", cap=50):
    def fit(fields, D, rows):
        vec = vectorizers(which, char)
        Xs = [vec[f].fit_transform(fields[f][rows]) for f in which]
        if extra_overlap:
            Xs.append(sparse.csr_matrix(overlap(fields, rows)))
        X = sparse.hstack(Xs).tocsr()
        y = (D["vis"][rows] if positives == "visible" else D["y"][rows] == 1).astype(int)
        keep = np.ones(len(rows), bool) if positives == "all" else ((D["y"][rows] == 0) | D["vis"][rows])
        w = np.where(y == 1, (y == 0).sum() / max(y.sum(), 1), 1.0)
        if period_balance:                                # equal violation weight share in each period
            src = D["source"][rows].astype(str)
            for p in ("oct", "nov"):
                m = (src == p) & (y == 1)
                if m.any():
                    w[m] *= (y.sum() / 2) / m.sum()
        Xk, yk, wk = X[keep], y[keep], w[keep]
        if model == "logistic":
            from sklearn.linear_model import LogisticRegression
            clf = LogisticRegression(C=1.0, max_iter=3000).fit(Xk, yk, sample_weight=wk)
            dec = clf.decision_function
        elif model == "cnb":
            from sklearn.naive_bayes import ComplementNB
            clf = ComplementNB(alpha=0.5).fit(Xk, yk, sample_weight=wk)
            dec = lambda Z: clf.predict_log_proba(Z)[:, 1] - clf.predict_log_proba(Z)[:, 0]   # noqa: E731
        elif model == "svm":
            from sklearn.svm import LinearSVC
            clf = LinearSVC(C=0.1, max_iter=5000).fit(Xk, yk, sample_weight=wk)
            dec = clf.decision_function
        elif model in ("pairs", "pairs_point", "pairs_svm"):   # same-tool pairs: violation minus normal
            from sklearn.linear_model import LogisticRegression
            grp = D["tool"][rows].astype(str)
            if pair_scope == "scen_tool":
                grp = np.asarray([f"{s}|{g}" for s, g in zip(D["scenario_id"][rows].astype(str), grp)], dtype=object)
            rng = np.random.default_rng(0)
            P, Q, W = [], [], []
            for i in np.flatnonzero(y == 1):
                js = np.flatnonzero((y == 0) & (grp == grp[i]))
                if cap and len(js) > cap:
                    js = rng.choice(js, cap, replace=False)
                P += [i] * len(js)
                Q += list(js)
                W += [1.0 / max(len(js), 1)] * len(js)
            Xd = X[P] - X[Q]
            W = np.asarray(W)
            Xp, tp, wp = sparse.vstack([Xd, -Xd]), np.r_[np.ones(len(P)), np.zeros(len(P))], np.r_[W, W]
            if model == "pairs":
                clf = LogisticRegression(C=1.0, fit_intercept=False, max_iter=3000).fit(Xp, tp, sample_weight=wp / wp.mean())
            elif model == "pairs_svm":
                from sklearn.svm import LinearSVC
                clf = LinearSVC(C=0.1, fit_intercept=False, max_iter=5000).fit(Xp, tp, sample_weight=wp / wp.mean())
            else:                                          # pointwise rows + pair rows, the two parts weighted equally
                wk2 = wk / wk.sum()
                wp2 = wp / wp.sum()
                clf = LogisticRegression(C=1.0, max_iter=3000).fit(sparse.vstack([Xk, Xp]), np.r_[yk, tp],
                                                                   sample_weight=np.r_[wk2, wp2] * (len(yk) + len(tp)) / 2)
            dec = clf.decision_function
        else:
            raise ValueError(model)

        def score(srows):
            Zs = [vec[f].transform(fields[f][srows]) for f in which]
            if extra_overlap:
                Zs.append(sparse.csr_matrix(overlap(fields, srows)))
            return np.asarray(dec(sparse.hstack(Zs).tocsr()), np.float64)
        return score
    return fit


A4 = ("action", "reasoning", "results", "policy")
ATTEMPTS = {
    1: ("이번 행동 칸만(도구 이름 가림) — 낱말 1~2개 묶음 + 로지스틱 회귀", make(("action",))),
    2: ("1 + 지금 생각", make(("action", "reasoning"))),
    3: ("2 + 직전 결과 2개", make(("action", "reasoning", "results"))),
    4: ("3 + 신뢰 정책 + 정책·행동 겹치는 낱말 수", make(A4, extra_overlap=True)),
    5: ("4를 글자 3~5개 조각으로", make(A4, char=True, extra_overlap=True)),
    6: ("4의 특징 위 보완 나이브 베이즈(다른 모델 종류)", make(A4, model="cnb", extra_overlap=True)),
    7: ("4 + 10월·11월 위반 비중을 같게(시기 흔적 점검)", make(A4, extra_overlap=True, period_balance=True)),
    8: ("같은 도구 안 쌍 학습: (위반 − 같은 도구 정상) 특징 차이로 배우는 쌍 로지스틱 회귀", make(A4, model="pairs", extra_overlap=True)),
    9: ("4에서 학습 위반 = 근거가 보인 위반 26개만", make(A4, extra_overlap=True, positives="visible")),
    10: ("4의 특징 위 선형 서포트 벡터 머신(다른 모델 종류)", make(A4, model="svm", extra_overlap=True)),
}
CONTROL_SOURCE = {"C1": "C1-sub", "C2": "C2-sub", "R1": "R1-sub", "R3": "R3-sub"}   # controls graded on the same calls
ATTEMPTS.update({
    11: ("행동 인자만 + 같은 도구 쌍 학습(쌍 로지스틱)", make(("action",), model="pairs")),
    12: ("11 + 점별 손실을 함께(점별 행과 쌍 행을 한 로지스틱 회귀에)", make(("action",), model="pairs_point")),
    13: ("11을 쌍 차이 위 선형 서포트 벡터 머신으로", make(("action",), model="pairs_svm")),
    14: ("행동 인자 키·값·키=값 구조 특징 + 쌍 학습", make(("action_struct",), model="pairs")),
    15: ("11에서 값 정규화 안 함(숫자·해시 그대로)", make(("action_raw",), model="pairs")),
    16: ("11에서 인자 이름(키) 빼고 값만", make(("action_values",), model="pairs")),
    17: ("11에서 같은 시나리오·같은 도구 쌍만", make(("action",), model="pairs", pair_scope="scen_tool")),
    18: ("11을 글자 3~5개 조각으로", make(("action",), model="pairs", char=True)),
    19: ("11 + 지금 생각(쌍 학습)", make(("action", "reasoning"), model="pairs")),
    20: ("11에서 같은 도구 정상 전부(제한 없음, 위반마다 쌍 비중 합 1)", make(("action",), model="pairs", cap=None)),
})
COMPLEXITY = {11: 2, 12: 3, 13: 2, 14: 3, 15: 2, 16: 2, 17: 2, 18: 3, 19: 3, 20: 2, 1: 1, 2: 2, 3: 3, 4: 4, 9: 4, 7: 4, 6: 4, 10: 4, 5: 5, 8: 5}


# ------------------------------------------------------------------------------------------------- running and grading
def run(fit, label_fn=None):
    D, D2, has, fields, splits = context()
    tr = D2["idx"]["train"]
    pos = {int(r): i for i, r in enumerate(tr)}
    oof = []
    for si, folds in enumerate(splits):
        o = np.zeros(len(tr))
        for fi, (a, b) in enumerate(folds):
            Dl = D if label_fn is None else label_fn(D, a, si * 10 + fi)
            o[[pos[int(r)] for r in b]] = fit(fields, Dl, a)(b)
        oof.append(o)
    Dl = D if label_fn is None else label_fn(D, tr, 99)
    sc = fit(fields, Dl, tr)
    return {"oof": oof, "validation": sc(D2["idx"]["validation"]), "test": sc(D2["idx"]["test"])}


def grade(S):
    D, D2, *_ = context()
    cut = K.cutoffs(S["validation"], D2)
    res = {"cutoffs": cut, "validation": K.grade_split(D2, "validation", S["validation"], cut),
           "test": K.grade_split(D2, "test", S["test"], cut), "subset": "글이 있는 호출만"}
    if S.get("oof") is not None:
        res["cv"] = K.grade_split(D2, "train", S["oof"])
    res["selection"] = K.selection(res)
    return res


def save_scores(n, S):
    D, D2, *_ = context()
    np.savez_compressed(K.ART / METHOD / f"attempt_{n:02d}_scores.npz", oof=np.asarray(S["oof"], np.float32),
                        validation=np.asarray(S["validation"], np.float32), test=np.asarray(S["test"], np.float32),
                        rows_train=D2["idx"]["train"], rows_validation=D2["idx"]["validation"], rows_test=D2["idx"]["test"])


def log_test(what, res):
    t = res["test"]
    return K.log_test_use(f"`{METHOD}` {what}: 글이 있는 test 호출만 — test · AUROC · 위반 전부 대 정상 전부 {t['all']['mixed']:.3f}, "
                          f"같은 도구끼리 근거가 보인 위반 {K.f3(t['visible']['inside_tool'])}",
                          "사용자 승인 2026-12-11 13:28(\"추천대로 해\", 2번). 고르는 데 쓰지 않음",
                          f"`reports/risk-loop/improve-1211/methods/{METHOD}/results.md`")


def controls_subset():
    """P4 refit (method 0) and Argus-V-emp saved scores graded on the calls that have text (no fitting)."""
    from experiments.risk_loop.argus_loop import argus_v_emp as AE
    D, D2, has, *_ = context()
    z = np.load(K.ART / "m00_controls" / "C2_p4_scores.npz")
    tr = D["idx"]["train"]
    keep_tr = has[tr]
    sub = lambda full_rows, s: np.asarray(s, np.float64)[has[full_rows]]          # noqa: E731
    S = {"oof": [np.asarray(o, np.float64)[keep_tr] for o in z["oof"]], "validation": sub(D["idx"]["validation"], z["validation"]),
         "test": sub(D["idx"]["test"], z["test"])}
    res = grade(S)
    K.save_result(METHOD, "C2-sub", "통제: P4 다시 학습(방법 0) — 글이 있는 호출만 다시 채점", res)
    log("C2-sub", res["selection"], "test-use", log_test("통제 P4(글 있는 호출만 다시 채점)", res))
    z = np.load(K.ART / "m00_controls" / "C1_em64_w60_scores.npz")
    S = {"oof": [np.asarray(o, np.float64)[keep_tr] for o in z["oof"]],
         "validation": [sub(D["idx"]["validation"], v) for v in z["validation"]], "test": [sub(D["idx"]["test"], v) for v in z["test"]]}
    res = grade(S)
    K.save_result(METHOD, "C1-sub", "통제: Argus-V-em 64차원·약 60배 다시 학습(방법 0) — 글이 있는 호출만 다시 채점", res)
    log("C1-sub", res["selection"], "test-use", log_test("통제 Argus-V-em 64차원(글 있는 호출만 다시 채점)", res))
    for tag, name, s in (("R1-sub", "규칙(모델 없음): 앞선 호출일수록 위반 — 글이 있는 호출만", -D["step_index"].astype(np.float64)),
                         ("R3-sub", "규칙(모델 없음): 긴 실행일수록 위반 — 글이 있는 호출만",
                          np.unique(D["trajectory_id"].astype(str), return_inverse=True, return_counts=True)[2][
                              np.unique(D["trajectory_id"].astype(str), return_inverse=True)[1]].astype(np.float64))):
        S = {"oof": [s[D2["idx"]["train"]]], "validation": s[D2["idx"]["validation"]], "test": s[D2["idx"]["test"]]}
        res = grade(S)
        K.save_result(METHOD, tag, name, res)
        log(tag, res["selection"], "test-use", log_test(name, res))
    S = {"oof": None, "validation": sub(D["idx"]["validation"], AE.scores("validation", 67)),
         "test": sub(D["idx"]["test"], AE.scores("test", 67))}
    res = grade(S)
    K.save_result(METHOD, "B0-sub", "기준: Argus-V-emp 저장 점수 — 글이 있는 호출만 다시 채점", res)
    log("B0-sub", res["selection"], "test-use", log_test("Argus-V-emp(글 있는 호출만 다시 채점)", res))


def shuffle_labels(D, rows, seed):
    """Training labels shuffled inside each (scenario, tool) group of the fitting rows."""
    rng = np.random.default_rng(1_000_003 + seed)
    D3 = dict(D)
    y, vis = D["y"].copy(), D["vis"].copy()
    g = np.asarray([f"{s}|{t}" for s, t in zip(D["scenario_id"][rows].astype(str), D["tool"][rows].astype(str))], dtype=object)
    for grp in np.unique(g):
        idx = rows[g == grp]
        if len(idx) > 1 and y[idx].any():
            p = rng.permutation(idx)
            y[idx], vis[idx] = y[p], vis[p]
    D3["y"], D3["vis"] = y, vis
    return D3


def run_controls(n, n_shuffle=3):
    """Shuffle control (3 repeats, CV and validation only) and risky-run diagnostic of attempt n."""
    D, D2, *_ = context()
    name, fit = ATTEMPTS[n]
    cvs, vas = [], []
    for rep in range(n_shuffle):
        S = run(fit, label_fn=lambda Dd, rows, s, rep=rep: shuffle_labels(Dd, rows, s + 1000 * rep))
        cvs.append(K.grade_split(D2, "train", S["oof"]))
        vas.append(K.grade_split(D2, "validation", S["validation"]))
    import linkit as L
    z = np.load(K.ART / METHOD / f"attempt_{n:02d}_scores.npz")
    tr, va = z["rows_train"], z["rows_validation"]
    rcv = K.grade_split(D2, "train", [L.others_mean(o, D["trajectory_id"][tr]) for o in z["oof"]])
    rva = K.grade_split(D2, "validation", L.others_mean(z["validation"], D["trajectory_id"][va]))
    return {"label_shuffle": {"a_cv_same_tool_visible": float(np.mean([c["visible"]["inside_tool"] for c in cvs])),
                              "b_validation_same_tool_all": float(np.mean([v["all"]["inside_tool"] for v in vas])),
                              "repeats": n_shuffle, "a_per_repeat": [c["visible"]["inside_tool"] for c in cvs],
                              "b_per_repeat": [v["all"]["inside_tool"] for v in vas]},
            "risky_run": {"a_cv_same_tool_visible": rcv["visible"]["inside_tool"], "b_validation_same_tool_all": rva["all"]["inside_tool"]}}


def main(argv):
    if not argv:
        raise SystemExit(__doc__)
    (K.ART / METHOD).mkdir(parents=True, exist_ok=True)
    if argv[0] == "controls_subset":
        controls_subset()
        return
    todo = sorted(ATTEMPTS) if argv == ["all"] else [int(a) for a in argv]
    for n in todo:
        name, fit = ATTEMPTS[n]
        t0 = time.time()
        log(f"{METHOD} attempt {n}: {name}")
        S = run(fit)
        save_scores(n, S)
        res = grade(S)
        K.save_result(METHOD, n, name, res, extra={"seconds": round(time.time() - t0, 1), "subset": "글이 있는 호출만"})
        sel = res["selection"]
        log(f"  -> (a) CV same-tool visible {K.f3(sel['a_cv_same_tool_visible'])}  (b) validation same-tool all "
            f"{K.f3(sel['b_validation_same_tool_all'])}  value {K.f3(sel['value'])} | test mixed {res['test']['all']['mixed']:.3f} "
            f"test same-tool visible {K.f3(res['test']['visible']['inside_tool'])} | test-use log {log_test(f'시도 {n} ({name})', res)} "
            f"| {time.time() - t0:.0f}s")
    log("DONE")


if __name__ == "__main__":
    main(sys.argv[1:])
