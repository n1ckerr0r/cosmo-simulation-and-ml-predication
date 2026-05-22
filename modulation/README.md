# Модуль `modulation`

`modulation` содержит физические сценарии, генерацию ML-датасетов и универсальную 3D-визуализацию траекторий.

## Как Устроен Проект

```text
cmd/simulator/                 точка запуска Go-симулятора
internal/physics/              векторы, гравитация, интегратор, энергия
internal/simulation/           движок симуляции и набор сценариев
internal/output/               запись ML-ready CSV
simple-vizualizator.py         универсальный Python-визуализатор
intermediate-result/           сгенерированные CSV, PNG и копия визуализатора
```

Пайплайн работает так:

1. Go берёт сценарии из `internal/simulation/scenarios.go`.
2. Для каждого сценария движок считает движение тел.
3. `internal/output.Writer` сохраняет результат сразу в ML-формате.
4. Python-скрипт читает CSV, берёт только `step`, `body`, `x`, `y`, `z` и строит PNG-график для любого количества тел.

## Формат Датасета

Go пишет CSV со следующими колонками:

```csv
step,body,mass,x,y,z,vx,vy,vz,ax,ay,az,speed,acceleration,energy,center_x,center_y,center_z,rel_x,rel_y,rel_z,rel_vx,rel_vy,rel_vz,radius_to_center,next_x,next_y,next_z
```

Поля `x`, `y`, `z` используются для визуализации. Поля скорости, ускорения, энергии, признаков относительно центра масс и `next_x,next_y,next_z` нужны для обучения модели, которая предсказывает следующую координату.

## Как Запустить

Из папки `modulation`:

```bash
go run ./cmd/simulator/main.go
```

Команда создаёт CSV-файлы в `intermediate-result/`.

Тесты:

```bash
go test ./...
```

## Визуализация

Скрипт не имеет сценария по умолчанию: входной CSV, выходной PNG и заголовок нужно передавать явно.

```bash
python3 simple-vizualizator.py \
  --input intermediate-result/006_sun_planet_moon_dataset.csv \
  --output intermediate-result/006_sun_planet_moon_trajectory.png \
  --title "Simulation 006: sun, planet, moon"
```

Скрипт проверяет, что:

- у всех тел одинаковая последовательность шагов;
- координаты остаются в кубе `[-50; 50]`;
- перемещение за один шаг не превышает допустимый предел;
- в CSV есть обязательные колонки `step`, `body`, `x`, `y`, `z`.

Копия скрипта также лежит в `intermediate-result/simple-vizualizator.py`, чтобы рядом с результатами был инструмент для их просмотра.

## Сценарии

| № | Сценарий | Тела | Шаги | dt | CSV | PNG |
|---:|---|---:|---:|---:|---|---|
| 001 | Два тела примерно равной массы вращаются вокруг общего центра масс | 2 | 500000 | 0.01 | `001_binary_inward_spiral_dataset.csv` | `001_binary_inward_spiral_trajectory.png` |
| 002 | Два тела делают много сужающихся оборотов и сталкиваются | 2 | 25258 | 0.01 | `002_binary_collision_dataset.csv` | `002_binary_collision_trajectory.png` |
| 003 | Массивное тело пролетает между двумя неподвижными телами и стягивает их ближе | 3 | 1600 | 0.01 | `003_massive_flyby_perturbation_dataset.csv` | `003_massive_flyby_perturbation_trajectory.png` |
| 004 | Центральное тело и две планеты на разных орбитах | 3 | 20000 | 0.01 | `004_sun_two_planets_dataset.csv` | `004_sun_two_planets_trajectory.png` |
| 005 | Центральное тело и семь планет на разных радиусах | 8 | 200000 | 0.001 | `005_sun_seven_planets_dataset.csv` | `005_sun_seven_planets_trajectory.png` |
| 006 | Закреплённый центральный объект, планета вокруг него и спутник вокруг планеты | 3 | 160000 | 0.00005 | `006_sun_planet_moon_dataset.csv` | `006_sun_planet_moon_trajectory.png` |

Все сценарии рассчитаны под рабочий куб `100 x 100`, то есть координаты должны оставаться в диапазоне от `-50` до `50`.

## Примечания По ML

Для обучения модели следующей координаты в CSV уже есть:

- текущие координаты `x`, `y`, `z`;
- скорость `vx`, `vy`, `vz`;
- ускорение `ax`, `ay`, `az`;
- модуль скорости `speed`;
- модуль ускорения `acceleration`;
- энергия системы `energy`;
- центр масс `center_x`, `center_y`, `center_z`;
- координаты и скорости относительно центра масс;
- целевые значения `next_x`, `next_y`, `next_z`.

Этого достаточно для базовой модели `current state -> next position`. Если позже понадобится предсказывать длинные траектории устойчивее, можно добавить окно из нескольких предыдущих шагов уже на стороне подготовки ML-датасета.
