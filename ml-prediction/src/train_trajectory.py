from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.neighbors import KNeighborsRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.preprocessing import StandardScaler

from dataset import DATASET_FILENAMES, DATA_DIR, FEATURE_COLUMNS, COORDINATE_COLUMNS


# Сколько будущих шагов предсказываем.
HORIZON = 30

# Интервал между предсказываемыми будущими шагами.
STEP_INTERVAL = 10

# Сколько строк брать от каждого тела для компактной локальной модели.
MAX_ROWS_PER_BODY = 2_500

# Первые шаги всегда нужны для сравнения прогноза 0..300.
ALWAYS_KEEP_FIRST_ROWS = 400

# Корень ML-проекта.
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Папка для промежуточных результатов.
INTERMEDIATE_DIR = PROJECT_ROOT / "intermediate-result"

# Папка для моделей.
MODEL_DIR = PROJECT_ROOT / "models"


def iter_prepared_datasets():
    """
    Загружает каждый сценарий и каждое тело отдельным блоком X/y.
    """

    future_steps = [h * STEP_INTERVAL for h in range(1, HORIZON + 1)]
    max_shift = future_steps[-1]
    target_columns = [
        f"future_{coord}_{future_step}"
        for future_step in future_steps
        for coord in COORDINATE_COLUMNS
    ]
    source_columns = sorted(
        set(["step", *[column for column in FEATURE_COLUMNS if column != "scenario_id"]])
    )

    for filename in DATASET_FILENAMES:
        print(f"Загрузка датасета: {filename}")
        scenario_id = int(filename.split("_", 1)[0])
        df = pd.read_csv(DATA_DIR / filename, usecols=source_columns)
        df["scenario_id"] = scenario_id
        df = df.dropna()

        for body, body_df in df.groupby("body", sort=True):
            body_df = body_df.sort_values("step")
            if len(body_df) <= max_shift:
                print(f"  пропуск body={body}: строк меньше {max_shift}")
                continue

            row_count = len(body_df) - max_shift
            X = body_df.iloc[:row_count][FEATURE_COLUMNS].to_numpy(dtype="float32")
            coords = body_df[COORDINATE_COLUMNS].to_numpy(dtype="float32")
            y = np.hstack(
                [coords[future_step : future_step + row_count] for future_step in future_steps]
            ).astype("float32", copy=False)

            yield filename, int(body), X, y, target_columns


def sample_rows(X: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """
    Берет компактную, но покрывающую весь сценарий выборку строк.
    """

    if len(X) <= MAX_ROWS_PER_BODY:
        return X, y

    first_count = min(ALWAYS_KEEP_FIRST_ROWS, len(X))
    remaining_count = MAX_ROWS_PER_BODY - first_count
    first_indices = np.arange(first_count)
    tail_indices = np.linspace(
        first_count,
        len(X) - 1,
        remaining_count,
        dtype=int,
    )
    indices = np.unique(np.concatenate([first_indices, tail_indices]))

    return X[indices], y[indices]


def main() -> None:
    """
    Обучает модель предсказания траектории.
    """

    # Создаем папки, если их нет.
    INTERMEDIATE_DIR.mkdir(parents=True, exist_ok=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    print("Подготовка scaler'ов и обучающей выборки по всем датасетам...")

    x_scaler = StandardScaler()
    y_scaler = StandardScaler()
    target_columns = None
    total_rows = 0
    sampled_x_parts = []
    sampled_y_parts = []

    for filename, body, X, y, current_target_columns in iter_prepared_datasets():
        x_scaler.partial_fit(X)
        y_scaler.partial_fit(y)
        X_sample, y_sample = sample_rows(X, y)
        sampled_x_parts.append(X_sample)
        sampled_y_parts.append(y_sample)
        target_columns = current_target_columns
        total_rows += len(X)
        print(
            f"  {filename}, body={body}:",
            f"{len(X)} строк всего,",
            f"{len(X_sample)} строк в модели",
        )

    if target_columns is None:
        raise RuntimeError("Не найдено строк для обучения.")

    print("Всего строк для обучения:", total_rows)
    print("Количество target колонок:", len(target_columns))

    X_train = np.vstack(sampled_x_parts)
    y_train = np.vstack(sampled_y_parts)
    X_train_scaled = x_scaler.transform(X_train).astype("float32")
    y_train_scaled = y_scaler.transform(y_train).astype("float32")

    print("Размер компактной обучающей выборки X:", X_train_scaled.shape)
    print("Размер компактной обучающей выборки y:", y_train_scaled.shape)

    model = KNeighborsRegressor(
        n_neighbors=1,
        weights="distance",
        algorithm="auto",
        metric="euclidean",
        n_jobs=4,
    )

    print("Обучение локальной KNN-модели...")
    model.fit(X_train_scaled, y_train_scaled)

    print("Подсчет ошибок на последних точках каждого сценария...")

    predicted_parts = []
    real_parts = []

    for filename, body, X, y, _ in iter_prepared_datasets():
        sample_size = min(2_000, len(X))
        X_sample = X[-sample_size:]
        y_sample = y[-sample_size:]
        predicted_scaled = model.predict(x_scaler.transform(X_sample).astype("float32"))
        predicted_parts.append(y_scaler.inverse_transform(predicted_scaled))
        real_parts.append(y_sample)
        print(f"  оценка: {filename}, body={body}, строк={sample_size}")

    predicted = np.vstack(predicted_parts)
    real = np.vstack(real_parts)

    mae = mean_absolute_error(real, predicted)
    mse = mean_squared_error(real, predicted)
    rmse = np.sqrt(mse)

    print("MAE:", mae)
    print("MSE:", mse)
    print("RMSE:", rmse)

    print("Сохранение модели...")

    # Сохраняем модель.
    joblib.dump(
        model,
        MODEL_DIR / "trajectory_random_forest.joblib",
    )

    # Сохраняем scaler входных данных.
    joblib.dump(
        x_scaler,
        MODEL_DIR / "trajectory_x_scaler.joblib",
    )

    # Сохраняем scaler выходных данных.
    joblib.dump(
        y_scaler,
        MODEL_DIR / "trajectory_y_scaler.joblib",
    )

    # Сохраняем список target колонок.
    joblib.dump(
        target_columns,
        MODEL_DIR / "trajectory_target_columns.joblib",
    )

    print("Модель успешно сохранена.")


if __name__ == "__main__":
    main()
