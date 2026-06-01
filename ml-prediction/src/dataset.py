from __future__ import annotations

import csv
import io
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PROJECT_ROOT.parent
DATA_DIR = PROJECT_ROOT / "data"
VISUALIZATION_DIR = REPO_ROOT / "browser-visualization"

DATASET_FILENAMES = [
    "001_binary_inward_spiral_dataset.csv",
    "002_binary_collision_dataset.csv",
    "003_massive_flyby_perturbation_dataset.csv",
    "004_sun_two_planets_dataset.csv",
    "005_sun_seven_planets_dataset.csv",
    "006_sun_planet_moon_dataset.csv",
]

FEATURE_COLUMNS = [
    "scenario_id",
    "body",
    "mass",
    "x",
    "y",
    "z",
    "vx",
    "vy",
    "vz",
    "ax",
    "ay",
    "az",
    "speed",
    "acceleration",
    "energy",
    "center_x",
    "center_y",
    "center_z",
    "rel_x",
    "rel_y",
    "rel_z",
    "rel_vx",
    "rel_vy",
    "rel_vz",
    "radius_to_center",
]

POSITION_COLUMNS = ["x", "y", "z"]
TARGET_COLUMNS = ["next_x", "next_y", "next_z"]
DT_BY_SCENARIO = {
    1: 0.01,
    2: 0.01,
    3: 0.01,
    4: 0.01,
    5: 0.001,
    6: 0.00005,
}
G = 6.67430e-11


def scenario_id_from_filename(filename: str) -> int:
    return int(filename.split("_", 1)[0])


def scenario_name_from_filename(filename: str) -> str:
    return filename.removesuffix("_dataset.csv")


def dataset_path(filename: str) -> Path:
    return DATA_DIR / filename


def dataset_parts_dir(filename: str) -> Path:
    return DATA_DIR / f"{filename}.parts"


def dataset_exists(filename: str) -> bool:
    return dataset_path(filename).exists() or dataset_parts_dir(filename).exists()


@contextmanager
def open_dataset(filename: str) -> Iterator[io.TextIOBase]:
    path = dataset_path(filename)
    if path.exists():
        with path.open("r", encoding="utf-8", newline="") as file:
            yield file
        return

    parts_dir = dataset_parts_dir(filename)
    parts = sorted(parts_dir.glob("part*"))
    if not parts:
        raise FileNotFoundError(f"Dataset not found as CSV or parts: {path}")

    class JoinedParts(io.TextIOBase):
        def __init__(self, part_paths: list[Path]):
            self.part_paths = part_paths
            self.index = 0
            self.current = None

        def readable(self) -> bool:
            return True

        def _open_next(self) -> bool:
            if self.current is not None:
                self.current.close()
                self.current = None
            if self.index >= len(self.part_paths):
                return False
            self.current = self.part_paths[self.index].open("r", encoding="utf-8")
            self.index += 1
            return True

        def read(self, size: int = -1) -> str:
            chunks = []
            remaining = size
            while size < 0 or remaining > 0:
                if self.current is None and not self._open_next():
                    break
                chunk = self.current.read(-1 if size < 0 else remaining)
                if chunk:
                    chunks.append(chunk)
                    if size > 0:
                        remaining -= len(chunk)
                    continue
                if not self._open_next():
                    break
            return "".join(chunks)

        def readline(self, size: int = -1) -> str:
            chunks = []
            remaining = size
            while size < 0 or remaining > 0:
                if self.current is None and not self._open_next():
                    break
                chunk = self.current.readline(-1 if size < 0 else remaining)
                if chunk:
                    chunks.append(chunk)
                    if chunk.endswith("\n"):
                        break
                    if size > 0:
                        remaining -= len(chunk)
                    continue
                if not self._open_next():
                    break
            return "".join(chunks)

        def close(self) -> None:
            if self.current is not None:
                self.current.close()
                self.current = None
            super().close()

    joined = JoinedParts(parts)
    try:
        yield joined
    finally:
        joined.close()


def read_dataset(filename: str, usecols: list[str] | None = None) -> pd.DataFrame:
    csv_usecols = [column for column in usecols or [] if column != "scenario_id"] or None
    with open_dataset(filename) as file:
        df = pd.read_csv(file, usecols=csv_usecols)
    df["scenario_id"] = scenario_id_from_filename(filename)
    return df


def iter_dataset_chunks(
    filename: str,
    usecols: list[str] | None = None,
    chunksize: int = 100_000,
) -> Iterator[pd.DataFrame]:
    csv_usecols = [column for column in usecols or [] if column != "scenario_id"] or None
    with open_dataset(filename) as file:
        for chunk in pd.read_csv(file, usecols=csv_usecols, chunksize=chunksize):
            chunk["scenario_id"] = scenario_id_from_filename(filename)
            yield chunk


def sample_dataset_rows(
    filename: str,
    max_rows: int,
    usecols: list[str] | None = None,
) -> pd.DataFrame:
    """Deterministically samples rows from whole CSV or split CSV parts."""

    selected_rows: list[dict[str, str]] = []
    total_rows = 0
    scenario_id = scenario_id_from_filename(filename)

    with open_dataset(filename) as file:
        reader = csv.DictReader(file)
        columns = (
            [column for column in usecols if column != "scenario_id"]
            if usecols is not None
            else reader.fieldnames
        )
        if columns is None:
            raise ValueError(f"Dataset has no header: {filename}")

        for row in reader:
            total_rows += 1
            if len(selected_rows) < max_rows:
                selected_rows.append({column: row[column] for column in columns})
                continue

            slot = total_rows % max_rows
            if slot == 0:
                selected_rows[-1] = {column: row[column] for column in columns}

    df = pd.DataFrame(selected_rows)
    for column in df.columns:
        df[column] = pd.to_numeric(df[column])
    df["scenario_id"] = scenario_id
    return df


def create_feature_frame(rows: pd.DataFrame) -> pd.DataFrame:
    bodies = rows.copy()
    accelerations = calculate_accelerations(bodies)
    bodies["ax"] = accelerations[:, 0]
    bodies["ay"] = accelerations[:, 1]
    bodies["az"] = accelerations[:, 2]
    total_mass = bodies["mass"].sum()
    center = {
        axis: float((bodies[axis] * bodies["mass"]).sum() / total_mass)
        for axis in POSITION_COLUMNS
    }
    center_velocity = {
        axis: float((bodies[f"v{axis}"] * bodies["mass"]).sum() / total_mass)
        for axis in POSITION_COLUMNS
    }

    bodies["scenario_id"] = bodies.get("scenario_id", 0)
    bodies["speed"] = np.sqrt(bodies["vx"] ** 2 + bodies["vy"] ** 2 + bodies["vz"] ** 2)
    bodies["acceleration"] = np.sqrt(
        bodies["ax"] ** 2 + bodies["ay"] ** 2 + bodies["az"] ** 2
    )
    bodies["energy"] = 0.0
    bodies["center_x"] = center["x"]
    bodies["center_y"] = center["y"]
    bodies["center_z"] = center["z"]
    for axis in POSITION_COLUMNS:
        bodies[f"rel_{axis}"] = bodies[axis] - center[axis]
        bodies[f"rel_v{axis}"] = bodies[f"v{axis}"] - center_velocity[axis]
    bodies["radius_to_center"] = np.sqrt(
        bodies["rel_x"] ** 2 + bodies["rel_y"] ** 2 + bodies["rel_z"] ** 2
    )
    return bodies[FEATURE_COLUMNS]


def calculate_accelerations(rows: pd.DataFrame) -> np.ndarray:
    positions = rows[POSITION_COLUMNS].to_numpy(dtype="float64")
    masses = rows["mass"].to_numpy(dtype="float64")
    accelerations = np.zeros_like(positions)

    for i in range(len(rows)):
        for j in range(i + 1, len(rows)):
            diff = positions[j] - positions[i]
            dist = np.linalg.norm(diff) + 1e-9
            direction_factor = diff / (dist * dist * dist)
            accelerations[i] += G * masses[j] * direction_factor
            accelerations[j] -= G * masses[i] * direction_factor

    return accelerations
