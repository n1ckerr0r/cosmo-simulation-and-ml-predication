from __future__ import annotations

import argparse
import json
import pickle
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from dataset import (
    DATASET_FILENAMES,
    DT_BY_SCENARIO,
    FEATURE_COLUMNS,
    POSITION_COLUMNS,
    PROJECT_ROOT,
    TARGET_COLUMNS,
    VISUALIZATION_DIR,
    create_feature_frame,
    dataset_exists,
    iter_dataset_chunks,
    read_dataset,
    sample_dataset_rows,
    scenario_id_from_filename,
    scenario_name_from_filename,
)


MODEL_DIR = PROJECT_ROOT / "models"
PREDICTION_DIR = PROJECT_ROOT / "predictions"
VISUALIZATION_DATA_DIR = VISUALIZATION_DIR / "data"

TRAIN_COLUMNS = [
    "step",
    *FEATURE_COLUMNS,
    *TARGET_COLUMNS,
]


class Standardizer:
    def fit(self, X: np.ndarray) -> "Standardizer":
        self.mean_ = X.mean(axis=0)
        self.scale_ = X.std(axis=0)
        self.scale_[self.scale_ == 0] = 1.0
        return self

    def transform(self, X: np.ndarray) -> np.ndarray:
        return (X - self.mean_) / self.scale_

    def fit_transform(self, X: np.ndarray) -> np.ndarray:
        return self.fit(X).transform(X)


class RidgeDeltaModel:
    def __init__(self, name: str, alpha: float = 1.0, polynomial: bool = False):
        self.name = name
        self.alpha = alpha
        self.polynomial = polynomial
        self.scaler = Standardizer()

    def _expand(self, X: np.ndarray) -> np.ndarray:
        if not self.polynomial:
            return X

        selected = X[:, : min(12, X.shape[1])]
        return np.hstack([X, selected * selected])

    def fit(self, X: np.ndarray, y_delta: np.ndarray) -> "RidgeDeltaModel":
        expanded = self._expand(X)
        scaled = self.scaler.fit_transform(expanded)
        design = np.c_[np.ones(len(scaled)), scaled]
        regularizer = self.alpha * np.eye(design.shape[1])
        regularizer[0, 0] = 0
        self.coef_ = np.linalg.solve(
            design.T @ design + regularizer,
            design.T @ y_delta,
        )
        return self

    def predict_delta(self, X: np.ndarray) -> np.ndarray:
        expanded = self._expand(X)
        scaled = self.scaler.transform(expanded)
        design = np.c_[np.ones(len(scaled)), scaled]
        return design @ self.coef_

    def predict_next(self, frame: pd.DataFrame) -> np.ndarray:
        X = frame[FEATURE_COLUMNS].to_numpy(dtype="float64")
        current = frame[POSITION_COLUMNS].to_numpy(dtype="float64")
        return current + self.predict_delta(X)

    def export_for_browser(self) -> dict:
        return {
            "name": self.name,
            "alpha": self.alpha,
            "polynomial": self.polynomial,
            "featureColumns": FEATURE_COLUMNS,
            "positionColumns": POSITION_COLUMNS,
            "mean": self.scaler.mean_.tolist(),
            "scale": self.scaler.scale_.tolist(),
            "coef": self.coef_.tolist(),
            "expandedFeatureCount": int(len(self.scaler.mean_)),
        }


class VelocityBaseline:
    name = "velocity_baseline"

    def fit(self, X: np.ndarray, y_delta: np.ndarray) -> "VelocityBaseline":
        return self

    def predict_delta(self, X: np.ndarray) -> np.ndarray:
        scenario_ids = X[:, FEATURE_COLUMNS.index("scenario_id")].astype(int)
        vx = X[:, FEATURE_COLUMNS.index("vx")]
        vy = X[:, FEATURE_COLUMNS.index("vy")]
        vz = X[:, FEATURE_COLUMNS.index("vz")]
        ax = X[:, FEATURE_COLUMNS.index("ax")]
        ay = X[:, FEATURE_COLUMNS.index("ay")]
        az = X[:, FEATURE_COLUMNS.index("az")]
        dt = np.array([DT_BY_SCENARIO.get(int(sid), 0.01) for sid in scenario_ids])
        return np.c_[
            vx * dt + 0.5 * ax * dt * dt,
            vy * dt + 0.5 * ay * dt * dt,
            vz * dt + 0.5 * az * dt * dt,
        ]

    def predict_next(self, frame: pd.DataFrame) -> np.ndarray:
        X = frame[FEATURE_COLUMNS].to_numpy(dtype="float64")
        current = frame[POSITION_COLUMNS].to_numpy(dtype="float64")
        return current + self.predict_delta(X)

    def export_for_browser(self) -> dict:
        return {
            "name": self.name,
            "type": "velocity_baseline",
            "featureColumns": FEATURE_COLUMNS,
            "dtByScenario": DT_BY_SCENARIO,
            "defaultDt": 0.01,
        }


class MeanDeltaByBodyModel:
    name = "mean_delta_by_scenario_body"

    def fit(self, frame: pd.DataFrame) -> "MeanDeltaByBodyModel":
        delta = (
            frame[TARGET_COLUMNS].to_numpy(dtype="float64")
            - frame[POSITION_COLUMNS].to_numpy(dtype="float64")
        )
        keys = frame[["scenario_id", "body"]].astype(int).to_numpy()
        self.global_delta_ = delta.mean(axis=0)
        self.lookup_ = {}
        for scenario_id, body in sorted({tuple(row) for row in keys}):
            mask = (keys[:, 0] == scenario_id) & (keys[:, 1] == body)
            self.lookup_[(int(scenario_id), int(body))] = delta[mask].mean(axis=0)
        return self

    def predict_next(self, frame: pd.DataFrame) -> np.ndarray:
        current = frame[POSITION_COLUMNS].to_numpy(dtype="float64")
        deltas = []
        for _, row in frame.iterrows():
            key = (int(row["scenario_id"]), int(row["body"]))
            deltas.append(self.lookup_.get(key, self.global_delta_))
        return current + np.vstack(deltas)


@dataclass
class Evaluation:
    model_name: str
    mae: float
    rmse: float
    r2: float
    max_error: float
    radius_mae: float


def split_train_validation(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    frame = frame.sort_values(["scenario_id", "body", "step"]).reset_index(drop=True)
    train_parts = []
    validation_parts = []
    for _, group in frame.groupby(["scenario_id", "body"], sort=True):
        split_at = max(1, int(len(group) * 0.8))
        train_parts.append(group.iloc[:split_at])
        validation_parts.append(group.iloc[split_at:])
    return pd.concat(train_parts), pd.concat(validation_parts)


def build_training_frame(max_rows_per_dataset: int) -> pd.DataFrame:
    frames = []
    for filename in DATASET_FILENAMES:
        if not dataset_exists(filename):
            print(f"skip missing dataset: {filename}")
            continue
        print(f"sampling {filename}")
        sampled = sample_dataset_rows(
            filename,
            max_rows=max_rows_per_dataset,
            usecols=TRAIN_COLUMNS,
        )
        sampled = sampled.dropna()
        frames.append(sampled)
        print(f"  rows: {len(sampled)}")

    if not frames:
        raise RuntimeError("No datasets found for training.")
    return pd.concat(frames, ignore_index=True)


def fit_models(train: pd.DataFrame) -> list:
    X = train[FEATURE_COLUMNS].to_numpy(dtype="float64")
    y_delta = (
        train[TARGET_COLUMNS].to_numpy(dtype="float64")
        - train[POSITION_COLUMNS].to_numpy(dtype="float64")
    )
    models = [
        VelocityBaseline().fit(X, y_delta),
        MeanDeltaByBodyModel().fit(train),
        RidgeDeltaModel("ridge_delta", alpha=0.5).fit(X, y_delta),
        RidgeDeltaModel("polynomial_ridge_delta", alpha=3.0, polynomial=True).fit(
            X,
            y_delta,
        ),
    ]
    return models


def evaluate_model(model, frame: pd.DataFrame) -> Evaluation:
    real = frame[TARGET_COLUMNS].to_numpy(dtype="float64")
    predicted = model.predict_next(frame)
    error = predicted - real
    mae = float(np.mean(np.abs(error)))
    rmse = float(np.sqrt(np.mean(error * error)))
    max_error = float(np.max(np.linalg.norm(error, axis=1)))
    total = float(np.sum((real - real.mean(axis=0)) ** 2))
    residual = float(np.sum(error * error))
    r2 = 1 - residual / total if total else 0.0
    real_radius = np.linalg.norm(real, axis=1)
    predicted_radius = np.linalg.norm(predicted, axis=1)
    radius_mae = float(np.mean(np.abs(predicted_radius - real_radius)))
    return Evaluation(model.name, mae, rmse, r2, max_error, radius_mae)


def pick_best_model(models: list, validation: pd.DataFrame):
    scored = [(model, evaluate_model(model, validation)) for model in models]
    scored.sort(key=lambda item: item[1].rmse)
    return scored[0][0], [score for _, score in scored]


def estimate_cycle_length(group: pd.DataFrame) -> int:
    if len(group) < 12:
        return len(group)

    rel_x = group["rel_x"].to_numpy(dtype="float64")
    rel_y = group["rel_y"].to_numpy(dtype="float64")
    angles = np.unwrap(np.arctan2(rel_y, rel_x))
    delta = np.abs(angles - angles[0])
    crossings = np.flatnonzero(delta >= 2 * np.pi)
    if len(crossings):
        return int(max(8, crossings[0] + 1))
    return int(max(8, min(len(group), len(group) // 2)))


def compact_rows(frame: pd.DataFrame, max_points: int) -> pd.DataFrame:
    if len(frame) <= max_points:
        return frame
    indices = np.linspace(0, len(frame) - 1, max_points, dtype=int)
    return frame.iloc[np.unique(indices)]


def primary_orbit_body(frame: pd.DataFrame) -> int:
    radii = (
        frame.groupby("body")["radius_to_center"]
        .median()
        .sort_values(ascending=False)
    )
    if radii.empty:
        return int(frame["body"].iloc[0])
    return int(radii.index[0])


def orbit_window_frame(
    filename: str,
    max_source_steps: int,
    max_points: int,
) -> tuple[pd.DataFrame, dict]:
    usecols = sorted(set(["step", "body", *FEATURE_COLUMNS, *TARGET_COLUMNS]))
    chunks = []
    orbit_body = None
    first_angle = None
    cycle_step = None
    max_step_seen = 0

    for chunk in iter_dataset_chunks(filename, usecols=usecols, chunksize=120_000):
        chunk = chunk.dropna()
        if chunk.empty:
            continue
        chunks.append(chunk)
        max_step_seen = max(max_step_seen, int(chunk["step"].max()))

        preview = pd.concat(chunks, ignore_index=True)
        if orbit_body is None and len(preview["body"].unique()) > 1:
            orbit_body = primary_orbit_body(preview)

        if orbit_body is not None:
            body_rows = preview[preview["body"] == orbit_body].sort_values("step")
            if len(body_rows) > 12:
                angles = np.unwrap(
                    np.arctan2(
                        body_rows["rel_y"].to_numpy(dtype="float64"),
                        body_rows["rel_x"].to_numpy(dtype="float64"),
                    )
                )
                if first_angle is None:
                    first_angle = float(angles[0])
                delta = np.abs(angles - first_angle)
                crossings = np.flatnonzero(delta >= 2 * np.pi)
                if len(crossings):
                    cycle_step = int(body_rows.iloc[int(crossings[0])]["step"])
                    break

        if max_step_seen >= max_source_steps:
            break

    if not chunks:
        raise RuntimeError(f"No visualization rows loaded for {filename}")

    frame = pd.concat(chunks, ignore_index=True).sort_values(["step", "body"])
    if cycle_step is not None:
        frame = frame[frame["step"] <= cycle_step]
        orbit_status = "full_orbit"
    else:
        frame = frame[frame["step"] <= min(max_source_steps, int(frame["step"].max()))]
        orbit_status = "open_path"

    unique_steps = np.array(sorted(frame["step"].unique()))
    if len(unique_steps) > max_points:
        selected_steps = set(np.linspace(0, len(unique_steps) - 1, max_points, dtype=int))
        keep_steps = {int(unique_steps[index]) for index in selected_steps}
        frame = frame[frame["step"].isin(keep_steps)]

    metadata = {
        "orbitBody": int(orbit_body if orbit_body is not None else frame["body"].iloc[0]),
        "orbitStatus": orbit_status,
        "cycleStep": cycle_step,
        "sourceSteps": int(len(unique_steps)),
        "exportedSteps": int(frame["step"].nunique()),
    }
    return frame.reset_index(drop=True), metadata


def fixed_bodies_for_scenario(scenario_id: int) -> set[int]:
    if scenario_id == 6:
        return {0}
    return set()


def calculate_accelerations_np(positions: np.ndarray, masses: np.ndarray) -> np.ndarray:
    accelerations = np.zeros_like(positions)
    for i in range(len(positions)):
        for j in range(i + 1, len(positions)):
            diff = positions[j] - positions[i]
            dist = np.linalg.norm(diff) + 1e-9
            direction_factor = diff / (dist * dist * dist)
            accelerations[i] += 6.67430e-11 * masses[j] * direction_factor
            accelerations[j] -= 6.67430e-11 * masses[i] * direction_factor
    return accelerations


def accelerations_matrix_np(positions: np.ndarray, masses: np.ndarray) -> np.ndarray:
    """Векторизованный аналог calculate_accelerations_np (то же G и сглаживание 1e-9).

    На диагонали diff == 0, поэтому самопритяжение даёт нулевой вклад, NaN не возникает.
    """
    diff = positions[None, :, :] - positions[:, None, :]
    dist = np.sqrt((diff * diff).sum(-1)) + 1e-9
    inv = 1.0 / (dist * dist * dist)
    return 6.67430e-11 * (masses[None, :, None] * diff * inv[:, :, None]).sum(axis=1)


def feature_matrix_np(
    positions: np.ndarray,
    velocities: np.ndarray,
    masses: np.ndarray,
    body_ids: np.ndarray,
    scenario_id: int,
    out: np.ndarray | None = None,
    write_static: bool = True,
) -> np.ndarray:
    """Те же 25 признаков, что create_feature_frame, но в numpy (порядок FEATURE_COLUMNS).

    Используется в быстром rollout вместо пересборки pandas-кадра на каждом шаге.
    Если передать буфер ``out`` (N, 25), значения пишутся в него на месте — это
    убирает аллокации (column_stack/np.full) в горячем цикле. ``write_static=False``
    пропускает колонки, не меняющиеся между шагами (scenario_id, body, mass, energy):
    их достаточно записать в буфер один раз до цикла.
    """
    n = masses.shape[0]
    if out is None or out.shape != (n, 25):
        out = np.empty((n, 25))

    acc = accelerations_matrix_np(positions, masses)
    total = masses.sum()
    weighted = masses[:, None]
    center = (weighted * positions).sum(0) / total
    center_v = (weighted * velocities).sum(0) / total

    if write_static:
        out[:, 0] = scenario_id
        out[:, 1] = body_ids
        out[:, 2] = masses
        out[:, 14] = 0.0
    out[:, 3:6] = positions
    out[:, 6:9] = velocities
    out[:, 9:12] = acc
    out[:, 12] = np.sqrt((velocities * velocities).sum(1))
    out[:, 13] = np.sqrt((acc * acc).sum(1))
    out[:, 15:18] = center
    rel = positions - center
    out[:, 18:21] = rel
    out[:, 21:24] = velocities - center_v
    out[:, 24] = np.sqrt((rel * rel).sum(1))
    return out


def folded_delta_predictor(model):
    """Сворачивает линейную модель (scaler + coef) в один matmul + смещение.

    predict_delta(X) = [1, (expand(X) - mean) / scale] @ coef
    эквивалентно        expand(X) @ W_eff + b_eff, где
        W_eff = coef[1:] / scale[:, None]
        b_eff = coef[0] - (mean / scale) @ coef[1:]
    Результат численно идентичен model.predict_delta, но без per-step
    вычитания/деления (transform) и конкатенации единичной колонки (np.c_).
    Для нелинейных/прочих моделей возвращаем их собственный predict_delta.
    """
    if not isinstance(model, RidgeDeltaModel):
        return model.predict_delta

    scale = model.scaler.scale_
    mean = model.scaler.mean_
    coef = model.coef_
    weight = coef[1:]
    w_eff = weight / scale[:, None]
    b_eff = coef[0] - (mean / scale) @ weight

    if not model.polynomial:
        def predict(features):
            return features @ w_eff + b_eff
        return predict

    base = len(FEATURE_COLUMNS)          # 25 исходных признаков
    w_base = w_eff[:base]
    w_square = w_eff[base:]              # веса для квадратов первых 12 признаков

    def predict(features):
        squared = features[:, :12] * features[:, :12]
        return features @ w_base + squared @ w_square + b_eff

    return predict


def velocity_rollout_from_initial_state(
    frame: pd.DataFrame,
    scenario_id: int,
    selected_steps: list[int],
) -> dict[int, np.ndarray]:
    dt = DT_BY_SCENARIO[scenario_id]
    fixed_bodies = fixed_bodies_for_scenario(scenario_id)
    first_step = int(min(selected_steps))
    last_step = int(max(selected_steps))
    initial = (
        frame[frame["step"] == first_step]
        .sort_values("body")
        .copy()
        .reset_index(drop=True)
    )

    body_ids = initial["body"].astype(int).to_numpy()
    masses = initial["mass"].to_numpy(dtype="float64")
    positions = initial[POSITION_COLUMNS].to_numpy(dtype="float64")
    velocities = initial[["vx", "vy", "vz"]].to_numpy(dtype="float64")
    initial_positions = positions.copy()
    initial_velocities = velocities.copy()
    fixed_indices = [i for i, body_id in enumerate(body_ids) if body_id in fixed_bodies]
    accelerations = calculate_accelerations_np(positions, masses)

    selected = set(int(step) for step in selected_steps)
    recorded: dict[int, np.ndarray] = {first_step: positions.copy()}

    for step in range(first_step + 1, last_step + 1):
        positions = positions + velocities * dt + 0.5 * accelerations * dt * dt
        next_accelerations = calculate_accelerations_np(positions, masses)
        velocities = velocities + next_accelerations * dt
        accelerations = next_accelerations

        for index in fixed_indices:
            positions[index] = initial_positions[index]
            velocities[index] = initial_velocities[index]
            accelerations[index] = 0

        if step in selected:
            recorded[step] = positions.copy()

    return recorded


def rollout_from_initial_state(
    model,
    frame: pd.DataFrame,
    scenario_id: int,
    selected_steps: list[int],
) -> dict[int, np.ndarray]:
    if isinstance(model, VelocityBaseline):
        return velocity_rollout_from_initial_state(frame, scenario_id, selected_steps)

    dt = DT_BY_SCENARIO[scenario_id]
    fixed_bodies = fixed_bodies_for_scenario(scenario_id)
    first_step = int(min(selected_steps))
    last_step = int(max(selected_steps))
    initial = (
        frame[frame["step"] == first_step]
        .sort_values("body")
        .copy()
        .reset_index(drop=True)
    )
    if initial.empty:
        raise RuntimeError("Initial state is empty for rollout.")

    # Состояние держим в numpy-массивах — это на порядок(и) быстрее, чем
    # пересобирать pandas-кадр и считать признаки в python-цикле на каждом шаге.
    # Признаки (feature_matrix_np) и model.predict_delta те же, что и раньше,
    # поэтому результат численно идентичен прежней реализации.
    body_ids = initial["body"].astype(int).to_numpy()
    masses = initial["mass"].to_numpy(dtype="float64")
    positions = initial[["x", "y", "z"]].to_numpy(dtype="float64")
    velocities = initial[["vx", "vy", "vz"]].to_numpy(dtype="float64")
    initial_positions = positions.copy()
    initial_velocities = velocities.copy()
    fixed_indices = [i for i, body in enumerate(body_ids) if int(body) in fixed_bodies]

    selected = set(int(step) for step in selected_steps)
    recorded: dict[int, np.ndarray] = {first_step: positions.copy()}

    # Быстрый путь — для моделей с predict_delta (RidgeDeltaModel, VelocityBaseline):
    # признаки строятся в переиспользуемый numpy-буфер, без pandas.
    if hasattr(model, "predict_delta"):
        predict_delta = folded_delta_predictor(model)  # один matmul вместо transform+concat
        feature_buffer = np.empty((len(masses), 25))
        # Статичные колонки (scenario_id, body, mass, energy) пишем один раз.
        feature_buffer[:, 0] = scenario_id
        feature_buffer[:, 1] = body_ids
        feature_buffer[:, 2] = masses
        feature_buffer[:, 14] = 0.0
        for step in range(first_step + 1, last_step + 1):
            feature_matrix_np(
                positions, velocities, masses, body_ids, scenario_id,
                out=feature_buffer, write_static=False,
            )
            next_positions = positions + predict_delta(feature_buffer)
            velocities = (next_positions - positions) / dt
            positions = next_positions

            for index in fixed_indices:
                positions[index] = initial_positions[index]
                velocities[index] = initial_velocities[index]

            if step in selected:
                recorded[step] = positions.copy()
        return recorded

    # Резервный путь — для моделей без predict_delta (например, mean_delta):
    # сохраняем прежнее поведение через pandas и predict_next.
    for step in range(first_step + 1, last_step + 1):
        state_df = pd.DataFrame({
            "body": body_ids, "mass": masses,
            "x": positions[:, 0], "y": positions[:, 1], "z": positions[:, 2],
            "vx": velocities[:, 0], "vy": velocities[:, 1], "vz": velocities[:, 2],
            "scenario_id": scenario_id,
        })
        features = create_feature_frame(state_df)
        next_positions = model.predict_next(features)
        velocities = (next_positions - positions) / dt
        positions = next_positions

        for index in fixed_indices:
            positions[index] = initial_positions[index]
            velocities[index] = initial_velocities[index]

        if step in selected:
            recorded[step] = positions.copy()

    return recorded


def create_visualization_payload(model, metrics: list[Evaluation], max_points: int) -> dict:
    scenarios = []
    for filename in DATASET_FILENAMES:
        if not dataset_exists(filename):
            continue

        print(f"exporting visualization rows for {filename}")
        df, metadata = orbit_window_frame(
            filename,
            max_source_steps=250_000,
            max_points=max_points,
        )
        df = df.sort_values(["step", "body"])
        selected_steps = [int(step) for step in sorted(df["step"].unique())]
        scenario_id = scenario_id_from_filename(filename)
        rollout = rollout_from_initial_state(
            model,
            df,
            scenario_id,
            selected_steps,
        )

        bodies = []
        for body_index, (body_id, group) in enumerate(df.groupby("body", sort=True)):
            group = group.sort_values("step")
            cycle_length = estimate_cycle_length(group)
            predicted = np.vstack(
                [
                    rollout[int(step)][body_index]
                    for step in group["step"].astype(int).to_numpy()
                ]
            )
            cycle = predicted[:cycle_length]
            cycled = np.vstack([cycle[i % len(cycle)] for i in range(len(group))])
            bodies.append(
                {
                    "body": int(body_id),
                    "mass": float(group["mass"].iloc[0]),
                    "cycleLength": int(cycle_length),
                    "initial": group.iloc[0][["x", "y", "z", "vx", "vy", "vz"]]
                    .round(6)
                    .to_dict(),
                    "real": group[["x", "y", "z"]].round(6).values.tolist(),
                    "predicted": np.round(predicted, 6).tolist(),
                    "cycled": np.round(cycled, 6).tolist(),
                }
            )

        scenarios.append(
            {
                "id": scenario_id,
                "name": scenario_name_from_filename(filename),
                "dt": DT_BY_SCENARIO[scenario_id],
                "points": int(len(df["step"].drop_duplicates())),
                "predictionMode": "rollout_from_initial_state",
                **metadata,
                "bodies": bodies,
            }
        )

    return {
        "bestModel": model.name,
        "metrics": [evaluation.__dict__ for evaluation in metrics],
        "scenarios": scenarios,
    }


def save_artifacts(model, models: list, metrics: list[Evaluation], payload: dict) -> None:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    PREDICTION_DIR.mkdir(parents=True, exist_ok=True)
    VISUALIZATION_DATA_DIR.mkdir(parents=True, exist_ok=True)

    with (MODEL_DIR / "trajectory_models.pkl").open("wb") as file:
        pickle.dump({"best_model": model, "models": models, "metrics": metrics}, file)

    with (MODEL_DIR / "browser_model.json").open("w", encoding="utf-8") as file:
        if isinstance(model, (RidgeDeltaModel, VelocityBaseline)):
            json.dump(model.export_for_browser(), file, indent=2)
        else:
            ridge = next(item for item in models if isinstance(item, RidgeDeltaModel))
            browser_model = ridge.export_for_browser()
            browser_model["note"] = f"{model.name} is not browser-portable; using ridge."
            json.dump(browser_model, file, indent=2)
        file.write("\n")

    with (PREDICTION_DIR / "metrics.json").open("w", encoding="utf-8") as file:
        json.dump([evaluation.__dict__ for evaluation in metrics], file, indent=2)
        file.write("\n")

    with (VISUALIZATION_DATA_DIR / "trajectories.json").open(
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(payload, file, ensure_ascii=False)
        file.write("\n")

    browser_model = json.loads((MODEL_DIR / "browser_model.json").read_text())
    with (VISUALIZATION_DATA_DIR / "model.json").open("w", encoding="utf-8") as file:
        json.dump(browser_model, file)
        file.write("\n")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train trajectory ML models.")
    parser.add_argument("--max-rows-per-dataset", type=int, default=20_000)
    parser.add_argument("--max-visualization-points", type=int, default=3_600)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    frame = build_training_frame(args.max_rows_per_dataset)
    train, validation = split_train_validation(frame)
    models = fit_models(train)
    best_model, metrics = pick_best_model(models, validation)

    print("\nmodel metrics:")
    for item in metrics:
        print(
            f"  {item.model_name}: "
            f"MAE={item.mae:.6g} RMSE={item.rmse:.6g} "
            f"R2={item.r2:.6g} radius_MAE={item.radius_mae:.6g} "
            f"max_error={item.max_error:.6g}"
        )
    print(f"\nbest model: {best_model.name}")

    payload = create_visualization_payload(
        best_model,
        metrics,
        max_points=args.max_visualization_points,
    )
    save_artifacts(best_model, models, metrics, payload)
    print(f"saved models: {MODEL_DIR}")
    print(f"saved browser data: {VISUALIZATION_DATA_DIR}")


if __name__ == "__main__":
    main()
