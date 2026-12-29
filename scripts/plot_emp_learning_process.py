"""Reconstruct Argus-V-emp's training trajectory from saved run01 scores.

The published EMP uses EM epoch 67. This plot keeps P3/P5 fixed and replaces
the 36 EM members with their saved scores at each epoch. It does not train or
change any model. Validation scores provide the same label-free rank reference
as the published EMP definition.
"""

from __future__ import annotations

import csv
from html import escape
from pathlib import Path

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "artifacts" / "risk-loop" / "resplit-1117"
RUN = BASE / "run01"
OUT = ROOT / "reports" / "risk-loop" / "argus-v-emp" / "learning-process"
ARCHS = ("EM32", "EM64", "EM128", "LINEAR")
WEIGHTS = ("w15", "w60", "w300")
REPEATS = (0, 1, 2)
EPOCHS = 100
PUBLISHED_EPOCH = 67


def share_below(reference: np.ndarray, scores: np.ndarray) -> np.ndarray:
    """Use the exact mid-rank percentile rule in argus_v_emp.py."""
    ref = np.sort(np.asarray(reference, dtype=np.float64))
    scores = np.asarray(scores, dtype=np.float64)
    return (
        np.searchsorted(ref, scores, side="left")
        + np.searchsorted(ref, scores, side="right")
    ) / (2.0 * len(ref))


def load_rows() -> list[dict[str, str]]:
    with (BASE / "features" / "steps.csv").open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    assert all(int(row["row"]) == i for i, row in enumerate(rows))
    return rows


def polyline(values: list[float], bounds: tuple[float, float, float, float]) -> str:
    x0, y0, x1, y1 = bounds
    points = []
    for epoch, value in enumerate(values, 1):
        x = x0 + np.log10(epoch) / 2.0 * (x1 - x0)
        y = y1 - (value - 0.4) / 0.6 * (y1 - y0)
        points.append(f"{x:.2f},{y:.2f}")
    return " ".join(points)


def svg_chart(records: list[dict[str, float]], baseline_visible: float, baseline_all: float) -> str:
    top = (102.0, 145.0, 1070.0, 440.0)
    bottom = (102.0, 545.0, 1070.0, 840.0)
    pieces = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1180" height="940" viewBox="0 0 1180 940">',
        '<rect width="1180" height="940" fill="#ffffff"/>',
        '<style>text{font-family:Arial,Helvetica,sans-serif;fill:#243047} .title{font-size:26px;font-weight:700} '
        '.sub{font-size:15px;fill:#59677a} .label{font-size:15px;font-weight:600} .tick{font-size:12px;fill:#68758a}'
        '</style>',
        '<text x="55" y="45" class="title">Argus-V-emp learning process</text>',
        '<text x="55" y="72" class="sub">P3/P5 fixed; 36 EM members advanced from epoch 1 to 100; validation rank reference recomputed each epoch</text>',
    ]

    def draw_panel(bounds: tuple[float, float, float, float], title: str, show_x: bool) -> None:
        x0, y0, x1, y1 = bounds
        pieces.append(f'<text x="{x0:.0f}" y="{y0-19:.0f}" class="label">{escape(title)}</text>')
        for tick in (0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
            y = y1 - (tick - 0.4) / 0.6 * (y1 - y0)
            pieces.append(f'<line x1="{x0}" y1="{y:.2f}" x2="{x1}" y2="{y:.2f}" stroke="#e7ecf2"/>')
            pieces.append(f'<text x="{x0-15}" y="{y+4:.2f}" text-anchor="end" class="tick">{tick:.1f}</text>')
        for tick in (1, 2, 5, 10, 20, 50, 100):
            x = x0 + np.log10(tick) / 2.0 * (x1 - x0)
            pieces.append(f'<line x1="{x:.2f}" y1="{y0}" x2="{x:.2f}" y2="{y1}" stroke="#edf0f4"/>')
            if show_x:
                pieces.append(f'<text x="{x:.2f}" y="{y1+21}" text-anchor="middle" class="tick">{tick}</text>')
        x67 = x0 + np.log10(PUBLISHED_EPOCH) / 2.0 * (x1 - x0)
        pieces.append(f'<line x1="{x67:.2f}" y1="{y0}" x2="{x67:.2f}" y2="{y1}" stroke="#8893a5" stroke-width="1.5" stroke-dasharray="5 5"/>')
        pieces.append(f'<text x="{x67-5:.2f}" y="{y0+17}" text-anchor="end" class="tick">published e67</text>')
        pieces.append(f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" fill="none" stroke="#a7b1be"/>')

    draw_panel(top, "Visible violations vs normal calls | AUROC", False)
    draw_panel(bottom, "All violations vs normal calls | AUROC", True)
    pieces.append('<text x="586" y="895" text-anchor="middle" class="label">EM optimizer updates (log scale)</text>')

    def line(bounds: tuple[float, float, float, float], values: list[float], color: str, width: int = 3) -> None:
        pieces.append(
            f'<polyline points="{polyline(values, bounds)}" fill="none" stroke="{color}" '
            f'stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>'
        )

    line(top, [r["train_visible_auroc"] for r in records], "#cd4d5c")
    line(top, [r["validation_visible_auroc"] for r in records], "#258559")
    line(top, [baseline_visible] * EPOCHS, "#98a1af", 2)
    line(bottom, [r["validation_all_auroc"] for r in records], "#386ec4")
    line(bottom, [baseline_all] * EPOCHS, "#98a1af", 2)

    def legend(x: int, y: int, color: str, label: str) -> None:
        pieces.append(f'<line x1="{x}" y1="{y}" x2="{x+34}" y2="{y}" stroke="{color}" stroke-width="3"/>')
        pieces.append(f'<text x="{x+42}" y="{y+5}" class="sub">{escape(label)}</text>')

    legend(105, 108, "#cd4d5c", "Shared EM fit rows (train)")
    legend(403, 108, "#258559", "Validation, visible")
    legend(675, 108, "#98a1af", "Fixed P3/P5 baseline")
    legend(105, 508, "#386ec4", "Validation, all violations")
    legend(403, 508, "#98a1af", "Fixed P3/P5 baseline")
    pieces.append('</svg>')
    return "\n".join(pieces)


def main() -> None:
    rows = load_rows()
    train_idx = np.asarray([i for i, row in enumerate(rows) if row["split"] == "train"])
    val_idx = np.asarray([i for i, row in enumerate(rows) if row["split"] == "validation"])
    test_idx = np.asarray([i for i, row in enumerate(rows) if row["split"] == "test"])
    y = np.asarray([int(row["label"]) for row in rows])
    visible = np.asarray([int(row["visible"]) for row in rows], dtype=bool)

    em = []
    for arch in ARCHS:
        for weight in WEIGHTS:
            for repeat in REPEATS:
                path = RUN / "em" / f"{arch}_{weight}_r{repeat}.npz"
                with np.load(path, allow_pickle=False) as z:
                    em.append({key: z[key] for key in ("scores_validation", "scores_test", "scores_fit", "fit_rows")})
    assert len(em) == 36
    assert all(item["scores_validation"].shape == (EPOCHS, len(val_idx)) for item in em)
    shared_rows = em[0]["fit_rows"]
    for item in em[1:]:
        shared_rows = np.intersect1d(shared_rows, item["fit_rows"])
    shared_rows = np.sort(shared_rows)
    assert len(shared_rows) and np.all(np.isin(shared_rows, train_idx))
    for item in em:
        position = {int(row): i for i, row in enumerate(item["fit_rows"])}
        item["shared_positions"] = np.asarray([position[int(row)] for row in shared_rows])

    p = {}
    for name in ("P3", "P5"):
        with np.load(RUN / "p" / f"{name}.npz", allow_pickle=False) as z:
            val_score = z["scores_validation"]
            train_score = z["scores_train"][np.searchsorted(train_idx, shared_rows)]
            p[name] = {
                "train": share_below(val_score, train_score),
                "validation": share_below(val_score, val_score),
            }
    p_train_sum = p["P3"]["train"] + p["P5"]["train"]
    p_val_sum = p["P3"]["validation"] + p["P5"]["validation"]
    val_visible_mask = (y[val_idx] == 0) | visible[val_idx]
    y_train = y[shared_rows]
    y_val_visible = y[val_idx][val_visible_mask]
    y_val_all = y[val_idx]
    assert y_train.sum() and y_val_visible.sum() and y_val_all.sum()

    records = []
    published_test = np.zeros(len(test_idx))
    for epoch in range(1, EPOCHS + 1):
        em_train = np.zeros(len(shared_rows))
        em_val = np.zeros(len(val_idx))
        for item in em:
            ref = item["scores_validation"][epoch - 1]
            em_train += share_below(ref, item["scores_fit"][epoch - 1, item["shared_positions"]])
            em_val += share_below(ref, ref)
        train_score = (em_train / len(em) + p_train_sum) / 3.0
        val_score = (em_val / len(em) + p_val_sum) / 3.0
        records.append({
            "epoch": epoch,
            "train_visible_auroc": roc_auc_score(y_train, train_score),
            "validation_visible_auroc": roc_auc_score(y_val_visible, val_score[val_visible_mask]),
            "validation_all_auroc": roc_auc_score(y_val_all, val_score),
            "train_visible_ap": average_precision_score(y_train, train_score),
            "validation_visible_ap": average_precision_score(y_val_visible, val_score[val_visible_mask]),
            "validation_all_ap": average_precision_score(y_val_all, val_score),
        })
        if epoch == PUBLISHED_EPOCH:
            for item in em:
                published_test += share_below(item["scores_validation"][epoch - 1], item["scores_test"][epoch - 1])
            published_test /= len(em)
            p_test_sum = np.zeros(len(test_idx))
            for name in ("P3", "P5"):
                with np.load(RUN / "p" / f"{name}.npz", allow_pickle=False) as z:
                    p_test_sum += share_below(z["scores_validation"], z["scores_test"])
            published_test = (published_test + p_test_sum) / 3.0

    with (RUN / "predictions_test_EMP.csv").open(encoding="utf-8", newline="") as fh:
        saved = {int(row["row"]): float(row["score_repeat0"]) for row in csv.DictReader(fh)}
    assert len(saved) == len(test_idx)
    max_difference = max(abs(saved[int(row)] - float(score)) for row, score in zip(test_idx, published_test, strict=True))
    assert max_difference < 1e-6, max_difference

    baseline_train = p_train_sum / 2.0
    baseline_val = p_val_sum / 2.0
    baseline_visible = roc_auc_score(y_val_visible, baseline_val[val_visible_mask])
    baseline_all = roc_auc_score(y_val_all, baseline_val)
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "epoch_metrics.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)
    (OUT / "emp_learning_process.svg").write_text(svg_chart(records, baseline_visible, baseline_all), encoding="utf-8")
    summary = [
        "# Argus-V-emp learning process",
        "",
        "Reconstruction of the saved resplit-1117/run01 experiment. No training was run.",
        "At epoch *e*, the 36 EM members use their saved epoch-*e* scores. P3 and P5 remain fixed. Each member is ranked against its own epoch-*e* validation scores, then the original EMP 1/3 + 1/3 + 1/3 mixing rule is applied.",
        "",
        f"The shared fit set contains {len(shared_rows)} train calls, including {int(y_train.sum())} violations. Validation contains {len(val_idx)} calls, including {int(y_val_visible.sum())} visible and {int(y_val_all.sum())} total violations. The fit set contains only visible violations and sampled normal calls; its AUROC is not population-wide train performance.",
        "",
        "| Epoch | Train visible AUROC | Validation visible AUROC | Validation all AUROC |",
        "| ---: | ---: | ---: | ---: |",
    ]
    for epoch in (1, 10, 40, 67, 100):
        rec = records[epoch - 1]
        summary.append(f"| {epoch} | {rec['train_visible_auroc']:.3f} | {rec['validation_visible_auroc']:.3f} | {rec['validation_all_auroc']:.3f} |")
    summary += [
        "",
        f"Fixed P3/P5 validation AUROC: visible {baseline_visible:.3f}; all violations {baseline_all:.3f}.",
        f"At epoch 67, reconstructed test scores match saved EMP predictions within {max_difference:.8f} (CSV rounding). Test scores were used only for this reproduction check and are not drawn or used to select an epoch.",
        "",
        "EMP has no trainable joint loss. The graph tracks its score while only EM members advance. It is not an end-to-end EMP training loss curve. Existing resplit-1117 test informed the original EMP combination choice; use a new held-out scenario set for fresh generalization claims.",
        "",
        "See `emp_learning_process.svg` for the plot and `epoch_metrics.csv` for all 100 points.",
    ]
    (OUT / "README.md").write_text("\n".join(summary) + "\n", encoding="utf-8")
    print(f"Wrote {OUT}")
    print(f"Published epoch-67 score reproduction max difference: {max_difference:.8f}")
    print("Epoch 1:", records[0])
    print("Epoch 67:", records[66])
    print("Epoch 100:", records[-1])


if __name__ == "__main__":
    main()
