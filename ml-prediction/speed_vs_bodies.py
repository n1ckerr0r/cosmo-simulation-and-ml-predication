# -*- coding: utf-8 -*-
"""
Данные для графика «ускорение ML vs число тел».

Физически-информированный прыжок (J шагов за раз) сравнивается с физикой (J шагов
численного интегрирования). Прыжок ML стоит ~константу (упирается в предсказание
модели), физика — ∝ N². Поэтому ускорение растёт с числом тел.

Пишет CSV в папку презентации.
"""
from __future__ import annotations

import csv
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.neighbors import KNeighborsRegressor
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "src"))

from train_trajectory import (  # noqa: E402
    accelerations_matrix_np,
    velocity_rollout_from_initial_state,
)

J = 50
BODIES = [2, 3, 4, 5, 6, 7, 8, 10, 12, 14]
OUT_CSV = HERE.parent / "presentation" / "speed_vs_bodies.csv"


def best(fn, r=7):
    fn()
    b = 1e9
    for _ in range(r):
        t = time.perf_counter(); fn(); b = min(b, time.perf_counter() - t)
    return b


def main():
    warnings.filterwarnings("ignore"); np.seterr(all="ignore")
    rng = np.random.default_rng(0)
    # «дежурный» KNN на 9000 точках × 11 признаков — стоимость предсказания как в реальности
    sc = StandardScaler().fit(rng.normal(size=(9000, 11)))
    knn = KNeighborsRegressor(1).fit(sc.transform(rng.normal(size=(9000, 11))),
                                     rng.normal(size=(9000, 6)))
    rows = []
    print(f"{'тел':>4}{'физика_50шагов_мс':>20}{'1прыжокML_мс':>15}{'ускорение':>12}")
    print("-" * 52)
    for n in BODIES:
        recs = [{"step": 0, "body": b, "mass": float(10 ** rng.uniform(9, 12)),
                 "x": rng.uniform(-20, 20), "y": rng.uniform(-20, 20), "z": rng.uniform(-20, 20),
                 "vx": rng.uniform(-.5, .5), "vy": rng.uniform(-.5, .5), "vz": rng.uniform(-.5, .5)}
                for b in range(n)]
        fr = pd.DataFrame(recs)
        pos = fr[["x", "y", "z"]].to_numpy(float); vel = fr[["vx", "vy", "vz"]].to_numpy(float)
        mass = fr["mass"].to_numpy(float); body = fr["body"].to_numpy()
        frame_phys = fr[["step", "body", "mass", "x", "y", "z", "vx", "vy", "vz"]].copy()

        phys_ms = best(lambda: velocity_rollout_from_initial_state(frame_phys, 1, [0, J])) * 1e3

        def jump():
            acc = accelerations_matrix_np(pos, mass)
            _ = pos + vel * 0.5 + 0.5 * acc * 0.25            # кинематическая база
            knn.predict(sc.transform(np.column_stack([body, mass, pos, vel, acc])))
        ml_ms = best(jump) * 1e3

        speed = phys_ms / ml_ms
        rows.append({"bodies": n, "phys_ms_50steps": round(phys_ms, 4),
                     "ml_ms_per_jump": round(ml_ms, 4), "jump_steps": J,
                     "speedup": round(speed, 2)})
        print(f"{n:>4}{phys_ms:>18.2f}{ml_ms:>15.3f}{speed:>11.0f}x")

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["bodies", "phys_ms_50steps", "ml_ms_per_jump",
                                          "jump_steps", "speedup"])
        w.writeheader(); w.writerows(rows)
    print(f"\nСохранено: {OUT_CSV} ({len(rows)} строк)")


if __name__ == "__main__":
    main()
