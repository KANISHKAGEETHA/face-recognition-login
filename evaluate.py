"""Evaluate Python recognition on a private CSV of consented image pairs."""
import argparse
import csv
import json
from pathlib import Path
from recognition import encode_bgr, compare, FaceError

def divide(n, d):
    return n / d if d else None

def evaluate(manifest):
    import cv2
    counts = dict(tp=0, tn=0, fp=0, fn=0)
    failed = 0
    with manifest.open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            expected = row["expected_match"].strip()
            if expected not in {"0", "1"}:
                raise ValueError("expected_match must be 0 or 1")
            genuine = expected == "1"
            try:
                enrolled = encode_bgr(cv2.imread(str(manifest.parent / row["enrollment"])))
                probe = encode_bgr(cv2.imread(str(manifest.parent / row["probe"])))
                predicted = compare(enrolled, probe)["matched"]
            except FaceError:
                failed += 1
                predicted = False
            counts["tp" if genuine and predicted else
                   "fn" if genuine else "fp" if predicted else "tn"] += 1
    tp, tn, fp, fn = (counts[key] for key in ("tp", "tn", "fp", "fn"))
    total = tp + tn + fp + fn
    return {**counts, "total": total, "failed_captures": failed,
            "accuracy": divide(tp + tn, total),
            "precision": divide(tp, tp + fp),
            "recall": divide(tp, tp + fn),
            "f1": divide(2 * tp, 2 * tp + fp + fn),
            "false_acceptance_rate": divide(fp, fp + tn),
            "false_rejection_rate": divide(fn, fn + tp)}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    print(json.dumps(evaluate(parser.parse_args().manifest), indent=2))
