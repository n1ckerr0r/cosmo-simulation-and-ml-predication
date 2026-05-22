# Промежуточные Результаты

Эта папка хранит результаты работы модуля `modulation`: ML-датасеты, картинки траекторий и копию скрипта для визуализации.

## Что Здесь Лежит

| Файлы | Назначение |
|---|---|
| `*_dataset.csv` | CSV-датасеты, которые генерирует Go-симулятор. В них есть координаты, скорости, ускорения, энергия и целевые координаты следующего шага для ML. |
| `*_trajectory.png` | 3D-графики траекторий, построенные Python-скриптом по CSV-датасетам. |
| `simple-vizualizator.py` | Копия универсального визуализатора, чтобы графики можно было пересоздать прямо из этой папки. |

## Как Создать Данные

Из папки `modulation`:

```bash
go run ./cmd/simulator
```

Команда пересоздаёт CSV-файлы `*_dataset.csv`.

## Как Создать Картинку

Скрипт не выбирает сценарий по умолчанию. Нужно явно передать входной CSV, выходной PNG и заголовок:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 simple-vizualizator.py \
  --input intermediate-result/006_sun_planet_moon_dataset.csv \
  --output intermediate-result/006_sun_planet_moon_trajectory.png \
  --title "Simulation 006: sun, planet, moon"
```

Если запускать скрипт из самой папки `intermediate-result`, пути можно писать короче:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 simple-vizualizator.py \
  --input 006_sun_planet_moon_dataset.csv \
  --output 006_sun_planet_moon_trajectory.png \
  --title "Simulation 006: sun, planet, moon"
```

## Проверки Скрипта

Перед построением графика скрипт проверяет:

- наличие колонок `step`, `body`, `x`, `y`, `z`;
- одинаковую последовательность шагов у всех тел;
- попадание координат в куб `100 x 100`;
- отсутствие слишком больших скачков между соседними шагами.
