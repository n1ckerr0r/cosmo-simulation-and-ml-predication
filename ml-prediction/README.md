# ML Prediction

Новая ML-часть обучается на симулированных CSV из `ml-prediction/data`.
Код умеет читать как обычные `*_dataset.csv`, так и большие датасеты,
разбитые на `*.csv.parts/`.

## Что Обучается

`src/train_trajectory.py` сравнивает несколько моделей:

- `velocity_baseline` — физически-информированный one-step baseline;
- `mean_delta_by_scenario_body` — средний сдвиг по сценарию и телу;
- `ridge_delta` — ridge-регрессия для сдвига `next_x/y/z`;
- `polynomial_ridge_delta` — ridge-регрессия с квадратичными признаками.

Метрики сохраняются в `predictions/metrics.json`: MAE, RMSE, R2, max error и
ошибка радиуса. Лучшие артефакты сохраняются в `models/`, а компактные данные
для браузера — в `../browser-visualization/data/`.

## Запуск

```bash
python3 ml-prediction/src/train_trajectory.py
```

Для быстрого локального прогона:

```bash
python3 ml-prediction/src/train_trajectory.py \
  --max-rows-per-dataset 8000 \
  --max-visualization-points 2400
```

## Предсказания CSV

Если нужны отдельные CSV с предсказаниями:

```bash
python3 ml-prediction/src/predict_trajectory.py
```

Это может создать большие файлы, поэтому браузерная визуализация по умолчанию
использует компактный JSON-экспорт.
