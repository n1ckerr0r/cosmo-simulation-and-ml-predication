from pathlib import Path

import joblib
import pandas as pd

from dataset import FEATURE_COLUMNS, scenario_id_from_filename


# Корень ML-проекта.
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Папка с датасетами.
DATA_DIR = PROJECT_ROOT / "data"

# Папка с моделями.
MODEL_DIR = PROJECT_ROOT / "models"

# Папка для промежуточных результатов.
INTERMEDIATE_DIR = PROJECT_ROOT / "intermediate-result"


# Датасет, из которого берем начальное состояние.
DATASET_FILENAME = "002_binary_collision_dataset.csv"

# ID тела.
BODY_ID = 0

# Стартовый шаг.
START_STEP = 0


def load_models():
    """
    Загружает модель и scaler'ы.
    """

    model = joblib.load(MODEL_DIR / "trajectory_random_forest.joblib")

    x_scaler = joblib.load(MODEL_DIR / "trajectory_x_scaler.joblib")

    y_scaler = joblib.load(MODEL_DIR / "trajectory_y_scaler.joblib")

    target_columns = joblib.load(MODEL_DIR / "trajectory_target_columns.joblib")

    return model, x_scaler, y_scaler, target_columns


def load_start_state() -> pd.DataFrame:
    """
    Загружает одну строку состояния.
    """

    dataset_path = DATA_DIR / DATASET_FILENAME

    if not dataset_path.exists():
        raise FileNotFoundError(f"Датасет не найден: {dataset_path}")

    df = pd.read_csv(dataset_path)
    df["scenario_id"] = scenario_id_from_filename(DATASET_FILENAME)

    selected = df[(df["body"] == BODY_ID) & (df["step"] == START_STEP)]

    if selected.empty:
        raise ValueError(f"Не найдено состояние body={BODY_ID}, step={START_STEP}")

    return selected.iloc[[0]]


def prediction_to_dataframe(
    prediction: list[float],
    target_columns: list[str],
) -> pd.DataFrame:
    """
    Превращает prediction в DataFrame.

    Теперь target_columns имеют вид:
        future_x_10
        future_y_10
        future_z_10
        future_x_20
        ...

    Поэтому step берем из имени колонки.
    """

    rows = []
    values_by_column = dict(zip(target_columns, prediction))

    future_steps = sorted(
        {
            int(column_name.split("_")[-1])
            for column_name in target_columns
        }
    )

    for future_step in future_steps:
        rows.append(
            {
                "step": START_STEP + future_step,
                "body": BODY_ID,
                "x": values_by_column[f"future_x_{future_step}"],
                "y": values_by_column[f"future_y_{future_step}"],
                "z": values_by_column[f"future_z_{future_step}"],
            }
        )

    return pd.DataFrame(rows)


def main() -> None:
    """
    Предсказывает будущую траекторию.
    """

    INTERMEDIATE_DIR.mkdir(parents=True, exist_ok=True)

    print("Загрузка модели...")
    model, x_scaler, y_scaler, target_columns = load_models()

    print("Загрузка начального состояния...")
    start_state = load_start_state()

    print("Начальное состояние:")
    print(start_state[["step", "body", "x", "y", "z", "vx", "vy", "vz"]])

    # Берем только признаки модели.
    X = start_state[FEATURE_COLUMNS].to_numpy(dtype="float32")

    # Нормализуем входные данные.
    X_scaled = x_scaler.transform(X)

    print("Предсказание траектории...")

    # Получаем prediction.
    prediction_scaled = model.predict(X_scaled)

    # Возвращаем реальные координаты.
    prediction = y_scaler.inverse_transform(prediction_scaled)[0]

    # Превращаем prediction в DataFrame.
    prediction_df = prediction_to_dataframe(
        prediction,
        target_columns,
    )

    output_path = INTERMEDIATE_DIR / "ml_pred.csv"

    # Сохраняем CSV.
    prediction_df.to_csv(output_path, index=False)

    print(f"Предсказание сохранено в: {output_path}")

    print(prediction_df.head())


if __name__ == "__main__":
    main()
