from __future__ import annotations

import csv
import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PROJECT_ROOT.parent
SOURCE_PATH = REPO_ROOT / "browser-visualization" / "data" / "trajectories.json"
OUTPUT_DIR = PROJECT_ROOT / "predictions" / "rollout"


def export_predictions() -> None:
    if not SOURCE_PATH.exists():
        raise FileNotFoundError(
            f"Prediction source not found: {SOURCE_PATH}. Run train_trajectory.py first."
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    data = json.loads(SOURCE_PATH.read_text(encoding="utf-8"))

    for scenario in data["scenarios"]:
        output_path = OUTPUT_DIR / f"{int(scenario['id']):03d}_{scenario['name']}_predicted_rollout.csv"
        with output_path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(
                file,
                fieldnames=[
                    "scenario_id",
                    "scenario_name",
                    "prediction_mode",
                    "point",
                    "body",
                    "mass",
                    "x",
                    "y",
                    "z",
                ],
            )
            writer.writeheader()

            for body in scenario["bodies"]:
                for point, coordinates in enumerate(body["predicted"]):
                    writer.writerow(
                        {
                            "scenario_id": scenario["id"],
                            "scenario_name": scenario["name"],
                            "prediction_mode": scenario.get(
                                "predictionMode",
                                "rollout_from_initial_state",
                            ),
                            "point": point,
                            "body": body["body"],
                            "mass": body["mass"],
                            "x": coordinates[0],
                            "y": coordinates[1],
                            "z": coordinates[2],
                        }
                    )

        print(f"exported: {output_path}")


if __name__ == "__main__":
    export_predictions()
