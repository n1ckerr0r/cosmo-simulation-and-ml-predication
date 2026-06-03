# -*- coding: utf-8 -*-
"""
Улучшение автономного big-jump ML: физически-информированный прыжок.

Проблема старого подхода: KNN предсказывает АБСОЛЮТНОЕ следующее состояние, и для
медленных тел отображение «состояние→+J» вырождается → 1-NN застывает (тело замирает).

Новый подход (residual over ballistic): база прыжка — кинематическая экстраполяция
  base_pos = pos + v·Δt + ½·a·Δt²,  base_vel = v + a·Δt   (Δt = J·dt),
а KNN предсказывает только ПОПРАВКУ (real − base). Тогда тело всегда продвигается
базой (не замирает), а ML правит кривизну орбиты.

Скрипт сравнивает оба подхода: где замирают тела и какая ошибка.
"""
from __future__ import annotations

import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.neighbors import KNeighborsRegressor
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "src"))

from dataset import read_dataset, scenario_id_from_filename, DT_BY_SCENARIO  # noqa: E402
from train_trajectory import accelerations_matrix_np  # noqa: E402

FEATS = ["body", "mass", "x", "y", "z", "vx", "vy", "vz", "ax", "ay", "az"]
POS = ["x", "y", "z"]; VEL = ["vx", "vy", "vz"]
READ_COLS = ["step", *FEATS]
MIN_TIME_JUMP = 0.06; MIN_JUMP_STEPS = 50; MAX_TRAIN = 9000; FRAMES = 300

SCENARIOS = [
    ("004_sun_two_planets_dataset.csv", "004 регулярная"),
    ("006_sun_planet_moon_dataset.csv", "006 луна (многомасштабная)"),
]


def ballistic(pos, vel, acc, jdt):
    return pos + vel * jdt + 0.5 * acc * jdt * jdt, vel + acc * jdt


def build(df, J, dt, mode):
    Xtr, Ytr = [], []
    jdt = J * dt
    for _, g in df.groupby("body", sort=True):
        g = g.sort_values("step").reset_index(drop=True)
        if len(g) <= J + 5:
            continue
        f = g[FEATS].to_numpy(float)
        pos = g[POS].to_numpy(float); vel = g[VEL].to_numpy(float)
        acc = f[:, 8:11]
        nx_pos = pos[J:]; nx_vel = vel[J:]
        cur = slice(0, len(g) - J)
        if mode == "abs":
            y = np.column_stack([nx_pos, nx_vel])
        else:  # residual over ballistic
            bp, bv = ballistic(pos[cur], vel[cur], acc[cur], jdt)
            y = np.column_stack([nx_pos - bp, nx_vel - bv])
        Xtr.append(f[cur]); Ytr.append(y)
    X = np.vstack(Xtr); Y = np.vstack(Ytr)
    idx = np.random.default_rng(0).choice(len(X), min(MAX_TRAIN, len(X)), replace=False)
    X, Y = X[idx], Y[idx]
    sc = StandardScaler().fit(X)
    return sc, KNeighborsRegressor(n_neighbors=1).fit(sc.transform(X), Y)


def rollout(df, J, dt, mode, sc, knn, n):
    jdt = J * dt
    g0 = df[df["step"] == 0].sort_values("body")
    body = g0["body"].to_numpy(); mass = g0["mass"].to_numpy(float)
    pos = g0[POS].to_numpy(float); vel = g0[VEL].to_numpy(float)
    frozen = {int(b): None for b in body}; errs = []; prev = None
    scale = float(np.percentile(np.abs(df[POS].to_numpy()), 99)) + 1e-9
    for fr in range(1, n + 1):
        acc = accelerations_matrix_np(pos, mass)
        feat = sc.transform(np.column_stack([body, mass, pos, vel, acc]))
        out = knn.predict(feat)
        if mode == "abs":
            pos, vel = out[:, :3], out[:, 3:6]
        else:
            bp, bv = ballistic(pos, vel, acc, jdt)
            pos, vel = bp + out[:, :3], bv + out[:, 3:6]
        if prev is not None:
            for bi, b in enumerate(body):
                if np.abs(pos[bi] - prev[bi]).sum() < 1e-9 and frozen[int(b)] is None:
                    frozen[int(b)] = fr
        prev = pos.copy()
        real = df[df["step"] == fr * J].sort_values("body")[POS].to_numpy(float)
        if len(real) == len(pos):
            errs.append(np.linalg.norm(pos - real, axis=1).mean())
    fr_list = [f"тело{b}@{v}" for b, v in frozen.items() if v is not None]
    return (np.mean(errs) / scale * 100 if errs else 0.0), fr_list


def main():
    warnings.filterwarnings("ignore"); np.seterr(all="ignore")
    for fn, title in SCENARIOS:
        sid = scenario_id_from_filename(fn); dt = DT_BY_SCENARIO.get(sid, 0.01)
        df = read_dataset(fn, usecols=READ_COLS)
        maxs = int(df["step"].max())
        print(f"\n===== {title} (метод: поправка к базе) =====")
        print(f"  {'J':>6}{'кадров':>8}{'ошибка':>9}   замирания")
        for J in [50, 100, 200, 500, 1000]:
            n = min(FRAMES, maxs // J)
            if n < 5:
                continue
            sc, knn = build(df, J, dt, "res")
            err, frozen = rollout(df, J, dt, "res", sc, knn, n)
            status = (",".join(frozen)) if frozen else "нет"
            print(f"  {J:>6}{n:>8}{err:>8.1f}%   {status}")


if __name__ == "__main__":
    main()
