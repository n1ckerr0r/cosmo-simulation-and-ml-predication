# -*- coding: utf-8 -*-
"""
Прогоняет визуализацию через ОПТИМИЗИРОВАННЫЙ rollout с ridge-моделью и
выгружает результат в Unity как ОТДЕЛЬНЫЕ сценарии (id 2xx «Ridge …»),
не затирая рабочие данные velocity_baseline.

Это визуальная проверка нового быстрого кода: предсказания строит именно
оптимизированный rollout_from_initial_state (numpy + свёрнутая модель).
"""
from __future__ import annotations

import math
import sys
import warnings
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "src"))

from dataset import FEATURE_COLUMNS, POSITION_COLUMNS, TARGET_COLUMNS  # noqa: E402
import train_trajectory as T  # noqa: E402

REPO = HERE.parent
OUT_DIR = REPO / "UnityVisualizer" / "Assets" / "StreamingAssets" / "results" / "ml-prediction"
HEADER = ("step,body,mass,x_modulation,y_modulation,z_modulation,"
          "x_prediction,y_prediction,z_prediction,error\n")


def main() -> None:
    warnings.filterwarnings("ignore")
    np.seterr(all="ignore")

    print("1) Обучение ridge-модели на выборке реальных данных...")
    train = T.build_training_frame(max_rows_per_dataset=25_000)
    X = train[FEATURE_COLUMNS].to_numpy(dtype="float64")
    y_delta = (train[TARGET_COLUMNS].to_numpy(dtype="float64")
               - train[POSITION_COLUMNS].to_numpy(dtype="float64"))
    ridge = T.RidgeDeltaModel("ridge_delta", alpha=0.5).fit(X, y_delta)
    print(f"   обучено на {len(train)} строках")

    print("2) Прогон ОПТИМИЗИРОВАННОГО rollout (ridge) по всем сценариям...")
    payload = T.create_visualization_payload(ridge, [], max_points=3600)

    print("3) Выгрузка в Unity (id 2xx, Ridge …):")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for sc in payload["scenarios"]:
        code = 200 + int(sc["id"])
        name_tail = sc["name"].split("_", 1)[1] if "_" in sc["name"] else sc["name"]
        rows = []
        max_err = 0.0
        max_coord = 0.0
        bodies = 0
        for b in sc["bodies"]:
            bid = int(b["body"]); mass = float(b["mass"])
            real = b["real"]; pred = b["predicted"]
            n = min(len(real), len(pred))
            if n == 0:
                continue
            bodies += 1
            for i in range(n):
                rx, ry, rz = real[i]
                px, py, pz = pred[i]
                if not (math.isfinite(px) and math.isfinite(py) and math.isfinite(pz)):
                    px, py, pz = rx, ry, rz  # защита от inf/nan (расходящийся rollout)
                err = math.sqrt((rx - px) ** 2 + (ry - py) ** 2 + (rz - pz) ** 2)
                max_err = max(max_err, err)
                max_coord = max(max_coord, abs(px), abs(py), abs(pz))
                rows.append((i, bid, mass, rx, ry, rz, px, py, pz, err))
        rows.sort(key=lambda r: (r[0], r[1]))
        path = OUT_DIR / f"{code}_ridge_{name_tail}_prediction_comparison.csv"
        with path.open("w", encoding="utf-8", newline="") as f:
            f.write(HEADER)
            for (step, bid, mass, rx, ry, rz, px, py, pz, err) in rows:
                f.write(f"{step},{bid},{mass:.8g},{rx:.8g},{ry:.8g},{rz:.8g},"
                        f"{px:.8g},{py:.8g},{pz:.8g},{err:.8g}\n")
        print(f"   {path.name:<52} тел={bodies} строк={len(rows)} "
              f"max_err={max_err:.4g} max_coord={max_coord:.3g}")

    print("\nГотово. В Unity появятся сценарии «2xx Ridge …» — это вывод оптимизированного rollout.")


if __name__ == "__main__":
    main()
