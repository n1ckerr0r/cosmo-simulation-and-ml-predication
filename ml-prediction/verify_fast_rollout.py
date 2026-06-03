# -*- coding: utf-8 -*-
"""
Проверка эквивалентности и ускорения нового (numpy) rollout относительно
оригинального (pandas) rollout. Точность модели НЕ меняется: используется та же
model.predict_delta, та же формула признаков — только без pandas-обвязки.
"""
from __future__ import annotations

import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "src"))

from dataset import FEATURE_COLUMNS  # noqa: E402
from train_trajectory import (  # noqa: E402
    DT_BY_SCENARIO,
    RidgeDeltaModel,
    fixed_bodies_for_scenario,
    rollout_from_initial_state,
)

G_CONST = 6.67430e-11  # как в calculate_accelerations / _np


def accelerations_np(pos: np.ndarray, mass: np.ndarray) -> np.ndarray:
    diff = pos[None, :, :] - pos[:, None, :]          # (N,N,3): diff[i,j]=pos[j]-pos[i]
    d = np.sqrt((diff * diff).sum(-1)) + 1e-9         # (N,N)
    inv = 1.0 / (d * d * d)
    # диагональ: diff=0 -> вклад 0 (inv большой, но *0 = 0), nan не возникает
    return G_CONST * (mass[None, :, None] * diff * inv[:, :, None]).sum(axis=1)


def feature_matrix_np(pos, vel, mass, body_ids, scenario_id) -> np.ndarray:
    """Те же 25 признаков, что create_feature_frame, но в numpy (порядок FEATURE_COLUMNS)."""
    n = len(mass)
    acc = accelerations_np(pos, mass)
    tot = mass.sum()
    center = (mass[:, None] * pos).sum(0) / tot
    center_v = (mass[:, None] * vel).sum(0) / tot
    speed = np.sqrt((vel * vel).sum(1))
    accel = np.sqrt((acc * acc).sum(1))
    rel = pos - center
    rel_v = vel - center_v
    radius = np.sqrt((rel * rel).sum(1))
    return np.column_stack([
        np.full(n, float(scenario_id)), body_ids.astype(float), mass,
        pos[:, 0], pos[:, 1], pos[:, 2],
        vel[:, 0], vel[:, 1], vel[:, 2],
        acc[:, 0], acc[:, 1], acc[:, 2],
        speed, accel, np.zeros(n),
        np.full(n, center[0]), np.full(n, center[1]), np.full(n, center[2]),
        rel[:, 0], rel[:, 1], rel[:, 2],
        rel_v[:, 0], rel_v[:, 1], rel_v[:, 2],
        radius,
    ])


def rollout_fast(model, frame, scenario_id, selected_steps) -> dict:
    dt = DT_BY_SCENARIO[scenario_id]
    fixed = fixed_bodies_for_scenario(scenario_id)
    first, last = int(min(selected_steps)), int(max(selected_steps))
    init = frame[frame["step"] == first].sort_values("body").reset_index(drop=True)
    body_ids = init["body"].astype(int).to_numpy()
    mass = init["mass"].to_numpy(dtype="float64")
    pos = init[["x", "y", "z"]].to_numpy(dtype="float64")
    vel = init[["vx", "vy", "vz"]].to_numpy(dtype="float64")
    init_pos, init_vel = pos.copy(), vel.copy()
    fixed_idx = [i for i, b in enumerate(body_ids) if int(b) in fixed]
    selected = set(int(s) for s in selected_steps)
    recorded = {first: pos.copy()}
    for step in range(first + 1, last + 1):
        feats = feature_matrix_np(pos, vel, mass, body_ids, scenario_id)
        delta = model.predict_delta(feats)
        new_pos = pos + delta
        vel = (new_pos - pos) / dt
        pos = new_pos
        for i in fixed_idx:
            pos[i] = init_pos[i]; vel[i] = init_vel[i]
        if step in selected:
            recorded[step] = pos.copy()
    return recorded


def fit_dummy(name, alpha, poly, delta_scale=1e-9):
    # Небольшая величина Δ удерживает rollout ограниченным: со случайной (необученной)
    # моделью и крупными Δ траектория экспоненциально разлетается (особенно при малом
    # dt сценария 006), и сравнение превращается в «мусор против мусора».
    rng = np.random.default_rng(1)
    X = rng.normal(size=(600, len(FEATURE_COLUMNS)))
    y = rng.normal(size=(600, 3)) * delta_scale
    return RidgeDeltaModel(name, alpha=alpha, polynomial=poly).fit(X, y)


def initial_frame(sc):
    rows = []
    for b in sc["bodies"]:
        it = b["initial"]
        rows.append({"step": 0, "body": int(b["body"]), "mass": float(b["mass"]),
                     "x": it["x"], "y": it["y"], "z": it["z"],
                     "vx": it.get("vx", 0.0), "vy": it.get("vy", 0.0), "vz": it.get("vz", 0.0),
                     "scenario_id": int(sc["id"])})
    return pd.DataFrame(rows)


def main():
    warnings.filterwarnings("ignore"); np.seterr(all="ignore")
    data = json.loads((HERE.parent / "browser-visualization" / "data" / "trajectories.json").read_text(encoding="utf-8"))
    model = fit_dummy("ridge_delta", 0.5, False)

    K_EQ = 300
    K_BENCH = 1500
    print("== Эквивалентность (макс. отличие позиций, K=300) ==")
    worst = 0.0
    for sc in data["scenarios"]:
        sid = int(sc["id"]); frame = initial_frame(sc)
        steps = list(range(0, K_EQ + 1))
        a = rollout_from_initial_state(model, frame, sid, steps)
        b = rollout_fast(model, frame, sid, steps)
        diff = max(float(np.max(np.abs(a[s] - b[s]))) for s in a)
        worst = max(worst, diff)
        print(f"  {sc['name']:<28} max|Δ| = {diff:.2e}")
    print(f"  worst overall = {worst:.2e}  ->  {'ИДЕНТИЧНО' if worst < 1e-6 else 'РАСХОЖДЕНИЕ!'}\n")

    print(f"== Ускорение (K={K_BENCH} шагов, мс на весь прогон) ==")
    print(f"{'Сценарий':<28}{'тел':>4}{'старый, мс':>12}{'новый, мс':>12}{'ускорение':>12}")
    print("-" * 68)
    to, tn = 0.0, 0.0
    for sc in data["scenarios"]:
        sid = int(sc["id"]); frame = initial_frame(sc); n = len(sc["bodies"])
        steps = [0, K_BENCH]
        rollout_from_initial_state(model, frame, sid, steps)  # warmup
        t0 = time.perf_counter(); rollout_from_initial_state(model, frame, sid, steps); old = time.perf_counter() - t0
        rollout_fast(model, frame, sid, steps)
        t0 = time.perf_counter(); rollout_fast(model, frame, sid, steps); new = time.perf_counter() - t0
        to += old; tn += new
        print(f"{sc['name']:<28}{n:>4}{old*1e3:>12.0f}{new*1e3:>12.1f}{old/new:>11.0f}x")
    print("-" * 68)
    print(f"{'СРЕДНЕЕ/ИТОГО':<32}{to*1e3:>12.0f}{tn*1e3:>12.1f}{to/tn:>11.0f}x")


if __name__ == "__main__":
    main()
