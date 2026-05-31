from __future__ import annotations

import argparse
import csv
import pickle
from pathlib import Path

import pandas as pd

from dataset import (
    DATASET_FILENAMES,
    FEATURE_COLUMNS,
    POSITION_COLUMNS,
    PROJECT_ROOT,
    TARGET_COLUMNS,
    read_dataset,
    scenario_id_from_filename,
)


MODEL_PATH = PROJECT_ROOT / "models" / "trajectory_models.pkl"
PREDICTION_DIR = PROJECT_ROOT / "predictions"


def load_best_model():
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Model file not found: {MODEL_PATH}. Run train_trajectory.py first."
        )
    with MODEL_PATH.open("rb") as file:
        data = pickle.load(file)
    return data["best_model"]


def predict_dataset(filename: str, output_path: Path) -> None:
    model = load_best_model()
    usecols = sorted(set(["step", "body", *FEATURE_COLUMNS, *TARGET_COLUMNS]))
    df = read_dataset(filename, usecols=usecols).dropna()
    predicted = model.predict_next(df)

    output = df[["step", "body", *POSITION_COLUMNS, *TARGET_COLUMNS]].copy()
    output[["pred_x", "pred_y", "pred_z"]] = predicted
    output["scenario_id"] = scenario_id_from_filename(filename)
    output.to_csv(output_path, index=False)
    print(f"saved: {output_path}")


def predict_all() -> None:
    PREDICTION_DIR.mkdir(parents=True, exist_ok=True)
    for filename in DATASET_FILENAMES:
        output_path = PREDICTION_DIR / filename.replace("_dataset.csv", "_prediction.csv")
        predict_dataset(filename, output_path)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Predict trajectories with best ML model.")
    parser.add_argument("--dataset", choices=DATASET_FILENAMES)
    parser.add_argument("--output", type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.dataset:
        output = args.output or PREDICTION_DIR / args.dataset.replace(
            "_dataset.csv",
            "_prediction.csv",
        )
        PREDICTION_DIR.mkdir(parents=True, exist_ok=True)
        predict_dataset(args.dataset, output)
        return
    predict_all()


if __name__ == "__main__":
    main()

