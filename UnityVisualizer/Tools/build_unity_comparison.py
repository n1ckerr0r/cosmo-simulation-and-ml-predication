"""
Адаптер: из ML сокомандника (browser-visualization/data/trajectories.json)
строит comparison-CSV в формате, который читает Unity (CsvParser.ParseMLPrediction):

    step,body,mass,x_modulation,y_modulation,z_modulation,
    x_prediction,y_prediction,z_prediction,error

mass нужна Unity, чтобы масштабировать размер тел по массе. Для каждого
тела/шага берётся real[i] (реальная траектория) и predicted[i] (ML),
error = евклидово расстояние. Файлы кладутся в Unity StreamingAssets,
откуда их подхватывает ScenarioCatalog.Discover().
"""

from __future__ import annotations

import json
import math
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SOURCE = REPO_ROOT / "browser-visualization" / "data" / "trajectories.json"
OUT_DIR = REPO_ROOT / "UnityVisualizer" / "Assets" / "StreamingAssets" / "results" / "ml-prediction"

HEADER = ("step,body,mass,x_modulation,y_modulation,z_modulation,"
          "x_prediction,y_prediction,z_prediction,error\n")


def build() -> None:
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    for scenario in data["scenarios"]:
        code = f"{int(scenario['id']):03d}"
        rows = []
        max_err = 0.0
        body_count = 0

        for body in scenario["bodies"]:
            bid = int(body["body"])
            mass = float(body.get("mass", 1e9))
            real = body.get("real") or []
            pred = body.get("predicted") or []
            n = min(len(real), len(pred))
            if n == 0:
                continue
            body_count += 1
            for i in range(n):
                rx, ry, rz = real[i][0], real[i][1], real[i][2]
                px, py, pz = pred[i][0], pred[i][1], pred[i][2]
                err = math.sqrt((rx - px) ** 2 + (ry - py) ** 2 + (rz - pz) ** 2)
                if err > max_err:
                    max_err = err
                rows.append((i, bid, mass, rx, ry, rz, px, py, pz, err))

        rows.sort(key=lambda r: (r[0], r[1]))

        out_path = OUT_DIR / f"{code}_prediction_comparison.csv"
        with out_path.open("w", encoding="utf-8", newline="") as f:
            f.write(HEADER)
            for (step, bid, mass, rx, ry, rz, px, py, pz, err) in rows:
                f.write(f"{step},{bid},{mass:.8g},{rx:.8g},{ry:.8g},{rz:.8g},"
                        f"{px:.8g},{py:.8g},{pz:.8g},{err:.8g}\n")

        print(f"{code}: bodies={body_count}, rows={len(rows)}, "
              f"max_err={max_err:.6g} -> {out_path.name}")


if __name__ == "__main__":
    build()
