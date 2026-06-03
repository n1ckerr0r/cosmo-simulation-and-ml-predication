# -*- coding: utf-8 -*-
"""
Прыжки кусками: размер прыжка J как ручка «скорость ↔ точность».

Чтобы пройти N шагов, вместо ОДНОГО прыжка на N делаем k = N/J прыжков по J,
цепочкой (каждый следующий — из предсказанного состояния). Прыжков всё равно
k << N, поэтому огромный выигрыш по скорости сохраняется, а меньший прыжок
точнее. Ищем компромисс.

Модель (KNN) предсказывает ПОЛНОЕ состояние тела через J шагов (позиция+скорость).
Ускорения на каждом стыке пересчитываем точно по формуле (они детерминированы
из положений всех тел). Честный train/test split по времени (70/30).
"""
from __future__ import annotations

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

from dataset import read_dataset, scenario_id_from_filename  # noqa: E402
from train_trajectory import (  # noqa: E402
    accelerations_matrix_np,
    velocity_rollout_from_initial_state,
)

FEATS = ["body", "mass", "x", "y", "z", "vx", "vy", "vz", "ax", "ay", "az"]
TARGET = ["x", "y", "z", "vx", "vy", "vz"]
READ_COLS = ["step", *FEATS]

SCENARIOS = [
    ("004_sun_two_planets_dataset.csv", "004 регулярная (звезда+2 планеты)"),
    ("002_binary_collision_dataset.csv", "002 хаотичная (столкновение)"),
]
N_TOTAL = 2000            # полный горизонт (шагов), который надо пройти
JUMPS = [2000, 1000, 500, 200, 100, 50]   # размеры прыжка J
MAX_TRAIN = 8000
N_STARTS = 15             # сколько стартовых состояний усредняем


def train_knn(df, J):
    Xtr, Ytr = [], []
    for _, g in df.groupby("body", sort=True):
        g = g.sort_values("step").reset_index(drop=True)
        if len(g) <= J + 10:
            continue
        feats = g[FEATS].to_numpy(dtype="float64")
        tgt = g[TARGET].to_numpy(dtype="float64")
        n = len(g) - J
        split = int(n * 0.7)
        Xtr.append(feats[:split]); Ytr.append(tgt[J:J + split])
    X = np.vstack(Xtr); Y = np.vstack(Ytr)
    if len(X) > MAX_TRAIN:
        idx = np.random.default_rng(0).choice(len(X), MAX_TRAIN, replace=False)
        X, Y = X[idx], Y[idx]
    scaler = StandardScaler().fit(X)
    knn = KNeighborsRegressor(n_neighbors=1).fit(scaler.transform(X), Y)
    return scaler, knn


def system_at(df, step):
    """Состояние всех тел на данном шаге как массивы (body,mass,pos,vel)."""
    g = df[df["step"] == step].sort_values("body")
    return (g["body"].to_numpy(), g["mass"].to_numpy(float),
            g[["x", "y", "z"]].to_numpy(float), g[["vx", "vy", "vz"]].to_numpy(float))


def chunked_rollout(scaler, knn, body, mass, pos, vel, J, k):
    """k прыжков по J цепочкой. Возвращает позиции тел на стыках (k точек)."""
    points = []
    for _ in range(k):
        acc = accelerations_matrix_np(pos, mass)
        feats = np.column_stack([body, mass, pos, vel, acc])  # порядок FEATS
        out = knn.predict(scaler.transform(feats))            # все тела разом
        pos = out[:, :3]; vel = out[:, 3:6]
        points.append(pos.copy())
    return points  # длиной k


def main():
    warnings.filterwarnings("ignore"); np.seterr(all="ignore")
    for filename, title in SCENARIOS:
        sid = scenario_id_from_filename(filename)
        df = read_dataset(filename, usecols=READ_COLS)
        scale = float(np.percentile(np.abs(df[["x", "y", "z"]].to_numpy()), 99)) + 1e-9
        steps_sorted = np.sort(df["step"].unique())
        # тестовые старты из последних 30% времени
        test_lo = steps_sorted[int(len(steps_sorted) * 0.7)]
        test_hi = steps_sorted[-1] - N_TOTAL
        cand = steps_sorted[(steps_sorted >= test_lo) & (steps_sorted <= test_hi)]
        starts = cand[np.linspace(0, len(cand) - 1, min(N_STARTS, len(cand)), dtype=int)]

        # время физики на N шагов (один прогон, усреднение по нескольким стартам)
        pt = []
        for s in starts[:5]:
            g = df[df["step"] == int(s)][["body", "mass", "x", "y", "z", "vx", "vy", "vz"]].copy()
            g["step"] = int(s); steps = [int(s), int(s) + N_TOTAL]
            velocity_rollout_from_initial_state(g, sid, steps)
            t0 = time.perf_counter(); velocity_rollout_from_initial_state(g, sid, steps)
            pt.append((time.perf_counter() - t0) * 1e3)
        phys_ms = float(np.median(pt))

        print(f"\n===== {title} =====  (масштаб ~{scale:.3g}; физика на {N_TOTAL} шагов = {phys_ms:.1f} мс)")
        print(f"{'прыжок J':>9}{'прыжков k':>11}{'ML, мс':>10}{'ускорение':>12}"
              f"{'ошибка трассы':>15}{'в %':>8}")
        print("-" * 65)
        for J in JUMPS:
            k = N_TOTAL // J
            scaler, knn = train_knn(df, J)

            errs = []
            tms = []
            for s in starts:
                s = int(s)
                body, mass, pos, vel = system_at(df, s)
                # прогрев + замер времени цепочки
                chunked_rollout(scaler, knn, body, mass, pos.copy(), vel.copy(), J, k)
                t0 = time.perf_counter()
                pred_points = chunked_rollout(scaler, knn, body, mass, pos.copy(), vel.copy(), J, k)
                tms.append((time.perf_counter() - t0) * 1e3)
                # реальные позиции на стыках s+J, s+2J, ..., s+kJ
                for j in range(1, k + 1):
                    real = df[df["step"] == s + j * J].sort_values("body")[["x", "y", "z"]].to_numpy()
                    if len(real) == len(pred_points[j - 1]):
                        errs.append(np.linalg.norm(pred_points[j - 1] - real, axis=1).mean())
            ml_ms = float(np.median(tms))
            err = float(np.mean(errs)) if errs else float("nan")
            speed = phys_ms / ml_ms if ml_ms else float("nan")
            print(f"{J:>9}{k:>11}{ml_ms:>10.3f}{speed:>11.0f}x{err:>15.3g}{err/scale*100:>7.2f}%")


if __name__ == "__main__":
    main()
