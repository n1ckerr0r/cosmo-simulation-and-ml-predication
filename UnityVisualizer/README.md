# Gravity Simulation Visualizer (Unity)

Интерактивная визуализация результатов n-body гравитационных симуляций
и ML-предсказаний траекторий из папки [`results/`](../results) на верхнем уровне репозитория.

## Требования

- **Unity 6 (6000.0.x LTS)** — установить через Unity Hub.
- Модули: **WebGL Build Support** (для деплоя), **Windows Build Support (IL2CPP)** (для desktop).
- Поскольку проект использует **URP (Universal Render Pipeline)**, при первом открытии Unity сам подтянет нужные пакеты по `Packages/manifest.json`.

## Первый запуск (5 минут)

1. Откройте **Unity Hub → Open → выберите папку `UnityVisualizer/`**.
2. Дождитесь импорта пакетов (URP, TextMeshPro, UI Toolkit). Это занимает 1–3 минуты.
3. Если Unity предложит обновить версию проекта — соглашайтесь.
4. После открытия редактора:
   - **Edit → Project Settings → Graphics**: убедитесь, что Scriptable Render Pipeline Settings = URP-Asset (Unity создаст автоматически, либо создайте через `Create → Rendering → URP Asset (with Universal Renderer)`).
   - **Project window → Assets/Resources/UI → правый клик → Create → UI Toolkit → Panel Settings Asset** → переименуйте в **`PanelSettings`** (тот же файл, который указан в `UIRoot.cs`). Удалите `PanelSettings.asset.txt`.
5. В верхнем меню: **Tools → Gravity Vis → Create Main Scene**.
   Это создаст и сохранит `Assets/Scenes/Main.unity` со всеми системами, добавит её в Build Settings.
6. Нажмите **Play**. Откроется меню сценариев → выбираете → запуск.

## Управление

| Действие | Клавиша |
|---|---|
| Вращение камеры | ЛКМ + drag |
| Перемещение камеры | ПКМ + drag |
| Масштаб | Колесо мыши |
| Авто-облёт | Кнопка `🎥 Auto` |
| Сброс камеры | Кнопка `⊕ Reset` |
| Пауза / возобновить | Кнопка `▶ / ⏸` |
| Стоп | Кнопка `⏹ Stop` |
| Повтор симуляции | Кнопка `⏮ Restart` |
| Включить цикл | Кнопка `🔁 Loop` |
| ML-режим | Кнопка `🤖 ML` |
| Перемотка | Слайдер внизу |
| Скорость | Кнопки `0.25× … 10×` |

## Архитектура

```
Assets/
  Scripts/
    Data/           — CSV-парсер, склейка split-файлов, каталог сценариев
    Simulation/     — PlaybackController (play/pause/loop/scrub), SimulationManager
    Rendering/      — BodyVisualizer, материалы, палитра, starfield
    UI/             — UIRoot, MainMenu, HUD, Loading (UI Toolkit)
    Camera/         — OrbitCameraController
    Bootstrap/      — AppBootstrap (строит сцену программно)
    Editor/         — SceneSetupTool (меню Tools/Gravity Vis)
  Resources/UI/     — AppRoot.uxml, Styles.uss, PanelSettings
  StreamingAssets/
    results/        — копия данных из ../results (CSV симуляций и ML)
```

## Данные

Папка `Assets/StreamingAssets/results/` — копия `results/` корня репо.
При запуске `DataLoader` читает CSV через `UnityWebRequest` (работает и на WebGL).

Поддержка split-файлов: если CSV отсутствует, а рядом есть папка `*.csv.parts/part001..N`,
`SplitFileAssembler` склеивает их в памяти.

**Обновление данных:** при изменении `results/` запустите ребилд:

```powershell
Remove-Item -Recurse -Force UnityVisualizer/Assets/StreamingAssets/results
Copy-Item -Recurse results UnityVisualizer/Assets/StreamingAssets/results
```

## Сборка WebGL (локально)

1. **File → Build Settings → WebGL → Switch Platform**.
2. **Player Settings → Publishing Settings → Compression Format = Brotli**.
3. **Player Settings → Resolution → WebGL Template = Default**.
4. **Build** → выберите папку `build/WebGL`.
5. Для локального теста: `cd build/WebGL && python -m http.server 8080`.

## Деплой WebGL

### Вариант A: GitHub Pages (через Actions)

В корне репо есть workflow `.github/workflows/unity-webgl-deploy.yml`.
Нужно добавить в **Settings → Secrets and variables → Actions**:

- `UNITY_LICENSE` — содержимое `.ulf` лицензии (Personal или Pro).
- `UNITY_EMAIL`, `UNITY_PASSWORD` — учётка Unity.

И включить GitHub Pages: **Settings → Pages → Source = GitHub Actions**.
После пуша в `main` workflow сам соберёт WebGL и опубликует на `https://<user>.github.io/<repo>/`.

### Вариант B: itch.io

1. Соберите WebGL локально (см. выше).
2. Заархивируйте папку `build/WebGL` в `.zip`.
3. На itch.io: **Create new project → Kind = HTML → Uploads → Upload zip**, отметьте «This file will be played in the browser».

### Вариант C: Vercel/Netlify

Положите `build/WebGL` в любую статическую хостинг-папку. Никаких runtime-зависимостей нет.

## FAQ

**Q: Чёрный экран без тел?**
A: Проверьте, что `Tools → Gravity Vis → Create Main Scene` отработало без ошибок, и что URP активирован в `Project Settings → Graphics`.

**Q: Нет свечения / bloom?**
A: Добавьте на сцену `GameObject → Volume → Global Volume`, профиль → добавьте Override **Bloom** (Threshold 0.8, Intensity 1.5) и **Tonemapping = ACES**.

**Q: WebGL ругается на память?**
A: `Player Settings → WebGL → Publishing → Initial Memory = 512 MB`.
