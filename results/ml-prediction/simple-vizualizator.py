"""Универсальный 3D-визуализатор траекторий для ML-датасетов modulation.

Скрипт читает CSV-файлы, созданные Go-симулятором. Для построения графика
нужны только колонки ``step``, ``body``, ``x``, ``y`` и ``z``. Остальные
ML-признаки игнорируются, поэтому один и тот же визуализатор подходит для
двух тел, пролёта массивного тела и систем с несколькими планетами.
"""

import argparse
import csv
import math
import os
from collections import defaultdict
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib-cosmo-modulation")

import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parent
DEFAULT_DIR = ROOT if ROOT.name == "intermediate-result" else ROOT / "intermediate-result"


def parse_args():
    """Разбирает аргументы командной строки: входной CSV, выходной PNG и заголовок."""
    parser = argparse.ArgumentParser(
        description="Строит 3D-график траекторий по ML-датасету modulation."
    )
    parser.add_argument(
        "--input",
        type=Path,
        required=True,
        help="CSV-датасет с обязательными колонками: step,body,x,y,z.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="Путь для сохранения PNG-картинки.",
    )
    parser.add_argument(
        "--title",
        required=True,
        help="Заголовок графика.",
    )
    return parser.parse_args()


def read_rows(path):
    """Читает CSV симулятора и преобразует числовые поля в числа Python."""
    rows = []
    with path.open("r", newline="") as f:
        reader = csv.DictReader(f)
        required = {"step", "body", "x", "y", "z"}
        missing = required.difference(reader.fieldnames or [])
        if missing:
            raise SystemExit(f"В {path} нет обязательных колонок: {sorted(missing)}")

        for row in reader:
            rows.append(
                {
                    key: int(row[key]) if key in {"step", "body"} else float(row[key])
                    for key in row
                }
            )

    if not rows:
        raise SystemExit(f"В {path} не найдены строки траекторий")

    return rows


def trajectories_from_rows(rows):
    """Группирует плоские CSV-строки в серии координат по каждому телу."""
    trajectories = defaultdict(lambda: {"step": [], "x": [], "y": [], "z": []})

    for row in rows:
        body = row["body"]
        trajectories[body]["step"].append(row["step"])
        trajectories[body]["x"].append(row["x"])
        trajectories[body]["y"].append(row["y"])
        trajectories[body]["z"].append(row["z"])

    return dict(sorted(trajectories.items()))


def validate_trajectories(trajectories):
    """Проверяет ограничения для Unity-визуализации и возвращает метрики."""
    all_coords = []
    steps = None
    max_delta = 0.0

    for body, coords in trajectories.items():
        body_steps = coords["step"]
        if steps is None:
            steps = body_steps
        elif body_steps != steps:
            raise SystemExit(f"У тела {body} отличается последовательность шагов")

        for x, y, z in zip(coords["x"], coords["y"], coords["z"]):
            all_coords.extend([x, y, z])

        for i in range(1, len(body_steps)):
            prev = (coords["x"][i - 1], coords["y"][i - 1], coords["z"][i - 1])
            curr = (coords["x"][i], coords["y"][i], coords["z"][i])
            max_delta = max(max_delta, math.dist(prev, curr))

    min_coord = min(all_coords)
    max_coord = max(all_coords)
    if min_coord < -50 or max_coord > 50:
        raise SystemExit(
            f"Координаты вышли за выбранный куб 100x100: [{min_coord}; {max_coord}]"
        )
    if max_delta > 50:
        raise SystemExit(f"Слишком большое перемещение между соседними шагами: {max_delta}")

    return {
        "bodies": len(trajectories),
        "steps": len(steps or []),
        "min_coord": min_coord,
        "max_coord": max_coord,
        "max_delta": max_delta,
    }


def set_equal_axes(ax, trajectories):
    """Выравнивает масштабы осей Matplotlib, чтобы орбиты не искажались."""
    xs, ys, zs = [], [], []
    for coords in trajectories.values():
        xs.extend(coords["x"])
        ys.extend(coords["y"])
        zs.extend(coords["z"])

    x_mid = (min(xs) + max(xs)) / 2
    y_mid = (min(ys) + max(ys)) / 2
    z_mid = (min(zs) + max(zs)) / 2
    radius = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)) / 2
    radius = max(radius, 1.0)

    ax.set_xlim(x_mid - radius, x_mid + radius)
    ax.set_ylim(y_mid - radius, y_mid + radius)
    ax.set_zlim(z_mid - radius, z_mid + radius)
    ax.set_box_aspect((1, 1, 1))


def plot_trajectories(trajectories, output_path, title):
    """Рисует траектории всех тел в одну 3D PNG-картинку."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fig = plt.figure(figsize=(9, 8))
    ax = fig.add_subplot(111, projection="3d")

    for body, coords in trajectories.items():
        label = f"body_{body}"
        ax.plot(coords["x"], coords["y"], coords["z"], label=label, linewidth=1.6)
        ax.scatter(coords["x"][0], coords["y"][0], coords["z"][0], s=24, marker="o")
        ax.scatter(coords["x"][-1], coords["y"][-1], coords["z"][-1], s=34, marker="^")

    ax.set_xlabel("X")
    ax.set_ylabel("Y")
    ax.set_zlabel("Z")
    ax.set_title(title)
    ax.legend()
    ax.grid(True)
    set_equal_axes(ax, trajectories)

    plt.tight_layout()
    plt.savefig(output_path, dpi=160)
    plt.close(fig)


def main():
    """Запускает полный цикл чтения, проверки, построения графика и вывода метрик."""
    args = parse_args()
    if not args.input.exists():
        raise SystemExit(
            f"Файл {args.input} не найден. Запусти: cd modulation && go run ./cmd/simulator"
        )

    rows = read_rows(args.input)
    trajectories = trajectories_from_rows(rows)
    metrics = validate_trajectories(trajectories)
    plot_trajectories(trajectories, args.output, args.title)

    print(f"saved: {args.output}")
    print(
        "metrics:",
        f"bodies={metrics['bodies']}",
        f"steps={metrics['steps']}",
        f"bounds=[{metrics['min_coord']:.3f}; {metrics['max_coord']:.3f}]",
        f"max_delta={metrics['max_delta']:.6f}",
    )


if __name__ == "__main__":
    main()
