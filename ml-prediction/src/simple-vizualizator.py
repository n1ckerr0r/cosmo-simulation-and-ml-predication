"""Universal 3D trajectory visualizer for modulation ML datasets.

The script reads CSV files produced by the Go simulator. Only the columns
``step``, ``body``, ``x``, ``y`` and ``z`` are needed to draw the plot. The other
ML features are ignored, so the same visualizer works for
two bodies, a massive flyby and systems with several planets.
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
    """Parse command-line arguments: input CSV, output PNG and title."""
    parser = argparse.ArgumentParser(
        description="Draw a 3D trajectory plot from a modulation ML dataset."
    )
    parser.add_argument(
        "--input",
        type=Path,
        required=True,
        help="CSV dataset with the required columns: step,body,x,y,z.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="Path where the PNG image is saved.",
    )
    parser.add_argument(
        "--title",
        required=True,
        help="Plot title.",
    )
    return parser.parse_args()


def read_rows(path):
    """Read the simulator CSV and convert numeric fields to Python numbers."""
    rows = []
    with path.open("r", newline="") as f:
        reader = csv.DictReader(f)
        required = {"step", "body", "x", "y", "z"}
        missing = required.difference(reader.fieldnames or [])
        if missing:
            raise SystemExit(f"{path} is missing required columns: {sorted(missing)}")

        for row in reader:
            rows.append(
                {
                    key: int(row[key]) if key in {"step", "body"} else float(row[key])
                    for key in row
                }
            )

    if not rows:
        raise SystemExit(f"No trajectory rows found in {path}")

    return rows


def trajectories_from_rows(rows):
    """Group flat CSV rows into coordinate series per body."""
    trajectories = defaultdict(lambda: {"step": [], "x": [], "y": [], "z": []})

    for row in rows:
        body = row["body"]
        trajectories[body]["step"].append(row["step"])
        trajectories[body]["x"].append(row["x"])
        trajectories[body]["y"].append(row["y"])
        trajectories[body]["z"].append(row["z"])

    return dict(sorted(trajectories.items()))


def validate_trajectories(trajectories):
    """Check the constraints required by the Unity visualization and return metrics."""
    all_coords = []
    steps = None
    max_delta = 0.0

    for body, coords in trajectories.items():
        body_steps = coords["step"]
        if steps is None:
            steps = body_steps
        elif body_steps != steps:
            raise SystemExit(f"Body {body} has a different step sequence")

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
            f"Coordinates left the 100x100 cube: [{min_coord}; {max_coord}]"
        )
    if max_delta > 50:
        raise SystemExit(f"Displacement between adjacent steps is too large: {max_delta}")

    return {
        "bodies": len(trajectories),
        "steps": len(steps or []),
        "min_coord": min_coord,
        "max_coord": max_coord,
        "max_delta": max_delta,
    }


def set_equal_axes(ax, trajectories):
    """Equalize Matplotlib axis scales so orbits are not distorted."""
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
    """Draw the trajectories of all bodies into a single 3D PNG image."""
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
    """Run the full cycle: read, validate, plot and print metrics."""
    args = parse_args()
    if not args.input.exists():
        raise SystemExit(
            f"File {args.input} not found. Run: cd modulation && go run ./cmd/simulator"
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
