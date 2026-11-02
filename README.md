# Cosmo Simulation And ML Prediction

> **This is a pet project.** It is a personal learning and experimentation playground, not production software. Expect rough edges, and no stability or support guarantees.

A learning pipeline for simulating the motion of celestial bodies, training one-step/rollout ML models on the simulated data, and showing the trajectories in a browser or in Unity.

## Architecture

```text
modulation/                 Go simulator: physics, scenarios, CSV export
ml-prediction/              Python ML: training, metrics, rollout export
browser-visualization/      interactive browser 3D visualization
vizualization/              Unity/C# visualization of true vs predicted CSV
```

Data flow:

1. `modulation` generates ML-ready CSV datasets.
2. `ml-prediction` trains models and exports metrics, pickle/json artifacts and compact data for the browser.
3. `browser-visualization` shows a comparison visualization without Unity.
4. `vizualization` plays a CSV with `sim_id,step,body,x_true,...,x_pred,...` columns in Unity and exposes a C# API for demo control.

## Data Is Not Stored In The Repository

Generated data (CSV datasets, predicted rollouts, the browser `trajectories.json`, the Unity `StreamingAssets` CSV) is **not** committed and is git-ignored. Regenerate it locally:

```bash
make simulate                                  # writes CSVs to modulation/intermediate-result/
mkdir -p ml-prediction/data
cp modulation/intermediate-result/*_dataset.csv ml-prediction/data/
make train                                     # or make train-fast
```

## Quick Start

```bash
make test
make train-fast
make browser
```

The browser visualization opens at `http://127.0.0.1:8090`.

## Unity Demo

The Unity project lives in `vizualization/` and targets Unity `6000.4.2f1`.

Add an empty `GameObject` with the `MotionVisualizer` script to the scene. The script reads `Assets/StreamingAssets/ml_pred.csv` (generate or provide it yourself, it is not in the repo) and creates spheres, trails, a camera and a light if they are missing.

Public C# API for demos:

```csharp
visualizer.LoadDemoVisualization(1, "ml_pred.csv");
visualizer.PlayPlayback();
visualizer.PausePlayback();
visualizer.TogglePlayback();
visualizer.RestartPlayback();
visualizer.SelectSimulation(2);
visualizer.SeekToProgress(0.5f);
visualizer.SetPlaybackSpeed(30f);
visualizer.SetStepSkip(20);
visualizer.SetTrueLayerVisible(true);
visualizer.SetPredictedLayerVisible(true);
```

Demo hotkeys: `Space` play/pause, `R` restart, left/right arrows to step, `1`/`2` to pick a simulation.

## Guardrails

- Input CSVs are parsed by header name, not by fixed column index.
- The Unity visualization indexes records by step and never scans the whole dataset every frame.
- Local environments, caches, Unity `Library/Temp/Obj/Logs`, Node `node_modules/` and temporary ML artifacts are git-ignored.
- Common commands are collected in the `Makefile`.

## Notes On Datasets

Large datasets may be a plain CSV or a `*.csv.parts/` directory. The Python ML code can read both. Do not keep local intermediate files in the project root: use a subproject or `/tmp`.
