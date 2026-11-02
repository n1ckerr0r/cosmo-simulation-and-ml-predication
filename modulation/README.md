# `modulation` Module

`modulation` contains the physics scenarios, ML dataset generation and a universal 3D trajectory visualizer.

## Layout

```text
cmd/simulator/                 Go simulator entry point
internal/physics/              vectors, gravity, integrator, energy
internal/simulation/           simulation engine and scenario set
internal/output/               ML-ready CSV writer
simple-vizualizator.py         universal Python visualizer
intermediate-result/           generated CSVs and PNGs (git-ignored)
```

How the pipeline works:

1. Go takes scenarios from `internal/simulation/scenarios.go`.
2. For each scenario the engine computes the motion of the bodies.
3. `internal/output.Writer` saves the result directly in ML format.
4. The Python script reads the CSV, takes only `step`, `body`, `x`, `y`, `z` and draws a PNG plot for any number of bodies.

## Dataset Format

Go writes a CSV with these columns:

```csv
step,body,mass,x,y,z,vx,vy,vz,ax,ay,az,speed,acceleration,energy,center_x,center_y,center_z,rel_x,rel_y,rel_z,rel_vx,rel_vy,rel_vz,radius_to_center,next_x,next_y,next_z
```

`x`, `y`, `z` are used for visualization. Velocity, acceleration, energy, center-of-mass features and `next_x,next_y,next_z` are used to train a model that predicts the next coordinate.

## Running

From the `modulation` folder:

```bash
go run ./cmd/simulator/main.go
```

This creates CSV files in `intermediate-result/` (not stored in git).

Tests:

```bash
go test ./...
```

## Visualization

The script has no default scenario: pass the input CSV, output PNG and title explicitly.

```bash
python3 simple-vizualizator.py \
  --input intermediate-result/006_sun_planet_moon_dataset.csv \
  --output intermediate-result/006_sun_planet_moon_trajectory.png \
  --title "Simulation 006: sun, planet, moon"
```

The script checks that:

- all bodies have the same step sequence;
- coordinates stay inside the cube `[-50; 50]`;
- displacement per step does not exceed the allowed limit;
- the CSV has the required columns `step`, `body`, `x`, `y`, `z`.

## Scenarios

| # | Scenario | Bodies | Steps | dt | CSV |
|---:|---|---:|---:|---:|---|
| 001 | Two bodies of roughly equal mass orbit their common center of mass | 2 | 500000 | 0.01 | `001_binary_inward_spiral_dataset.csv` |
| 002 | Two bodies make many shrinking revolutions and collide | 2 | 25258 | 0.01 | `002_binary_collision_dataset.csv` |
| 003 | A massive body flies between two fixed bodies and pulls them closer | 3 | 1600 | 0.01 | `003_massive_flyby_perturbation_dataset.csv` |
| 004 | A central body and two planets on different orbits | 3 | 20000 | 0.01 | `004_sun_two_planets_dataset.csv` |
| 005 | A central body and seven planets at different radii | 8 | 200000 | 0.001 | `005_sun_seven_planets_dataset.csv` |
| 006 | A fixed central object, a planet around it and a moon around the planet | 3 | 160000 | 0.00005 | `006_sun_planet_moon_dataset.csv` |

All scenarios fit a `100 x 100` working cube, i.e. coordinates stay between `-50` and `50`.

## ML Notes

For next-coordinate training the CSV already contains:

- current coordinates `x`, `y`, `z`;
- velocity `vx`, `vy`, `vz`;
- acceleration `ax`, `ay`, `az`;
- speed magnitude `speed`;
- acceleration magnitude `acceleration`;
- system energy `energy`;
- center of mass `center_x`, `center_y`, `center_z`;
- coordinates and velocities relative to the center of mass;
- targets `next_x`, `next_y`, `next_z`.

This is enough for a baseline `current state -> next position` model. For more stable long-trajectory prediction, a window of several previous steps can be added later during ML dataset preparation.
