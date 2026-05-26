from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler


# Корень ML-проекта:
# ml-prediction/
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Папка с исходными датасетами.
DATA_DIR = PROJECT_ROOT / "data"

DATASET_FILENAMES = [
    "001_binary_inward_spiral_dataset.csv",
    "002_binary_collision_dataset.csv",
    "003_massive_flyby_perturbation_dataset.csv",
    "004_sun_two_planets_dataset.csv",
    "005_sun_seven_planets_dataset.csv",
    "006_sun_planet_moon_dataset.csv",
]


# Признаки, которые модель получает на вход.
FEATURE_COLUMNS = [
    "scenario_id",
    "body",
    "mass",
    "x",
    "y",
    "z",
    "vx",
    "vy",
    "vz",
    "ax",
    "ay",
    "az",
]

# Координаты, которые будем предсказывать.
COORDINATE_COLUMNS = ["x", "y", "z"]


def scenario_id_from_filename(filename: str) -> int:
    """
    Возвращает числовой ID сценария из имени файла.
    """

    return int(filename.split("_", 1)[0])


def load_dataset(filename: str, scenario_id: int | None = None) -> pd.DataFrame:
    """
    Загружает CSV-файл из папки data/.
    """

    path = DATA_DIR / filename

    if not path.exists():
        raise FileNotFoundError(f"Файл с данными не найден: {path}")

    df = pd.read_csv(path)
    df["scenario_id"] = (
        scenario_id if scenario_id is not None else scenario_id_from_filename(filename)
    )

    return df


def add_future_targets(
    df: pd.DataFrame,
    horizon: int,
    step_interval: int = 10,
) -> tuple[pd.DataFrame, list[str]]:
    """
    Создает колонки будущих координат с пропуском шагов.

    Например:
        horizon = 30
        step_interval = 10

    Тогда модель будет предсказывать:
        future_x_10, future_y_10, future_z_10
        future_x_20, future_y_20, future_z_20
        ...
        future_x_300, future_y_300, future_z_300
    """

    group_columns = ["scenario_id", "body"] if "scenario_id" in df.columns else ["body"]
    df = df.sort_values([*group_columns, "step"]).copy()

    target_columns: list[str] = []

    for h in range(1, horizon + 1):
        real_shift = h * step_interval

        for coord in COORDINATE_COLUMNS:
            column_name = f"future_{coord}_{real_shift}"

            df[column_name] = df.groupby(group_columns)[coord].shift(-real_shift)

            target_columns.append(column_name)

    df = df.dropna()

    return df, target_columns


def prepare_trajectory_data(
    filename: str,
    horizon: int = 30,
    step_interval: int = 10,
    scenario_id: int | None = None,
    test_size: float = 0.2,
):
    """
    Полностью подготавливает данные для обучения модели.
    """

    print("Загрузка датасета...")
    df = load_dataset(filename, scenario_id=scenario_id)

    print("Удаление пропусков...")
    df = df.dropna()

    print("Создание future target колонок...")
    df, target_columns = add_future_targets(
        df,
        horizon,
        step_interval,
    )

    # X — входные признаки.
    X = df[FEATURE_COLUMNS]

    # y — будущая траектория.
    y = df[target_columns]

    print("Разделение train/test...")
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=test_size,
        shuffle=False,
    )

    print("Нормализация данных...")

    # scaler для входных признаков.
    x_scaler = StandardScaler()

    # scaler для выходных координат.
    y_scaler = StandardScaler()

    # fit_transform только на train.
    X_train_scaled = x_scaler.fit_transform(X_train)
    y_train_scaled = y_scaler.fit_transform(y_train)

    # test только transform.
    X_test_scaled = x_scaler.transform(X_test)
    y_test_scaled = y_scaler.transform(y_test)

    return (
        X_train_scaled,
        X_test_scaled,
        y_train_scaled,
        y_test_scaled,
        x_scaler,
        y_scaler,
        target_columns,
    )
