"""Offline, independent QR accuracy audit. No URL model, no network requests.

Manifest CSV columns: path,label,split,group. label=benign/malicious or 0/1;
split=validation/test; group=payload/domain/source group (must not cross splits).
Paths relative to manifest. Do not use training images or labels from URLBERT.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.config import load_settings
from app.predictors.qr_model import TorchQrModel

MODES = ("legacy", "raw", "rectified")


def read_manifest(path):
    rows = []
    groups, hashes = {}, {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not {"path", "label", "split", "group"}.issubset(reader.fieldnames or []):
            raise ValueError("CSV must include path,label,split,group")
        for row in reader:
            label = {"benign": 0, "malicious": 1, "0": 0, "1": 1}.get(row["label"].strip().lower())
            split, group = row["split"].strip().lower(), row["group"].strip().lower()
            if label is None or split not in ("validation", "test") or not group:
                raise ValueError(f"Invalid label, split or group: {row}")
            p = (path.parent / row["path"]).resolve()
            digest = hashlib.sha256(p.read_bytes()).hexdigest()
            if group in groups and groups[group] != split:
                raise ValueError(f"Group leakage across splits: {group}")
            if digest in hashes:
                raise ValueError(f"Duplicate image in manifest: {p}")
            groups[group] = split
            hashes[digest] = split
            rows.append((p, label, split, group))
    for split in ("validation", "test"):
        if {r[1] for r in rows if r[2] == split} != {0, 1}:
            raise ValueError(f"Both classes required in {split}")
    return rows


def metrics(y, p, threshold):
    y = np.asarray(y, dtype=int)
    p = np.asarray(p, dtype=float)
    if y.size == 0 or y.shape != p.shape or not np.isfinite(p).all():
        raise ValueError("Invalid evaluation inputs")
    pred = p >= threshold
    tp, tn = int(((y == 1) & pred).sum()), int(((y == 0) & ~pred).sum())
    fp, fn = int(((y == 0) & pred).sum()), int(((y == 1) & ~pred).sum())
    def div(a, b):
        return a / b if b else 0.0
    recall, specificity = div(tp, tp + fn), div(tn, tn + fp)
    return dict(n=len(y), tp=tp, tn=tn, fp=fp, fn=fn,
                accuracy=div(tp+tn, len(y)), precision=div(tp, tp+fp),
                recall=recall, specificity=specificity,
                f1=div(2*tp, 2*tp+fp+fn), balanced_accuracy=(recall+specificity)/2)


def choose_threshold(y, p, recall_floor):
    # Candidates cover all distinct decision boundaries; select on validation only.
    candidates = sorted({0.0, 0.5, 1.0, *map(float, p),
                         *(float(np.nextafter(v, 1.0)) for v in p if v < 1)})
    scored = [(t, metrics(y, p, t)) for t in candidates]
    valid = [(t, m) for t, m in scored if m["recall"] >= recall_floor]
    return max(valid, key=lambda pair: (pair[1]["balanced_accuracy"], pair[1]["specificity"], -abs(pair[0]-.5)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--output", type=Path, default=Path("qr_accuracy_report.json"))
    parser.add_argument("--min-recall", type=float, default=.90)
    args = parser.parse_args()
    if not 0 <= args.min_recall <= 1:
        parser.error("--min-recall must be between 0 and 1")
    rows = read_manifest(args.manifest)
    settings = load_settings()
    model = TorchQrModel(settings.qr_dir, settings.qr)
    model._torch.set_num_threads(min(4, model._torch.get_num_threads()))
    scores = {mode: [] for mode in MODES}
    for path, label, split, group in rows:
        with Image.open(path) as image:
            for mode in MODES:
                scores[mode].append(model.malicious_probability(image, mode=mode))
    labels = np.asarray([r[1] for r in rows])
    validation = np.asarray([r[2] == "validation" for r in rows])
    reports = {}
    for mode in MODES:
        p = np.asarray(scores[mode])
        threshold, val = choose_threshold(labels[validation], p[validation], args.min_recall)
        reports[mode] = {"validation_selected_threshold": threshold,
                         "validation_at_selected_threshold": val}
    # Select preprocessing and threshold before viewing any held-out test metrics.
    winner = max(MODES, key=lambda m: (reports[m]["validation_at_selected_threshold"]["balanced_accuracy"],
                                      reports[m]["validation_at_selected_threshold"]["specificity"]))
    for mode in MODES:
        p = np.asarray(scores[mode])
        reports[mode]["test_at_configured_threshold"] = metrics(labels[~validation], p[~validation], settings.qr.threshold)
        reports[mode]["test_at_selected_threshold"] = metrics(labels[~validation], p[~validation], reports[mode]["validation_selected_threshold"])
    base = reports["legacy"]["test_at_configured_threshold"]
    chosen = reports[winner]["test_at_selected_threshold"]
    result = {"checkpoint_sha256": hashlib.sha256((settings.qr_dir / settings.qr.file).read_bytes()).hexdigest(),
              "configured_threshold": settings.qr.threshold, "min_validation_recall": args.min_recall,
              "malicious_index": settings.qr.malicious_index, "selected_on_validation": winner,
              "candidate_threshold": reports[winner]["validation_selected_threshold"],
              "test_balanced_accuracy_improves": chosen["balanced_accuracy"] > base["balanced_accuracy"],
              "test_recall_not_worse": chosen["recall"] >= base["recall"],
              "test_specificity_not_worse": chosen["specificity"] >= base["specificity"],
              "modes": reports, "warning": "No config changes made. Test set is not for repeated tuning. Verify sample independence and labels manually."}
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
