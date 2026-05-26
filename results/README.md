# Результаты Проекта

Папка `results` хранит готовые артефакты проекта: результаты физического моделирования, будущие результаты ML-предсказания, материалы для визуализации и общий Python-скрипт для построения графиков.

## Структура Папок

```text
results/
  modulation/              готовые CSV-датасеты и PNG-графики физических симуляций
  ml-predication/          место для результатов ML-предсказания
  vizualization/           место для файлов и артефактов визуализации
  simple-vizualizator.py   универсальный скрипт построения 3D-графиков
  split_large_files.py     скрипт разделения и восстановления больших файлов
  split_manifest.json      манифест для восстановления разделённых файлов
  README.md                это описание
```

## Для Чего Нужна Каждая Часть

### `modulation/`

Здесь лежат результаты Go-модуля `modulation`.

Файлы `*_dataset.csv` — это ML-ready датасеты физических симуляций. В них есть:

- координаты `x`, `y`, `z`;
- скорость `vx`, `vy`, `vz`;
- ускорение `ax`, `ay`, `az`;
- энергия системы;
- признаки относительно центра масс;
- целевые координаты следующего шага `next_x`, `next_y`, `next_z`.

Файлы `*_trajectory.png` — это 3D-графики траекторий, построенные по соответствующим CSV.

### `ml-predication/`

Папка предназначена для результатов ML-моделей: предсказанных координат, ошибок модели и дополнительных файлов анализа. Сейчас она выступает как место под следующий этап пайплайна.

### `vizualization/`

Папка предназначена для результатов визуализации и файлов, которые могут использоваться Unity-частью проекта.

### `simple-vizualizator.py`

Это универсальный Python-скрипт для построения 3D-графиков по CSV из `results/modulation`.

Скрипт не выбирает сценарий по умолчанию. Нужно явно передать:

- `--input` — входной CSV;
- `--output` — путь для PNG;
- `--title` — заголовок графика.

### `split_large_files.py`

Это Python-скрипт для разделения больших файлов на части, которые можно загрузить в GitHub.

По умолчанию лимит равен `100 MB`, а каждая часть создаётся строго меньше лимита: максимум `99,999,999` байт. Скрипт проходит по всей папке `results`, пропускает уже созданные папки `.parts`, создаёт `split_manifest.json` и сохраняет SHA-256 хеши для проверки восстановления.

Папки вида `*.parts/` содержат части исходного файла:

```text
005_sun_seven_planets_dataset.csv.parts/
  part001
  part002
  part003
```

## Как Пользоваться Визуализатором

Из корня проекта:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 results/simple-vizualizator.py \
  --input results/modulation/006_sun_planet_moon_dataset.csv \
  --output results/modulation/006_sun_planet_moon_trajectory.png \
  --title "Simulation 006: sun, planet, moon"
```

Скрипт использует только колонки `step`, `body`, `x`, `y`, `z`. Остальные ML-признаки в CSV игнорируются при визуализации.

Перед построением графика скрипт проверяет:

- наличие обязательных колонок `step`, `body`, `x`, `y`, `z`;
- одинаковую последовательность шагов у всех тел;
- попадание координат в куб `100 x 100`, то есть в диапазон `[-50; 50]`;
- отсутствие слишком больших скачков между соседними шагами.

## Как Разделить Большие Файлы

Из корня проекта:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 results/split_large_files.py split --delete-original
```

Что делает команда:

- ищет все файлы в `results`, которые больше лимита;
- делит каждый такой файл на части меньше `100 MB`;
- создаёт рядом папку `<имя_файла>.parts`;
- записывает информацию для восстановления в `results/split_manifest.json`;
- удаляет исходный большой файл после успешного разделения, если указан флаг `--delete-original`.

Если нужно только создать части, но оставить исходные большие файлы на месте, запустите без `--delete-original`:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 results/split_large_files.py split
```

Лимит можно поменять вручную. Например, для частей меньше `95 MB`:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 results/split_large_files.py split --limit-mb 95 --delete-original
```

## Как Собрать Файлы Обратно

После клонирования репозитория или скачивания частей исходные CSV можно восстановить по манифесту:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 results/split_large_files.py restore
```

Команда читает `results/split_manifest.json`, склеивает части из `.parts/` в исходные файлы и проверяет SHA-256 хеш. Если файл уже существует, скрипт остановится, чтобы случайно его не перезаписать.

Чтобы принудительно перезаписать существующие восстановленные файлы:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 results/split_large_files.py restore --overwrite
```

## Сценарии В `modulation`

| № | Сценарий | Тела | CSV | PNG |
|---:|---|---:|---|---|
| 001 | Два тела примерно равной массы вращаются вокруг общего центра масс | 2 | `001_binary_inward_spiral_dataset.csv` | `001_binary_inward_spiral_trajectory.png` |
| 002 | Два тела делают много сужающихся оборотов и сталкиваются | 2 | `002_binary_collision_dataset.csv` | `002_binary_collision_trajectory.png` |
| 003 | Массивное тело пролетает между двумя неподвижными телами и стягивает их ближе | 3 | `003_massive_flyby_perturbation_dataset.csv` | `003_massive_flyby_perturbation_trajectory.png` |
| 004 | Центральное тело и две планеты на разных орбитах | 3 | `004_sun_two_planets_dataset.csv` | `004_sun_two_planets_trajectory.png` |
| 005 | Центральное тело и семь планет на разных радиусах | 8 | `005_sun_seven_planets_dataset.csv` | `005_sun_seven_planets_trajectory.png` |
| 006 | Закреплённый центральный объект, планета вокруг него и спутник вокруг планеты | 3 | `006_sun_planet_moon_dataset.csv` | `006_sun_planet_moon_trajectory.png` |

## Как Обновить Результаты

Новые CSV генерируются из Go-модуля:

```bash
cd modulation
go run ./cmd/simulator/main.go
```

После этого нужные CSV и PNG можно перенести или скопировать в `results/modulation`, чтобы папка `results` оставалась общей точкой хранения готовых артефактов.
