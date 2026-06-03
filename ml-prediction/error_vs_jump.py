# -*- coding: utf-8 -*-
"""
Плотная таблица «ошибка vs размер прыжка J» для построения графика.

Полный горизонт N_TOTAL проходим k = N/J прыжками по J (цепочкой). Меняем J
по широкому набору значений и для каждого считаем ошибку траектории, ускорение
относительно физики и время. Результат — CSV в папке презентации.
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

from dataset import read_dataset, scenario_id_from_filename, DT_BY_SCENARIO  # noqa: E402
from train_trajectory import (  # noqa: E402
    accelerations_matrix_np,
    velocity_rollout_from_initial_state,
)

FEATS = ["body", "mass", "x", "y", "z", "vx", "vy", "vz", "ax", "ay", "az"]
POS = ["x", "y", "z"]; VEL = ["vx", "vy", "vz"]
READ_COLS = ["step", *FEATS]


def ballistic(pos, vel, acc, jdt):
    return pos + vel * jdt + 0.5 * acc * jdt * jdt, vel + acc * jdt

SCENARIOS = [
    ("004_sun_two_planets_dataset.csv", "regular_004"),
    ("002_binary_collision_dataset.csv", "chaotic_002"),
]
N_TOTAL = 2000
# широкий набор размеров прыжка (много точек для гладкого графика)
JUMPS = [10, 15, 20, 25, 32, 40, 50, 64, 80, 100, 125, 160, 200, 250,
         320, 400, 500, 667, 800, 1000, 1334, 2000]
MAX_TRAIN = 8000
N_STARTS = 20

OUT_CSV = HERE.parent / "presentation" / "error_vs_jump.csv"


def train_knn(df, J, jdt):
    """Метод «поправка к базе»: KNN предсказывает residual = real − кинематика."""
    Xtr, Ytr = [], []
    for _, g in df.groupby("body", sort=True):
        g = g.sort_values("step").reset_index(drop=True)
        if len(g) <= J + 10:
            continue
        feats = g[FEATS].to_numpy(dtype="float64")
        pos = g[POS].to_numpy(float); vel = g[VEL].to_numpy(float); acc = feats[:, 8:11]
        n = len(g) - J
        split = int(n * 0.7)
        bp, bv = ballistic(pos[:split], vel[:split], acc[:split], jdt)
        Xtr.append(feats[:split])
        Ytr.append(np.column_stack([pos[J:J + split] - bp, vel[J:J + split] - bv]))
    X = np.vstack(Xtr); Y = np.vstack(Ytr)
    if len(X) > MAX_TRAIN:
        idx = np.random.default_rng(0).choice(len(X), MAX_TRAIN, replace=False)
        X, Y = X[idx], Y[idx]
    scaler = StandardScaler().fit(X)
    knn = KNeighborsRegressor(n_neighbors=1).fit(scaler.transform(X), Y)
    return scaler, knn


def system_at(df, step):
    g = df[df["step"] == step].sort_values("body")
    return (g["body"].to_numpy(), g["mass"].to_numpy(float),
            g[["x", "y", "z"]].to_numpy(float), g[["vx", "vy", "vz"]].to_numpy(float))


def chunked_rollout(scaler, knn, body, mass, pos, vel, J, k, jdt):
    points = []
    for _ in range(k):
        acc = accelerations_matrix_np(pos, mass)
        bp, bv = ballistic(pos, vel, acc, jdt)
        out = knn.predict(scaler.transform(np.column_stack([body, mass, pos, vel, acc])))
        pos = bp + out[:, :3]; vel = bv + out[:, 3:6]
        points.append(pos.copy())
    return points


def main():
    warnings.filterwarnings("ignore"); np.seterr(all="ignore")
    rows = []
    for filename, label in SCENARIOS:
        sid = scenario_id_from_filename(filename)
        dt = DT_BY_SCENARIO.get(sid, 0.01)
        df = read_dataset(filename, usecols=READ_COLS)
        scale = float(np.percentile(np.abs(df[["x", "y", "z"]].to_numpy()), 99)) + 1e-9
        steps_sorted = np.sort(df["step"].unique())
        test_lo = steps_sorted[int(len(steps_sorted) * 0.7)]
        test_hi = steps_sorted[-1] - N_TOTAL
        cand = steps_sorted[(steps_sorted >= test_lo) & (steps_sorted <= test_hi)]
        starts = cand[np.linspace(0, len(cand) - 1, min(N_STARTS, len(cand)), dtype=int)]

        pt = []
        for s in starts[:5]:
            g = df[df["step"] == int(s)][["body", "mass", "x", "y", "z", "vx", "vy", "vz"]].copy()
            g["step"] = int(s); steps = [int(s), int(s) + N_TOTAL]
            velocity_rollout_from_initial_state(g, sid, steps)
            t0 = time.perf_counter(); velocity_rollout_from_initial_state(g, sid, steps)
            pt.append((time.perf_counter() - t0) * 1e3)
        phys_ms = float(np.median(pt))

        print(f"\n=== {label} (scale ~{scale:.3g}, physics {N_TOTAL} steps = {phys_ms:.1f} ms) ===")
        print(f"{'J':>6}{'k':>6}{'ml_ms':>9}{'speedup':>9}{'err_abs':>11}{'err_%':>8}")
        for J in JUMPS:
            k = N_TOTAL // J
            if k < 1:
                continue
            jdt = J * dt
            scaler, knn = train_knn(df, J, jdt)
            errs, tms = [], []
            for s in starts:
                s = int(s)
                body, mass, pos, vel = system_at(df, s)
                chunked_rollout(scaler, knn, body, mass, pos.copy(), vel.copy(), J, k, jdt)
                t0 = time.perf_counter()
                pred = chunked_rollout(scaler, knn, body, mass, pos.copy(), vel.copy(), J, k, jdt)
                tms.append((time.perf_counter() - t0) * 1e3)
                for j in range(1, k + 1):
                    real = df[df["step"] == s + j * J].sort_values("body")[["x", "y", "z"]].to_numpy()
                    if len(real) == len(pred[j - 1]):
                        errs.append(np.linalg.norm(pred[j - 1] - real, axis=1).mean())
            ml_ms = float(np.median(tms))
            err = float(np.mean(errs))
            err_pct = err / scale * 100.0
            speed = phys_ms / ml_ms if ml_ms else float("nan")
            rows.append({"scenario": label, "jump_J": J, "num_jumps_k": k,
                         "ml_ms": round(ml_ms, 4), "phys_ms": round(phys_ms, 3),
                         "speedup": round(speed, 2), "error_abs": round(err, 6),
                         "error_pct": round(err_pct, 4), "coord_scale": round(scale, 4),
                         "horizon_steps": N_TOTAL})
            print(f"{J:>6}{k:>6}{ml_ms:>9.3f}{speed:>8.0f}x{err:>11.4g}{err_pct:>7.2f}%")

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    fields = ["scenario", "jump_J", "num_jumps_k", "ml_ms", "phys_ms", "speedup",
              "error_abs", "error_pct", "coord_scale", "horizon_steps"]
    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(f"\nСохранено: {OUT_CSV}  ({len(rows)} строк)")


if __name__ == "__main__":
    main()
