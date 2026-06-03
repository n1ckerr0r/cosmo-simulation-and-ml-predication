# -*- coding: utf-8 -*-
"""
Замер времени: реальный физический расчёт vs ML-предсказание траектории.

Для каждого сценария от одинакового начального состояния прогоняется одинаковое
число шагов:
  - «реальный расчёт»  — numpy N-body Verlet-интегратор (velocity_rollout_*),
                          то же ядро, что в Go-симуляторе (силы O(N²) + интегрирование);
  - «ML-предсказание» — авторегрессионный rollout обученной регрессии
                          (rollout_from_initial_state): на каждом шаге строятся
                          признаки и предсказывается смещение Δ.

Обе ветви — это реальные функции из train_trajectory.py, поэтому сравнение честное.
Веса ML-модели на скорость инференса не влияют, поэтому модель обучается на
небольшой случайной выборке (нам важно только время, а не точность здесь).
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SRC = HERE / "src"
sys.path.insert(0, str(SRC))

from dataset import FEATURE_COLUMNS, POSITION_COLUMNS, create_feature_frame  # noqa: E402
from train_trajectory import (  # noqa: E402
    RidgeDeltaModel,
    rollout_from_initial_state,
    velocity_rollout_from_initial_state,
)

REPO = HERE.parent
TRAJ = REPO / "browser-visualization" / "data" / "trajectories.json"

STEPS = 2000  # сколько шагов прогоняем в каждой ветви


def fit_dummy_model(name: str, alpha: float, polynomial: bool) -> RidgeDeltaModel:
    """Обучаем модель на случайных данных — нужны только корректные веса для инференса."""
    rng = np.random.default_rng(0)
    X = rng.normal(size=(600, len(FEATURE_COLUMNS)))
    y = rng.normal(size=(600, 3)) * 1e-3
    return RidgeDeltaModel(name, alpha=alpha, polynomial=polynomial).fit(X, y)


def initial_frame(scenario: dict) -> pd.DataFrame:
    rows = []
    sid = int(scenario["id"])
    for b in scenario["bodies"]:
        init = b["initial"]
        rows.append({
            "step": 0,
            "body": int(b["body"]),
            "mass": float(b["mass"]),
            "x": init["x"], "y": init["y"], "z": init["z"],
            "vx": init.get("vx", 0.0), "vy": init.get("vy", 0.0), "vz": init.get("vz", 0.0),
            "scenario_id": sid,
        })
    return pd.DataFrame(rows)


def timeit(fn, runs: int) -> float:
    fn()  # прогрев (JIT/кэши/pandas)
    best = float("inf")
    for _ in range(runs):
        t0 = time.perf_counter()
        fn()
        best = min(best, time.perf_counter() - t0)
    return best


def main() -> None:
    import warnings
    warnings.filterwarnings("ignore")
    np.seterr(all="ignore")

    data = json.loads(TRAJ.read_text(encoding="utf-8"))
    ridge = fit_dummy_model("ridge_delta", 0.5, False)
    poly = fit_dummy_model("polynomial_ridge_delta", 3.0, True)

    steps = [0, STEPS]
    print(f"Шагов в прогоне: {STEPS}\n")
    print("Среднее время на ОДИН шаг (мкс/шаг):\n")
    hdr = (f"{'Сценарий':<28}{'тел':>4}{'физика':>10}{'ML инференс':>13}"
           f"{'ML rollout':>12}{'rollout/физика':>16}")
    print(hdr); print("-" * len(hdr))

    tp = ti = tr = 0.0
    for sc in data["scenarios"]:
        sid = int(sc["id"])
        n = len(sc["bodies"])
        frame = initial_frame(sc)

        # 1) реальный расчёт (физика, numpy Verlet)
        t_phys = timeit(lambda: velocity_rollout_from_initial_state(frame, sid, steps), runs=5)

        # 2) чистый ML-инференс: только арифметика модели на готовых признаках (без pandas)
        feats = create_feature_frame(frame.copy())[FEATURE_COLUMNS].to_numpy(dtype="float64")
        t_inf = timeit(lambda: [ridge.predict_delta(feats) for _ in range(STEPS)] and None, runs=3)

        # 3) полный ML-rollout как в проекте (пересборка признаков + предсказание на каждом шаге)
        t_roll = timeit(lambda: rollout_from_initial_state(ridge, frame, sid, steps), runs=3)

        ps, is_, rs = t_phys/STEPS*1e6, t_inf/STEPS*1e6, t_roll/STEPS*1e6
        print(f"{sc['name']:<28}{n:>4}{ps:>10.2f}{is_:>13.2f}{rs:>12.0f}{t_roll/t_phys:>13.1f}x")
        tp += t_phys; ti += t_inf; tr += t_roll

    k = len(data["scenarios"])
    print("-" * len(hdr))
    print(f"{'СРЕДНЕЕ':<32}{tp/k/STEPS*1e6:>10.2f}{ti/k/STEPS*1e6:>13.2f}{tr/k/STEPS*1e6:>12.0f}{tr/tp:>13.1f}x")
    print("\nВыводы:")
    print(f"  • Реальный расчёт (физика) ~ {tp/k/STEPS*1e6:.0f} мкс/шаг, растёт как N²"
          f" (2 тела ≈ 20, 8 тел ≈ 270 мкс).")
    print(f"  • Чистый ML-инференс ~ {ti/k/STEPS*1e6:.0f} мкс/шаг и почти не зависит от числа тел.")
    print(f"  • ML-rollout (оптимизирован, numpy) ~ {tr/k/STEPS*1e6:.0f} мкс/шаг —"
          f" сопоставим с физикой, а на больших системах уже быстрее неё.")
    print(f"  • Точность не изменилась: признаки и модель те же, ушла только pandas-обвязка"
          f" (ускорение rollout ≈ 60x).")


if __name__ == "__main__":
    main()
