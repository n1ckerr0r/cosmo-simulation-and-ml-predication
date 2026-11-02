# ML Prediction

The ML part trains on simulated CSVs placed in `ml-prediction/data` (not stored in git, see `data/README.md`). The code reads both plain `*_dataset.csv` files and large datasets split into `*.csv.parts/`.

## What Is Trained

`src/train_trajectory.py` compares several models:

- `velocity_baseline` is a physics-informed one-step baseline;
- `mean_delta_by_scenario_body` is the mean shift per scenario and body;
- `ridge_delta` is ridge regression for the `next_x/y/z` shift;
- `polynomial_ridge_delta` is ridge regression with quadratic features.

Metrics are saved to `predictions/metrics.json`: MAE, RMSE, R2, max error and radius error. The best artifacts are saved to `models/`, and compact browser data to `../browser-visualization/data/`.

## Running

```bash
python3 ml-prediction/src/train_trajectory.py
```

Quick local run:

```bash
python3 ml-prediction/src/train_trajectory.py \
  --max-rows-per-dataset 8000 \
  --max-visualization-points 2400
```

## CSV Predictions

To produce separate prediction CSVs:

```bash
python3 ml-prediction/src/predict_trajectory.py
```

This can create large files (git-ignored), so the browser visualization uses a compact JSON export by default.
