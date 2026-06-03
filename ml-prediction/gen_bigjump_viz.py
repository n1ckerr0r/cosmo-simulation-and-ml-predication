# -*- coding: utf-8 -*-
"""
Визуализация автономного ML по всей траектории — ФИЗИЧЕСКИ-ИНФОРМИРОВАННЫЙ прыжок.

Старый подход (KNN предсказывал абсолютное следующее состояние) замирал на медленных
и многомасштабных телах: отображение «состояние→+J» вырождалось в неподвижную точку.

Новый подход (residual over ballistic):
  база прыжка = кинематика  base_pos = pos + v·Δt + ½·a·Δt²,  base_vel = v + a·Δt
  (Δt = J·dt), а KNN предсказывает только ПОПРАВКУ (real − base).
Тело всегда продвигается базой → не замирает; маленький прыжок → точная база →
крошечная поправка → высокая точность. ML по-прежнему автономен: каждую точку
считает из СВОЕЙ предыдущей предсказанной (цепочка, без подглядывания в реальность).

Один прыжок = 1 предсказание ML + 1 кинематический шаг вместо J шагов физики.

Выгружает в Unity как «3xx BigJump …», не затирая 001–006.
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

J = 50                  # маленький прыжок: 1 предсказание заменяет 50 шагов физики
MAX_OUT_FRAMES = 4000   # потолок числа КАДРОВ в файле (прогон всё равно по J)
MAX_TRAIN = 9000

SCENARIOS = [
    ("001_binary_inward_spiral_dataset.csv", "binary_inward_spiral"),
    ("002_binary_collision_dataset.csv", "binary_collision"),
    ("003_massive_flyby_perturbation_dataset.csv", "massive_flyby_perturbation"),
    ("004_sun_two_planets_dataset.csv", "sun_two_planets"),
    ("005_sun_seven_planets_dataset.csv", "sun_seven_planets"),
    ("006_sun_planet_moon_dataset.csv", "sun_planet_moon"),
]
OUT_DIR = HERE.parent / "UnityVisualizer" / "Assets" / "StreamingAssets" / "results" / "ml-prediction"
HEADER = ("step,body,mass,x_modulation,y_modulation,z_modulation,"
          "x_prediction,y_prediction,z_prediction,error\n")


def ballistic(pos, vel, acc, jdt):
    return pos + vel * jdt + 0.5 * acc * jdt * jdt, vel + acc * jdt


def train_knn(df, jdt):
    """KNN: состояние тела -> ПОПРАВКА (real − кинематическая база) через J шагов."""
    Xtr, Ytr = [], []
    for _, g in df.groupby("body", sort=True):
        g = g.sort_values("step").reset_index(drop=True)
        if len(g) <= J + 5:
            continue
        f = g[FEATS].to_numpy(float)
        pos = g[POS].to_numpy(float); vel = g[VEL].to_numpy(float); acc = f[:, 8:11]
        cur = slice(0, len(g) - J)
        bp, bv = ballistic(pos[cur], vel[cur], acc[cur], jdt)
        Xtr.append(f[cur])
        Ytr.append(np.column_stack([pos[J:] - bp, vel[J:] - bv]))
    X = np.vstack(Xtr); Y = np.vstack(Ytr)
    if len(X) > MAX_TRAIN:
        idx = np.random.default_rng(0).choice(len(X), MAX_TRAIN, replace=False)
        X, Y = X[idx], Y[idx]
    sc = StandardScaler().fit(X)
    return sc, KNeighborsRegressor(n_neighbors=1).fit(sc.transform(X), Y)


def main():
    warnings.filterwarnings("ignore"); np.seterr(all="ignore")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for filename, tail in SCENARIOS:
        sid = scenario_id_from_filename(filename); code = 300 + sid
        dt = DT_BY_SCENARIO.get(sid, 0.01); jdt = J * dt
        df = read_dataset(filename, usecols=READ_COLS)
        max_step = int(df["step"].max())
        n_frames = max_step // J
        rec_stride = max(1, int(np.ceil(n_frames / MAX_OUT_FRAMES)))

        sc, knn = train_knn(df, jdt)
        scale = float(np.percentile(np.abs(df[POS].to_numpy()), 99)) + 1e-9

        g0 = df[df["step"] == 0].sort_values("body")
        body = g0["body"].to_numpy(); mass = g0["mass"].to_numpy(float)
        pos = g0[POS].to_numpy(float); vel = g0[VEL].to_numpy(float)

        rows = []; errs = []; frozen = False; prev = None
        for bi, b in enumerate(body):
            rows.append((0, int(b), float(mass[bi]), *pos[bi], *pos[bi], 0.0))

        for fr in range(1, n_frames + 1):
            acc = accelerations_matrix_np(pos, mass)
            bp, bv = ballistic(pos, vel, acc, jdt)
            resid = knn.predict(sc.transform(np.column_stack([body, mass, pos, vel, acc])))
            pos = bp + resid[:, :3]; vel = bv + resid[:, 3:6]
            if prev is not None and np.abs(pos - prev).sum() < 1e-9:
                frozen = True
            prev = pos.copy()
            if fr % rec_stride != 0:
                continue
            step = fr * J
            real = df[df["step"] == step].sort_values("body")[POS].to_numpy(float)
            if len(real) != len(pos):
                continue
            for bi, b in enumerate(body):
                e = float(np.linalg.norm(pos[bi] - real[bi]))
                errs.append(e)
                rows.append((step, int(b), float(mass[bi]),
                             real[bi, 0], real[bi, 1], real[bi, 2],
                             pos[bi, 0], pos[bi, 1], pos[bi, 2], e))

        rows.sort(key=lambda r: (r[0], r[1]))
        path = OUT_DIR / f"{code}_bigjump_{tail}_prediction_comparison.csv"
        with path.open("w", encoding="utf-8", newline="") as f:
            f.write(HEADER)
            for (st, b, m, mx, my, mz, px, py, pz, err) in rows:
                f.write(f"{st},{b},{m:.8g},{mx:.8g},{my:.8g},{mz:.8g},"
                        f"{px:.8g},{py:.8g},{pz:.8g},{err:.8g}\n")
        frames = len(set(r[0] for r in rows))
        mean_e = float(np.mean(errs)) / scale * 100 if errs else 0.0
        max_e = float(np.max(errs)) / scale * 100 if errs else 0.0
        print(f"{path.name:<52} кадров={frames} J={J} "
              f"средн={mean_e:.2f}% макс={max_e:.2f}% "
              + ("ЗАМИРАНИЕ!" if frozen else "движутся ок"))

    print("\nГотово. «3xx BigJump …»: физически-информированный автономный ML (поправка к базе, J=50).")


if __name__ == "__main__":
    main()
