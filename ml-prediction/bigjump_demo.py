# -*- coding: utf-8 -*-
"""
Демонстрация «ML быстрее реальных вычислений» через БОЛЬШИЕ ПРЫЖКИ.

Идея: физике, чтобы узнать позицию через K шагов, надо посчитать ВСЕ K шагов
(время растёт с K). Обученная ML-модель предсказывает позицию через K шагов
за ОДНО вычисление (время почти не зависит от K). Значит при большом K ML
кратно быстрее — если он достаточно точен.

Сравниваем по двум осям сразу — время И точность:
  - регулярная орбита (004): ML и быстр, и точен;
  - хаотичный сценарий (002, столкновение): ML быстр, но не точен — честный предел.

Честность: модель обучается на первых 70% времени каждого тела и проверяется
на последних 30% (этих состояний по фазе она не видела).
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
from train_trajectory import velocity_rollout_from_initial_state  # noqa: E402

FEATS = ["body", "mass", "x", "y", "z", "vx", "vy", "vz", "ax", "ay", "az"]
POS = ["x", "y", "z"]
READ_COLS = ["step", *FEATS]

SCENARIOS = [
    ("004_sun_two_planets_dataset.csv", "004 регулярная (звезда+2 планеты)"),
    ("002_binary_collision_dataset.csv", "002 хаотичная (столкновение)"),
]
HORIZONS = [100, 500, 1000, 2000]
MAX_TRAIN = 8000     # ограничиваем выборку, чтобы KNN-предсказание было быстрым
TEST_QUERIES = 300


def build_pairs(df, K):
    """Пары (состояние на шаге s) -> (позиция на шаге s+K), с честным train/test."""
    Xtr, Ytr, Xte, Yte, states_te = [], [], [], [], []
    for body, g in df.groupby("body", sort=True):
        g = g.sort_values("step").reset_index(drop=True)
        if len(g) <= K + 10:
            continue
        feats = g[FEATS].to_numpy(dtype="float64")
        pos = g[POS].to_numpy(dtype="float64")
        n = len(g) - K
        split = int(n * 0.7)
        Xtr.append(feats[:split]);           Ytr.append(pos[K:K + split])
        Xte.append(feats[split:n]);          Yte.append(pos[K + split:K + n])
        states_te.append(g.iloc[split:n])    # полные строки для физ. отката
    return (np.vstack(Xtr), np.vstack(Ytr), np.vstack(Xte), np.vstack(Yte),
            pd.concat(states_te, ignore_index=True))


def main():
    warnings.filterwarnings("ignore"); np.seterr(all="ignore")
    for filename, title in SCENARIOS:
        sid = scenario_id_from_filename(filename)
        df = read_dataset(filename, usecols=READ_COLS)
        scale = float(np.percentile(np.abs(df[POS].to_numpy()), 99)) + 1e-9
        print(f"\n===== {title} =====  (масштаб координат ~{scale:.3g})")
        print(f"{'K шагов':>8}{'физика, мс':>13}{'ML, мс':>10}{'ускорение':>12}"
              f"{'ошибка ML':>13}{'ошибка ML, %':>14}")
        print("-" * 70)
        for K in HORIZONS:
            Xtr, Ytr, Xte, Yte, states_te = build_pairs(df, K)
            if len(Xtr) > MAX_TRAIN:
                idx = np.random.default_rng(0).choice(len(Xtr), MAX_TRAIN, replace=False)
                Xtr, Ytr = Xtr[idx], Ytr[idx]

            scaler = StandardScaler().fit(Xtr)
            knn = KNeighborsRegressor(n_neighbors=1).fit(scaler.transform(Xtr), Ytr)

            # выборка тестовых запросов
            m = min(TEST_QUERIES, len(Xte))
            qi = np.random.default_rng(1).choice(len(Xte), m, replace=False)
            Xq = scaler.transform(Xte[qi]); Yq = Yte[qi]

            # --- точность ML (большой прыжок vs реальная позиция через K) ---
            pred = knn.predict(Xq)
            err = np.linalg.norm(pred - Yq, axis=1).mean()

            # --- время ML: ОДНО предсказание (большой прыжок) ---
            one = Xq[:1]
            knn.predict(one)  # прогрев
            t0 = time.perf_counter()
            for _ in range(200):
                knn.predict(one)
            ml_ms = (time.perf_counter() - t0) / 200 * 1e3

            # --- время физики: K шагов от реального состояния (вся система) ---
            states_q = states_te.iloc[qi[:5]]  # несколько стартов для усреднения
            phys_times = []
            for _, row in states_q.iterrows():
                s = int(row["step"])
                frame = df[df["step"] == s][["body", "mass", "x", "y", "z", "vx", "vy", "vz"]].copy()
                frame["step"] = s
                steps = [s, s + K]
                velocity_rollout_from_initial_state(frame, sid, steps)  # прогрев
                t0 = time.perf_counter()
                velocity_rollout_from_initial_state(frame, sid, steps)
                phys_times.append((time.perf_counter() - t0) * 1e3)
            phys_ms = float(np.median(phys_times))

            speed = phys_ms / ml_ms if ml_ms else float("nan")
            print(f"{K:>8}{phys_ms:>13.2f}{ml_ms:>10.3f}{speed:>11.0f}x"
                  f"{err:>13.3g}{err/scale*100:>13.2f}%")


if __name__ == "__main__":
    main()
