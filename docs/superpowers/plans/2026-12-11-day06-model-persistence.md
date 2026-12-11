# Day 6 — Model Persistence and Startup Loading Implementation Plan

**Goal:** Сохранять обученный pipeline с метаданными на диск, загружать его при старте и показывать состояние через `GET /model/status`.
**Architecture:** `src/hw3/model_store.py` отвечает за артефакт и joblib-файл, `src/hw3/model_registry.py` — за текущую модель в памяти и загрузку при старте. `main.py` использует FastAPI lifespan для загрузки, сохраняет модель после `/model/train` и отдаёт статус. Артефакт содержит pipeline, метрики и время обучения.
**Tech Stack:** Python 3.13, uv, FastAPI, Pydantic v2, scikit-learn, joblib, pytest, ruff, ty.
**Spec:** День 6 `fastapi_churn_day06` из сообщения пользователя.

## Global Constraints

- Путь по умолчанию: `models/churn_model.joblib` от корня проекта; каталог уже в `.gitignore`.
- Артефакт — `ModelArtifact(pipeline, metrics, trained_at)`: метрики и время переживают перезапуск вместе с моделью.
- `trained_at` — timezone-aware UTC; в JSON отдаётся ISO-строкой.
- `save_churn_model` создаёт родительский каталог и возвращает путь; `load_churn_model` проверяет тип артефакта.
- `POST /model/train` после успешного обучения сохраняет артефакт и обновляет реестр; ответ остаётся `ModelMetrics`, как в Day 5.
- `GET /model/status` возвращает `trained: bool`, `trained_at: datetime | None`, `metrics: ModelMetrics | None`.
- Загрузка при старте не должна ронять приложение: отсутствующий, битый или чужой файл логируется, реестр остаётся пустым.
- Путь к файлу можно переопределить аргументом; тесты используют `tmp_path`, а не настоящий `models/`.
- Реестр — модульная глобальная структура с `get_current_model` / `set_current_model` / `clear_current_model`; тесты сбрасывают её.
- Day 1–5 эндпоинты не меняются; `/predict` пока остаётся echo.
- Модель загружается только из доверенного локального артефакта.

## Requirements → Proof

| Требование | Доказательство |
| --- | --- |
| `save_churn_model` сохраняет артефакт | unit-тест: файл создан в `tmp_path`, включая вложенный каталог |
| `load_churn_model` загружает артефакт | unit-тест: pipeline, метрики и `trained_at` совпадают после round-trip; предсказания одинаковы |
| Ошибки загрузки обработаны | тесты: отсутствующий файл → `FileNotFoundError`; чужой объект → `ValueError` |
| После обучения модель сохранена | API-тест: `POST /model/train` создаёт файл и обновляет реестр |
| При старте модель загружается | API-тест: сохранить артефакт, очистить реестр, войти в `TestClient(app)` как в lifespan, `/model/status` → `trained=true` |
| Старт без модели безопасен | API-тест: отсутствующий файл не роняет lifespan, status → `trained=false` |
| Битый файл не роняет старт | API-тест: текстовый файл вместо joblib, status → `trained=false` |
| Статус показывает всё нужное | API-тест: `trained`, `trained_at`, метрики; OpenAPI ссылается на `ModelStatus`/`ModelMetrics` |
| Перезапуск сохраняет модель | демо: train → остановка → новый процесс → status с теми же метриками |
| Нет регрессий | тесты Day 1–5 зелёные |

## Review Focus

- Артефакт должен содержать и pipeline, и метаданные, иначе после рестарта нечего показать в статусе.
- Загрузка при старте не должна падать на `FileNotFoundError`, `pickle`-ошибках и неверном типе.
- Тесты не должны писать в настоящий `models/`: только `tmp_path` через monkeypatch пути.
- Глобальный реестр может протекать между тестами — нужен autouse fixture со сбросом.
- `POST /model/train` сохраняет артефакт до обновления реестра; при ошибке записи не выдаёт ложный успех.
- JSON-сериализация `datetime` и `ModelMetrics | None`.
- `TestClient` должен запускать lifespan через context manager, иначе загрузка при старте не проверится.
- Регрессия `/`, `/predict`, `/dataset/*`, метрик `/model/train`.

## Tasks

### Task 1: Model store and registry

**Files:** create `src/hw3/model_store.py`, create `src/hw3/model_registry.py`, create `tests/test_day06_store.py`.
**Interfaces:** adds `ModelArtifact`, `DEFAULT_MODEL_PATH`, `save_churn_model(artifact, path=None) -> Path`, `load_churn_model(path=None) -> ModelArtifact`, and registry functions `get_current_model`, `set_current_model`, `clear_current_model`, `load_model_into_registry(path=None)`.

- [ ] write failing tests: save/load round-trip, predictions preserved, parent directory created, missing file raises, wrong artifact raises, registry set/get/clear, registry loads valid file and ignores missing/corrupt files
- [ ] run them and confirm failure because the modules do not exist
- [ ] implement artifact, joblib save/load and registry
- [ ] run targeted tests, full suite, ruff, ty
- [ ] commit

### Task 2: Startup, status and saving on train

**Files:** modify `src/hw3/schemas.py`, modify `main.py`, create `tests/test_day06_api.py`.
**Interfaces:** adds `ModelStatus`; consumes store/registry; changes `POST /model/train` to persist and register; adds `GET /model/status`; adds lifespan startup load.

- [ ] write failing tests: status without model, train creates file and updates status, lifespan loads saved artifact, missing/corrupt file does not crash, OpenAPI schemas, Day 1–5 regression
- [ ] run them and confirm `/model/status` returns `404`
- [ ] add schema, lifespan, persistence in train, status endpoint
- [ ] run targeted tests, full suite, ruff, ty
- [ ] commit

### Task 3: Real restart proof and docs

**Files:** modify `README.md`, `AGENTS.md`, `LEARNINGS.md`.
**Interfaces:** consumes `/model/train` and `/model/status`; no code signatures.

- [ ] ensure `models/churn_model.joblib` отсутствует перед демо
- [ ] start `uv run uvicorn main:app --reload`, wait for HTTP `200`
- [ ] `GET /model/status` → `trained=false`
- [ ] `POST /model/train` → метрики; `GET /model/status` → `trained=true` с временем и метриками
- [ ] stop the whole process group, confirm port free
- [ ] start a new uvicorn process; `GET /model/status` → те же метрики после рестарта
- [ ] `curl /docs` → `200`; stop server
- [ ] document artifact, persistence, status and restart in `README.md` and `AGENTS.md`
- [ ] append `# Day 6 — Model persistence` to `LEARNINGS.md`
- [ ] run full verification and commit

## Definition of Done

- [ ] Каждая строка требований доказана тестом или демо.
- [ ] Тесты были замечены падающими до реализации.
- [ ] Полный набор проверок зелёный.
- [ ] Демо показывает реальный рестарт с загруженной моделью.
- [ ] Day 1–5 работают.
- [ ] Коммиты раздельные: план, store/registry, API, документы.
