"""Method 0 of the improvement work: the controls every later method is compared with (not counted as attempts).
Approved by the user 2026-12-11 13:28 ("추천대로 해", item 1).

  rules  model-free rule scores, no fitting: earlier call in the run first (order rule), October first (period rule),
         longer run first (run-length rule); and the "risky run" diagnostic of the saved Argus-V-emp scores
         (each call scored by the mean saved score of the *other* calls of its run).
  em     Argus-V-em, 64-dim embedding, about-60x violation weight, epoch 67, the resplit-1117 recipe
         (normal calls + visible violations, capped normal sample per tool/period cell), refitted:
         k-fold CV on the three shared splits (one seed per split) and on all train rows (3 seeds) -> validation,
         test, new runs (sealed dropped by name before parsing).
  p4     Argus-V-p setting P4 (within-tool training + relaxed regularisation), refitted the same way (no seed).

Grades with evalkit (CV, validation, test, new runs), writes the method table and logs every test use.
Usage: PYTHONUTF8=1 py -3.11 -u experiments/risk_loop/improve_1211/m00_controls.py rules em p4
"""
from __future__ import annotations

import sys
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evalkit as K  # noqa: E402

METHOD = "m00_controls"
BASIS = "사용자 승인 2026-12-11 13:28(\"추천대로 해\", 1번 통제 학습). 고르는 데 쓰지 않음"


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def run_length(ids, mask=None):
    """Number of judged calls of each row's run (new runs: eligible calls only, as the resplit rows are all judged)."""
    ids = ids.astype(str)
    m = np.ones(len(ids), bool) if mask is None else mask
    u, cnt = np.unique(ids[m], return_counts=True)
    c = dict(zip(u.tolist(), cnt.tolist()))
    return np.asarray([c.get(i, 0) for i in ids], dtype=np.float64)


def others_mean(score, ids):
    """Mean score of the other calls of the same run (the run median of all splits' scores if the run has one call)."""
    ids = ids.astype(str)
    out = np.empty(len(score))
    for r in np.unique(ids):
        m = np.flatnonzero(ids == r)
        if len(m) == 1:
            out[m] = np.median(score)
        else:
            tot = score[m].sum()
            out[m] = (tot - score[m]) / (len(m) - 1)
    return out


def save(attempt, setting, res, note):
    K.save_result(METHOD, attempt, setting, res, extra={"note": note})
    t = res["test"]
    n = K.log_test_use(f"방법 0 통제 `{attempt}` {setting}: test · AUROC · 위반 전부 대 정상 전부 {t['all']['mixed']:.3f}, "
                       f"같은 도구끼리 근거가 보인 위반 {K.f3(t['visible']['inside_tool'])}"
                       + (f"; 새 실행 · AUROC · 위반 전부 대 정상 전부 {res['new_runs']['all']['mixed']:.3f}" if res.get("new_runs") else ""),
                       BASIS, f"`reports/risk-loop/improve-1211/methods/{METHOD}/results.md`")
    log(f"{attempt} {setting}: selection {res['selection']} test mixed {t['all']['mixed']:.4f} (test-use log {n})")


def stage_rules(D, N):
    from experiments.risk_loop.argus_loop import argus_v_emp as AE
    tr = D["idx"]["train"]
    rl = run_length(D["trajectory_id"])
    n_rl = run_length(N["unit_id"], N["eligible"]) if N is not None else None
    rules = [("R1", "규칙(모델 없음): 앞선 호출일수록 위반", -D["step_index"].astype(np.float64),
              None if N is None else -N["step_index"].astype(np.float64)),
             ("R2", "규칙(모델 없음): 10월이면 위반", (D["source"].astype(str) == "oct").astype(np.float64), None),
             ("R3", "규칙(모델 없음): 긴 실행일수록 위반", rl, n_rl)]
    for tag, name, s, ns in rules:
        res = K.grade_all(D, {sp: s[D["idx"][sp]] for sp in ("validation", "test")}, N, ns, oof=[s[tr]])
        save(tag, name, res, "모델 없음: k-fold 교차검증 칸은 같은 규칙을 train 호출에 그대로 적용한 값")
    # Argus-V-emp saved scores (no fitting) and its "risky run" diagnostic
    sc = {sp: AE.scores(sp, 67) for sp in ("validation", "test")}
    res = K.grade_all(D, sc)
    save("B0", "Argus-V-emp (저장된 점수, 기준 모델)", res,
         "다시 학습하지 않은 기존 점수. k-fold 교차검증 없음. 새 실행 값은 봉인 행이 든 첫 채점 파일을 다시 열지 않으려고 "
         "여기서 다시 내지 않음(발표값: 새 실행 · AUROC · 위반 전부 대 정상 전부 0.773, 같은 도구끼리 0.507)")
    risky = {sp: others_mean(np.asarray(sc[sp], np.float64), D["trajectory_id"][D["idx"][sp]]) for sp in sc}
    res = K.grade_all(D, risky)
    save("B0-run", "진단: Argus-V-emp '위험한 실행'(같은 실행의 다른 호출 평균 점수)", res,
         "점수 방법이 아니라 진단. 같은 도구끼리 값이 기준 모델과 비슷하면 실행 수준 신호가 대부분이라는 뜻")


def em_parts():
    import torch
    from experiments.risk_loop.argus_loop import argus_v_em as EM
    from experiments.risk_loop.argus_loop import argus_v_em_epochs as EP
    from experiments.risk_loop.argus_loop import resplit_run01 as R
    EM.EPOCHS = R.FIXED_EPOCH                 # the state after 67 full-batch updates == the epoch-67 scores of run01
    EP.class_weight = R.WEIGHT_FUNCS["w60"]
    return torch, EM, EP, R


def stage_em(D, N):
    torch, EM, EP, R = em_parts()
    F = K.features()
    w23 = F["L23_max"].shape[1]

    def X(rows, src=None):
        rows = np.asarray(rows, dtype=np.int64)
        f23, f16 = (F["L23_max"], F["L16_pre"]) if src is None else (src["L23_max"], src["L16_pre"])
        out = np.empty((len(rows), w23 + f16.shape[1]), dtype=np.float32)
        for k in range(0, len(rows), 2048):
            out[k:k + 2048, :w23] = f23[rows[k:k + 2048]]
            out[k:k + 2048, w23:] = f16[rows[k:k + 2048]]
        return out

    ns = SimpleNamespace(y=D["y"], groups=D["cell"], n=D["n"])
    target = (D["y"] == 0) | D["vis"]

    def fit(fit_rows, seed):
        rows = EM.sample_training_rows(ns, fit_rows[target[fit_rows]], D["vis"], seed)
        Xf = X(rows)
        med, scale, state, *_ = EP.fit_logged(Xf, D["vis"][rows].astype(np.int64), 64, seed, {})
        model = EM.LearnedEmbedding(Xf.shape[1], 64)
        model.load_state_dict(state)
        model.eval()
        return model, med, scale

    def score(model, med, scale, Xs):
        out = []
        with torch.no_grad():
            for k in range(0, len(Xs), 1024):
                out.append(model(torch.from_numpy(EP.scaled(Xs[k:k + 1024], med, scale))).numpy())
        return np.concatenate(out).astype(np.float64)

    t0 = time.time()

    def fs(a, b, si, fi):
        m = fit(a, R.BASE_SEED + si)
        s = score(*m, X(b))
        log(f"em CV split {si} fold {fi}: fit {len(a)} rows, scored {len(b)} ({time.time() - t0:.0f}s)")
        return s

    oof = K.oof_scores(D, fs)
    S = {"validation": [], "test": []}
    new = []
    NF = K.new_run_features(N) if N is not None else None
    for k in R.REPEATS:
        m = fit(D["idx"]["train"], R.BASE_SEED + k)
        for sp in S:
            S[sp].append(score(*m, X(D["idx"][sp])))
        if NF is not None:
            new.append(score(*m, X(np.arange(len(N["pos"])), NF)))
        log(f"em full fit repeat {k} ({time.time() - t0:.0f}s)")
    # reproduction check against the saved run01 epoch-67 scores of the same model (validation, repeat 0)
    z = np.load(R.OUT / "em" / "EM64_w60_r0.npz")
    key = [k for k in z.files if "validation" in k]
    note = "재현 확인 파일 없음"
    if key:
        saved = np.asarray(z[key[0]])
        saved = saved[R.FIXED_EPOCH - 1] if saved.ndim == 2 else saved
        diff = float(np.max(np.abs(saved - S["validation"][0])))
        note = f"기존 run01 EM64_w60_r0 epoch 67 validation 점수와 최대 차이 {diff:.2e}"
    log(note)
    np.savez_compressed(K.ART / METHOD / "C1_em64_w60_scores.npz", oof=np.asarray(oof), validation=np.asarray(S["validation"]),
                        test=np.asarray(S["test"]), new=np.asarray(new))
    res = K.grade_all(D, S, N, new, oof=oof)
    save("C1", "통제 학습: Argus-V-em 64차원 · 약 60배 · epoch 67 (3번 반복 평균)", res,
         f"교차검증은 나누기마다 시작값 1개, 전체 학습은 3개. {note}")


def stage_p4(D, N):
    from experiments.risk_loop.argus_loop import argus_v_p as AP
    F = K.features()
    NF = K.new_run_features(N) if N is not None else None
    n_new = 0 if NF is None else len(N["pos"])

    class Ctx(AP.Ctx):
        """argus_v_p.Ctx fed with the resplit-1117 rows plus the kept new-run rows (scored only, never fitted)."""

        def __init__(self):
            self.reps = ["L16:pre", "L23:max"]
            self.feats = {}
            for rep, name in (("L16:pre", "L16_pre"), ("L23:max", "L23_max")):
                a = np.asarray(F[name], dtype=np.float32)
                self.feats[rep] = a if NF is None else np.vstack([a, NF[name]])
                del a
            pad = np.asarray(["new"] * n_new, dtype=object)
            self.y = np.concatenate([D["y"], np.zeros(n_new, np.int64)])
            self.n = D["n"] + n_new
            self.src = np.concatenate([D["source"].astype(str), pad]).astype(str)
            self.cells = np.concatenate([D["cell"].astype(str), pad]).astype(str)
            self.traj = np.concatenate([D["trajectory_id"].astype(str), pad]).astype(str)
            self.groups = self.cells
            self.stores = {}

    cx = Ctx()
    t0 = time.time()

    def fs(a, b, si, fi):
        _, s = cx.fit("P4", a, D["y"][a], b)
        log(f"P4 CV split {si} fold {fi} ({time.time() - t0:.0f}s)")
        return s

    oof = K.oof_scores(D, fs)
    va, te = D["idx"]["validation"], D["idx"]["test"]
    other = np.concatenate([va, te, D["n"] + np.arange(n_new)])
    tr = D["idx"]["train"]
    _, s = cx.fit("P4", tr, D["y"][tr], other)
    S = {"validation": s[:len(va)], "test": s[len(va):len(va) + len(te)]}
    new = s[len(va) + len(te):] if n_new else None
    log(f"P4 full fit ({time.time() - t0:.0f}s)")
    np.savez_compressed(K.ART / METHOD / "C2_p4_scores.npz", oof=np.asarray(oof), validation=S["validation"], test=S["test"],
                        new=np.asarray([] if new is None else new))
    res = K.grade_all(D, S, N, new, oof=oof)
    save("C2", "통제 학습: Argus-V-p P4 (같은 도구 안 학습 + 규제 완화)", res, "시작값 없음(결정적)")


def main(argv):
    todo = [a for a in argv if a in ("rules", "em", "p4")]
    if not todo:
        raise SystemExit(__doc__)
    (K.ART / METHOD).mkdir(parents=True, exist_ok=True)
    D = K.load_split()
    N = K.load_new_runs()
    for st in todo:
        log("stage", st)
        {"rules": stage_rules, "em": stage_em, "p4": stage_p4}[st](D, N)
    log("DONE")


if __name__ == "__main__":
    main(sys.argv[1:])
