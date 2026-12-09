# Day 4 — Churn Preprocessing and Train/Test Split Implementation Plan

**Goal:** Подготовить churn-данные к обучению: X/y, явные типы признаков, обработка пропусков и стратифицированное разбиение train/test с отчётом.
**Architecture:** `src/hw3/preprocessing.py` работает с `pandas.DataFrame`: выделяет X/y по явным спискам колонок, делит данные через `train_test_split`, заполняет пропуски статистиками только train-части и строит `DatasetSplitInfo`. `dataset.py` получает `load_dataframe()` рядом с существующим `load_dataset()`: модели остаются для API-превью, DataFrame — для ML-подготовки. `main.py` отдаёт `GET /dataset/split-info`.
**Tech Stack:** Python 3.13, uv, FastAPI, Pydantic v2, pandas, scikit-learn (`train_test_split`), pytest, TestClient, ruff, ty.
**Spec:** День 4 `fastapi_churn_day04` из сообщения пользователя.

## Global Constraints

- Числовые признаки: `monthly_fee`, `usage_hours`, `support_requests`, `account_age_months`, `failed_payments`, `autopay_enabled`.
- Категориальные признаки: `region`, `device_type`, `payment_method`.
- Целевой признак: `churn`; вместе списки покрывают все 9 входных колонок и не пересекаются.
- `autopay_enabled` считается числовым бинарным признаком (`0`/`1`), а не категорией.
- Параметры разбиения фиксированы: `test_size=0.2`, `random_state=42`, `stratify=y`.
- Пропуски в признаках заполняются статистиками train-части: медиана для числовых, мода для категориальных; test не влияет на заполнение.
- Строки с пропущенным `churn` отбрасываются до разбиения: без метки обучать нельзя.
- `GET /dataset/split-info` возвращает `train` и `test`, каждый с `rows` и `churn_distribution` (ключи-строки `"0"`/`"1"`).
- Day 3 `load_dataset`, `/dataset/preview` и `/dataset/info` не меняются.
- Модель не обучается и не сериализуется в этот день.

## Requirements → Proof

| Требование | Доказательство |
| --- | --- |
| X и y разделяются | тест: `X` содержит 9 признаков без `churn`, `y` — только `churn`, длины совпадают |
| Пропуски обрабатываются | тест с `NaN` в числовой и категориальной колонках: после подготовки `NaN` нет, числовая заполнена медианой train, категориальная — модой train |
| Признаки делятся на числовые и категориальные | тест: константы совпадают с заданием, не пересекаются, покрывают все входные колонки |
| Разбиение через sklearn | тест: `X_train` 1600 строк, `X_test` 400, используются `train_test_split` и `stratify=y` |
| Распределение churn проверяется | тест: суммы классов равны размерам частей, оба класса есть в train и test, доля `churn=1` отличается не более чем на 0.01 |
| `GET /dataset/split-info` работает | API-тест: `200`, размеры 1600/400, распределения совпадают с `prepare_data(load_dataframe())` |
| Схема видна в `/docs` | тест `/openapi.json`: путь есть, ответ ссылается на `DatasetSplitInfo` |
| Нет регрессий | тесты Day 1–3 остаются зелёными |
| Датасет читается pandas | тест: `load_dataframe()` имеет форму `(2000, 10)` и ожидаемые колонки |

## Review Focus

- Утечка данных: импутация обучается только на train, test заполняется теми же значениями.
- Стратификация сохраняет доли классов; при 2000 строках ожидаем 1600/400.
- `NaN` в категориальной колонке не должен превращаться в строку `"nan"` до импутации.
- Пропуск в `churn`: строка удаляется, а не заполняется фиктивной меткой.
- Согласованность двух слоёв: preview/info по-прежнему используют `DatasetRowChurn`, preprocessing — DataFrame.
- Детерминизм: повторный вызов даёт одинаковые размеры и распределения.
- Регрессия старых эндпоинтов и OpenAPI.

## Tasks

### Task 1: Preprocessing module

**Files:** modify `src/hw3/schemas.py`, modify `src/hw3/dataset.py`, create `src/hw3/preprocessing.py`, create `tests/test_day04_preprocessing.py`.
**Interfaces:** adds `load_dataframe(path=DEFAULT_DATASET_PATH) -> pd.DataFrame`, `NUMERIC_FEATURES`, `CATEGORICAL_FEATURES`, `TARGET`, `DatasetSplit`, `prepare_data(frame, test_size=0.2, random_state=42) -> DatasetSplit`, `summarize_split(split) -> DatasetSplitInfo`; adds `SplitPart`/`DatasetSplitInfo` schemas.

- [ ] write failing tests: pandas shape/dtypes, explicit feature lists, X/y split, missing feature imputation from train, missing target removal, deterministic stratified 1600/400 split, summary counts
- [ ] run them and confirm failure because the preprocessing module and schemas do not exist
- [ ] implement loader, feature constants, imputation, split and summary with the minimum code
- [ ] run targeted tests, full suite, ruff, ty
- [ ] commit

### Task 2: Split info endpoint

**Files:** modify `main.py`, create `tests/test_day04_api.py`.
**Interfaces:** consumes `load_dataframe`, `prepare_data`, `summarize_split`; produces `GET /dataset/split-info -> DatasetSplitInfo`.

- [ ] write failing tests: endpoint payload matches computed split, sizes and class sums, OpenAPI link to `DatasetSplitInfo`, Day 1–3 regression
- [ ] run them and confirm `/dataset/split-info` returns `404`
- [ ] add the endpoint
- [ ] run targeted tests, full suite, ruff, ty
- [ ] commit

### Task 3: Live proof and docs

**Files:** modify `README.md`, `AGENTS.md`, `LEARNINGS.md`.
**Interfaces:** consumes `/dataset/split-info`; no code signatures.

- [ ] start `uv run uvicorn main:app --reload`, wait for a real HTTP `200`
- [ ] `curl /dataset/split-info`; confirm 1600/400 and churn distributions
- [ ] `curl /docs`; confirm `200`
- [ ] stop the whole server process group and confirm port 8000 is free
- [ ] document preprocessing, constants, endpoint and examples in `README.md` and `AGENTS.md`
- [ ] append `# Day 4 — Preprocessing and train/test split` to `LEARNINGS.md`
- [ ] run full verification and commit

## Definition of Done

- [ ] Каждая строка требований доказана тестом или демо.
- [ ] Тесты были замечены падающими до реализации.
- [ ] Полный набор проверок зелёный.
- [ ] Демо показывает реальные размеры и распределения.
- [ ] Day 1–3 работают.
- [ ] Коммиты раздельные: план, preprocessing, эндпоинт, документы.
