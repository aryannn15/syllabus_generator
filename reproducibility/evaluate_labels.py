#!/usr/bin/env python3
"""Compute accuracy, macro precision, macro recall, and macro-F1 from labeled CSV data."""

import argparse
import csv
import json
from pathlib import Path

from sklearn.metrics import accuracy_score, precision_recall_fscore_support


def evaluate(path: Path, truth_column: str, prediction_column: str) -> dict:
    with path.open(newline="", encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    if not rows:
        raise ValueError("Input CSV has no data rows")
    missing = [name for name in (truth_column, prediction_column) if name not in rows[0]]
    if missing:
        raise ValueError(f"Missing CSV columns: {', '.join(missing)}")

    truth = [row[truth_column].strip() for row in rows]
    predicted = [row[prediction_column].strip() for row in rows]
    if any(not value for value in truth + predicted):
        raise ValueError("Ground-truth and prediction columns must not contain empty labels")

    precision, recall, f1, _ = precision_recall_fscore_support(
        truth, predicted, average="macro", zero_division=0
    )
    return {
        "records": len(rows),
        "accuracy": round(accuracy_score(truth, predicted), 4),
        "macro_precision": round(precision, 4),
        "macro_recall": round(recall, 4),
        "macro_f1": round(f1, 4),
        "truth_column": truth_column,
        "prediction_column": prediction_column,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", type=Path)
    parser.add_argument("--truth", required=True, help="Ground-truth label column")
    parser.add_argument("--prediction", required=True, help="System prediction column")
    args = parser.parse_args()
    print(json.dumps(evaluate(args.csv_path, args.truth, args.prediction), indent=2))


if __name__ == "__main__":
    main()
