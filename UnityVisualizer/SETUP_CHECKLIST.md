# Чек-лист настройки (10 минут после клонирования)

## 1. Открытие проекта

- [ ] Установить **Unity Hub** + **Unity 6.0.x LTS** (с модулями WebGL + Windows IL2CPP).
- [ ] В Unity Hub: **Open → выбрать папку `UnityVisualizer/`**.
- [ ] Дождаться импорта пакетов (URP, UI Toolkit, TMP). 1–3 минуты.

## 2. URP

- [ ] **Edit → Project Settings → Graphics → Scriptable Render Pipeline Settings**:
  - Если пусто: правый клик в Project window → **Create → Rendering → URP Asset (with Universal Renderer)**.
  - Перетащить созданный URP-Asset в это поле.
- [ ] Открыть созданный URP-Asset, в инспекторе включить **HDR** и **Post Processing**.

## 3. UI Toolkit Panel Settings

- [ ] В `Assets/Resources/UI/`: правый клик → **Create → UI Toolkit → Panel Settings Asset**.
- [ ] Переименовать в **`PanelSettings`** (без расширения).
- [ ] Удалить `PanelSettings.asset.txt` (placeholder).

## 4. Сцена и Build Settings

- [ ] **Tools → Gravity Vis → Create Main Scene**.
- [ ] Откроется сцена `Main.unity` и добавится в Build Settings.

## 5. Post Processing (опционально, для красоты)

- [ ] В сцене: **GameObject → Volume → Global Volume**.
- [ ] В инспекторе Volume → **New (Profile)** → **Add Override**:
  - **Bloom**: Threshold = 0.8, Intensity = 1.5, Scatter = 0.7.
  - **Tonemapping**: Mode = ACES.
  - **Vignette**: Intensity = 0.4.
- [ ] На Main Camera → компонент **Universal Additional Camera Data** → Post Processing = ON.

## 6. Запуск

- [ ] Нажать **Play**.
- [ ] В меню выбрать сценарий → ЗАПУСТИТЬ.
- [ ] Должна загрузиться сцена, тела двигаются по орбитам.

## 7. WebGL сборка

- [ ] **File → Build Settings → WebGL → Switch Platform** (один раз, долго).
- [ ] **Player Settings → Publishing Settings → Compression Format = Brotli**.
- [ ] **Player Settings → WebGL → Memory Size = 512**.
- [ ] **Build** → папка `build/WebGL`.
- [ ] Тест локально: `python -m http.server 8080` в этой папке.

## Если что-то не работает

| Симптом | Решение |
|---|---|
| Розовые тела | URP-Asset не назначен в Graphics. Шаг 2. |
| Пустой UI | `PanelSettings` не создан в `Resources/UI/`. Шаг 3. |
| Нет тел при Play | Папка `StreamingAssets/results/` пуста. Скопируйте `../results/` в неё. |
| Нет свечения | Шаг 5 + HDR в URP-Asset. |
| Меню не отвечает | Проверьте, что в сцене есть `EventSystem` (создаётся `SceneSetupTool` автоматически). |
