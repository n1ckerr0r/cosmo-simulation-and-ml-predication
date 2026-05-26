"""Строит сравнение реальных траекторий и ML-предсказаний для 6 сценариев."""

from __future__ import annotations

import math
import os
import sys
from pathlib import Path

import joblib
import pandas as pd

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib-cosmo-ml-compare")

import matplotlib.pyplot as plt


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
sys.path.insert(0, str(SRC_DIR))

from dataset import DATASET_FILENAMES, FEATURE_COLUMNS, scenario_id_from_filename


DATA_DIR = PROJECT_ROOT / "data"
MODEL_DIR = PROJECT_ROOT / "models"
OUTPUT_DIR = PROJECT_ROOT / "intermediate-result"

START_STEP = 0

SCENARIO_TITLES = {
    "001_binary_inward_spiral_dataset.csv": "001 binary inward spiral",
    "002_binary_collision_dataset.csv": "002 binary collision",
    "003_massive_flyby_perturbation_dataset.csv": "003 massive flyby perturbation",
    "004_sun_two_planets_dataset.csv": "004 sun and two planets",
    "005_sun_seven_planets_dataset.csv": "005 sun and seven planets",
    "006_sun_planet_moon_dataset.csv": "006 sun, planet and moon",
}


def load_models():
    model = joblib.load(MODEL_DIR / "trajectory_random_forest.joblib")
    x_scaler = joblib.load(MODEL_DIR / "trajectory_x_scaler.joblib")
    y_scaler = joblib.load(MODEL_DIR / "trajectory_y_scaler.joblib")
    target_columns = joblib.load(MODEL_DIR / "trajectory_target_columns.joblib")

    return model, x_scaler, y_scaler, target_columns


def future_steps_from_columns(target_columns: list[str]) -> list[int]:
    return sorted({int(column_name.split("_")[-1]) for column_name in target_columns})


def prediction_to_dataframe(
    prediction: list[float],
    target_columns: list[str],
    body_id: int,
) -> pd.DataFrame:
    rows = []
    values_by_column = dict(zip(target_columns, prediction))

    for future_step in future_steps_from_columns(target_columns):
        rows.append(
            {
                "step": START_STEP + future_step,
                "body": body_id,
                "x": values_by_column[f"future_x_{future_step}"],
                "y": values_by_column[f"future_y_{future_step}"],
                "z": values_by_column[f"future_z_{future_step}"],
            }
        )

    return pd.DataFrame(rows)


def load_scenario(filename: str) -> pd.DataFrame:
    path = DATA_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Dataset not found: {path}")

    df = pd.read_csv(path)
    df["scenario_id"] = scenario_id_from_filename(filename)

    return df


def trajectory_length(frame: pd.DataFrame) -> float:
    coords = frame[["x", "y", "z"]].to_numpy()
    return sum(math.dist(coords[i - 1], coords[i]) for i in range(1, len(coords)))


def select_moving_body(df: pd.DataFrame, steps: list[int]) -> int:
    """
    Выбирает тело с самой длинной реальной траекторией на окне сравнения.
    """

    candidates = df[df["step"].isin([START_STEP, *steps])]
    lengths = []

    for body, body_df in candidates.groupby("body"):
        body_df = body_df.sort_values("step")
        if len(body_df) != len(steps) + 1:
            continue
        lengths.append((trajectory_length(body_df), int(body)))

    if not lengths:
        raise ValueError("No body has all required comparison steps.")

    return max(lengths)[1]


def select_start_state(df: pd.DataFrame, filename: str, body_id: int) -> pd.DataFrame:
    selected = df[(df["body"] == body_id) & (df["step"] == START_STEP)]
    if selected.empty:
        raise ValueError(
            f"No start state for body={body_id}, step={START_STEP}, file={filename}"
        )

    return selected.iloc[[0]]


def select_actual_points(df: pd.DataFrame, steps: list[int], body_id: int) -> pd.DataFrame:
    actual = df[(df["body"] == body_id) & (df["step"].isin(steps))]
    actual = actual.sort_values("step")

    if len(actual) != len(steps):
        missing_steps = sorted(set(steps).difference(actual["step"].tolist()))
        raise ValueError(f"Missing real points for steps: {missing_steps}")

    return actual[["step", "body", "x", "y", "z"]].reset_index(drop=True)


def save_comparison_csv(
    actual: pd.DataFrame,
    predicted: pd.DataFrame,
    output_path: Path,
) -> None:
    comparison = actual.merge(
        predicted,
        on=["step", "body"],
        suffixes=("_modulation", "_prediction"),
    )
    comparison["error"] = (
        (
            comparison["x_modulation"] - comparison["x_prediction"]
        )
        ** 2
        + (
            comparison["y_modulation"] - comparison["y_prediction"]
        )
        ** 2
        + (
            comparison["z_modulation"] - comparison["z_prediction"]
        )
        ** 2
    ) ** 0.5
    comparison.to_csv(output_path, index=False)


def set_equal_axes(ax, *frames: pd.DataFrame) -> None:
    xs, ys, zs = [], [], []
    for frame in frames:
        xs.extend(frame["x"].tolist())
        ys.extend(frame["y"].tolist())
        zs.extend(frame["z"].tolist())

    x_mid = (min(xs) + max(xs)) / 2
    y_mid = (min(ys) + max(ys)) / 2
    z_mid = (min(zs) + max(zs)) / 2
    radius = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)) / 2
    radius = max(radius, 1.0)

    ax.set_xlim(x_mid - radius, x_mid + radius)
    ax.set_ylim(y_mid - radius, y_mid + radius)
    ax.set_zlim(z_mid - radius, z_mid + radius)
    ax.set_box_aspect((1, 1, 1))


def save_comparison_plot(
    actual: pd.DataFrame,
    predicted: pd.DataFrame,
    output_path: Path,
    title: str,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fig = plt.figure(figsize=(9, 8))
    ax = fig.add_subplot(111, projection="3d")

    ax.plot(
        actual["x"],
        actual["y"],
        actual["z"],
        label="modulation",
        linewidth=2.0,
    )
    ax.scatter(actual["x"].iloc[0], actual["y"].iloc[0], actual["z"].iloc[0], s=30)
    ax.scatter(actual["x"].iloc[-1], actual["y"].iloc[-1], actual["z"].iloc[-1], s=44)

    ax.plot(
        predicted["x"],
        predicted["y"],
        predicted["z"],
        label="prediction",
        linestyle="--",
        linewidth=2.0,
    )
    ax.scatter(
        predicted["x"].iloc[0],
        predicted["y"].iloc[0],
        predicted["z"].iloc[0],
        s=30,
        marker="x",
    )
    ax.scatter(
        predicted["x"].iloc[-1],
        predicted["y"].iloc[-1],
        predicted["z"].iloc[-1],
        s=44,
        marker="x",
    )

    ax.set_xlabel("X")
    ax.set_ylabel("Y")
    ax.set_zlabel("Z")
    ax.set_title(title)
    ax.legend()
    ax.grid(True)
    set_equal_axes(ax, actual, predicted)

    plt.tight_layout()
    plt.savefig(output_path, dpi=160)
    plt.close(fig)


def trajectory_rmse(actual: pd.DataFrame, predicted: pd.DataFrame) -> float:
    errors = []
    for coord in ["x", "y", "z"]:
        errors.extend((actual[coord] - predicted[coord]).tolist())

    return math.sqrt(sum(error * error for error in errors) / len(errors))


def main() -> None:
    model, x_scaler, y_scaler, target_columns = load_models()
    future_steps = future_steps_from_columns(target_columns)

    for filename in DATASET_FILENAMES:
        df = load_scenario(filename)
        steps = [START_STEP + step for step in future_steps]
        body_id = select_moving_body(df, steps)
        start_state = select_start_state(df, filename, body_id)
        X = start_state[FEATURE_COLUMNS].to_numpy(dtype="float32")
        X_scaled = x_scaler.transform(X)

        prediction_scaled = model.predict(X_scaled)
        prediction = y_scaler.inverse_transform(prediction_scaled)[0]
        predicted = prediction_to_dataframe(prediction, target_columns, body_id)
        actual = select_actual_points(df, steps, body_id)

        scenario_code = filename.split("_", 1)[0]
        csv_path = OUTPUT_DIR / f"{scenario_code}_prediction_comparison.csv"
        png_path = OUTPUT_DIR / f"{scenario_code}_prediction_comparison.png"
        title = f"{SCENARIO_TITLES[filename]}: body {body_id}"
        save_comparison_csv(actual, predicted, csv_path)
        save_comparison_plot(actual, predicted, png_path, title)

        print(
            f"saved: {csv_path}",
            f"saved: {png_path}",
            f"body={body_id}",
            f"rmse={trajectory_rmse(actual, predicted):.6f}",
        )


if __name__ == "__main__":
    main()
