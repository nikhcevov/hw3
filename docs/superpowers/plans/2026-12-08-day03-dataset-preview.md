# Day 3 — Dataset Loading and Preview Implementation Plan

**Goal:** Загружать `churn_dataset.csv` в типизированные объекты и отдавать его превью и статистику через API.
**Architecture:** `src/hw3/dataset.py` читает CSV стандартной библиотекой, валидирует каждую строку как `DatasetRowChurn` и строит `DatasetInfo`. `main.py` добавляет два read-only эндпоинта, которые используют этот модуль; путь к датасету вычисляется от корня проекта, а не от текущей директории.
**Tech Stack:** Python 3.13, uv, FastAPI, Pydantic v2, pytest, TestClient (httpx2), ruff, ty.
**Spec:** День 3 `fastapi_churn_day03` из сообщения пользователя.

## Global Constraints

- Датасет уже лежит в `data/churn_dataset.csv`; путь по умолчанию — `DEFAULT_DATASET_PATH`.
- CSV читается с заголовком, UTF-8; каждая строка становится `DatasetRowChurn`, а не остаётся сырым словарём.
- `GET /dataset/preview` возвращает первые `n` строк в исходном порядке; `n` — query-параметр, по умолчанию `5`, минимум `1`.
- `GET /dataset/info` возвращает `rows`, `columns`, `features`, `churn_distribution`.
- `features` — все 10 колонок датасета в порядке модели, включая целевой `churn`; `columns` совпадает с длиной списка.
- `churn_distribution` — словарь с ключами-строками `"0"` и `"1"` (JSON не умеет int-ключи); оба класса присутствуют даже при нуле.
- Day 1 и Day 2 продолжают работать; ML-логики и загрузки файлов через API в этот день нет.
- `pandas` остаётся в зависимостях, но Day 3 хранит данные как `list[DatasetRowChurn]` — этого достаточно и это проще типизировать.

## Requirements → Proof

| Требование | Доказательство |
| --- | --- |
| Датасет лежит в `data/` | тест: `DEFAULT_DATASET_PATH` существует и указывает на `data/churn_dataset.csv` |
| Модуль читает CSV | unit-тест на временном CSV в `tmp_path` возвращает строки |
| Строки становятся `DatasetRowChurn` | тест: все элементы `isinstance(..., DatasetRowChurn)`, числовые поля имеют типы `int`/`float` |
| Данные хранятся типизированно | `load_dataset()` возвращает `list[DatasetRowChurn]` длиной 2000 |
| `GET /dataset/preview` отдаёт первые N строк | API-тест: по умолчанию 5 строк, `?n=3` — 3 строки, значения совпадают с началом датасета |
| `GET /dataset/info` отдаёт статистику | API-тест: `rows=2000`, `columns=10`, 10 признаков, сумма распределения = 2000 |
| Ошибок при загрузке нет | полный датасет читается в тесте и в живом демо |
| Схемы видны в `/docs` | тест `/openapi.json`: оба пути есть, preview ссылается на `DatasetRowChurn`, info — на `DatasetInfo` |
| Нет регрессий | тесты Day 1 и Day 2 остаются зелёными |

## Review Focus

- Путь к датасету не зависит от рабочей директории (`Path(__file__)`, не относительный путь).
- CSV-строки конвертируются в правильные типы; `"9.99"` становится `float`, а не строкой.
- Границы `n`: `n=1` работает, `n=0` даёт `422`, `n` больше числа строк возвращает весь датасет.
- Распределение churn считается по фактическим данным (1597 / 403), а не захардкожено.
- Порядок признаков и строк стабилен между `preview` и `info`.
- Регрессия `/`, `/predict` и их OpenAPI-схем после добавления роутеров.

## Tasks

### Task 1: Dataset module and info model

**Files:** modify `src/hw3/schemas.py`, create `src/hw3/dataset.py`, create `tests/test_day03_dataset.py`.
**Interfaces:** produces `DEFAULT_DATASET_PATH: Path`, `load_dataset(path=DEFAULT_DATASET_PATH) -> list[DatasetRowChurn]`, `build_dataset_info(rows) -> DatasetInfo`; adds `DatasetInfo` to schemas.

- [ ] write failing tests: default path exists, custom CSV loads, rows are models with numeric types, full dataset has 2000 rows, info counts and distribution are correct
- [ ] run them and confirm failure because `hw3.dataset` / `DatasetInfo` do not exist
- [ ] implement `DatasetInfo`, loader and info builder with the minimum code
- [ ] run targeted tests, full suite, ruff, ty
- [ ] commit

### Task 2: Dataset endpoints

**Files:** modify `main.py`, create `tests/test_day03_api.py`.
**Interfaces:** consumes `load_dataset`, `build_dataset_info`; produces `GET /dataset/preview?n=5 -> list[DatasetRowChurn]`, `GET /dataset/info -> DatasetInfo`.

- [ ] write failing tests: preview default and `?n=3`, preview matches dataset head, `n=0` is `422`, info payload, OpenAPI paths/schemas, Day 1/2 regression
- [ ] run them and confirm the paths return `404`
- [ ] add both endpoints
- [ ] run targeted tests, full suite, ruff, ty
- [ ] commit

### Task 3: Live proof and docs

**Files:** modify `README.md`, `AGENTS.md`, `LEARNINGS.md`.
**Interfaces:** consumes the two endpoints; no code signatures.

- [ ] start `uv run uvicorn main:app --reload`
- [ ] `curl /dataset/preview?n=3`; confirm 3 typed rows
- [ ] `curl /dataset/info`; confirm 2000 rows, 10 columns, distribution
- [ ] `curl /docs`; confirm `200`
- [ ] stop the server and confirm the port is free
- [ ] document endpoints and examples in `README.md` and `AGENTS.md`
- [ ] append `# Day 3 — Dataset loading and preview` to `LEARNINGS.md`
- [ ] run full verification and commit

## Definition of Done

- [ ] Каждая строка требований доказана тестом или демо.
- [ ] Тесты были замечены падающими до реализации.
- [ ] Полный набор проверок зелёный.
- [ ] Демо показывает реальные 3 строки и статистику полного датасета.
- [ ] Day 1 и Day 2 работают.
- [ ] Коммиты раздельные: план, модуль, эндпоинты, документы.
