# Day 5 — Churn Model Training Implementation Plan

**Goal:** Собрать первый ML-pipeline для churn, обучить LogisticRegression и отдавать accuracy/F1 через `POST /model/train`.
**Architecture:** `src/hw3/training.py` строит `Pipeline` из `ColumnTransformer` (масштабирование чисел, OneHotEncoder категорий), обучает на `DatasetSplit` из Day 4 и считает метрики на test. `main.py` добавляет эндпоинт, который читает `data/churn_dataset.csv` и возвращает `ModelMetrics`. Модель в этот день не сохраняется на диск.
**Tech Stack:** Python 3.13, uv, FastAPI, Pydantic v2, pandas, scikit-learn (`Pipeline`, `ColumnTransformer`, `StandardScaler`, `OneHotEncoder`, `LogisticRegression`), pytest, ruff, ty.
**Spec:** День 5 `fastapi_churn_day05` из сообщения пользователя.

## Global Constraints

- Модель: `LogisticRegression(max_iter=1000, random_state=42, class_weight="balanced")`.
- `class_weight="balanced"` выбран осознанно: при доле churn ≈ 20% дефолтная модель предсказывает почти только класс `0` (exploratory F1 ≈ 0.045). Балансировка даёт рабочий baseline: accuracy ≈ 0.59, F1 ≈ 0.35. Метрики будут проверены тестами и демо.
- Числовые признаки: `SimpleImputer(median)` → `StandardScaler`.
- Категориальные признаки: `SimpleImputer(most_frequent)` → `OneHotEncoder(handle_unknown="ignore")`.
- Числовые/категориальные списки берутся из `preprocessing.py`, не дублируются.
- `train_churn_model(training_dataset: pd.DataFrame) -> Pipeline` — публичная функция, возвращает **обученный** pipeline.
- `evaluate_churn_model(pipeline, training_dataset) -> ModelMetrics` считает `accuracy` и `f1` для положительного класса `churn=1` на том же детерминированном test-split.
- `POST /model/train` возвращает ровно `{"accuracy": float, "f1": float}`.
- Ошибки: файл датасета отсутствует → `404`; пустой DataFrame → `400`; данные, на которых нельзя обучить (например, один класс), → `400`.
- Модель не сериализуется и не загружается — это следующие дни.
- Day 1–4 эндпоинты и тесты не меняются.

## Requirements → Proof

| Требование | Доказательство |
| --- | --- |
| Выбрана простая модель | тест: финальный шаг pipeline — `LogisticRegression` |
| Числовые признаки масштабируются | тест: в numeric-ветке `StandardScaler` |
| Категориальные кодируются OneHot | тест: в categorical-ветке `OneHotEncoder`; unseen-категория не ломает predict |
| Preprocessing и модель объединены | тест: `build_churn_pipeline()` возвращает `Pipeline` с `ColumnTransformer` и классификатором |
| `train_churn_model` возвращает обученный pipeline | тест: результат — `Pipeline`, `predict()` даёт 400 предсказаний классов `0/1` |
| Метрики accuracy и F1 считаются | тест: значения совпадают с ручным `accuracy_score`/`f1_score` на test-split |
| `POST /model/train` работает | API-тест: `200`, ключи `accuracy`/`f1`, значения совпадают с пересчётом, F1 > 0.3 |
| Пустой/отсутствующий датасет обработан | API-тесты с monkeypatch: `FileNotFoundError → 404`, пустой DataFrame → `400` |
| Схема видна в `/docs` | тест `/openapi.json`: путь есть, ответ ссылается на `ModelMetrics` |
| Нет регрессий | тесты Day 1–4 зелёные |

## Review Focus

- Утечка: scaler/encoder/модель обучаются только на `X_train`, метрики — на `X_test`.
- Pipeline должен принимать сырые признаки и не падать на неизвестной категории.
- F1 считается для churn=1, а не macro/weighted average.
- Двойной вызов `prepare_data` в train/evaluate детерминирован (`random_state=42`), поэтому метрики относятся к тому же split.
- Пустой файл/DataFrame обрабатывается до sklearn с понятным HTTP-кодом.
- `class_weight="balanced"` не должен маскировать отсутствие сигнала: F1 проверяется порогом.
- Регрессия старых путей и OpenAPI.

## Tasks

### Task 1: Training pipeline and metrics

**Files:** modify `src/hw3/schemas.py`, create `src/hw3/training.py`, create `tests/test_day05_training.py`.
**Interfaces:** adds `ModelMetrics`, `build_churn_pipeline() -> Pipeline`, `train_churn_model(pd.DataFrame) -> Pipeline`, `evaluate_churn_model(pipeline, pd.DataFrame) -> ModelMetrics`.

- [ ] write failing tests: pipeline structure, scaler/onehot presence, fitted pipeline can predict, unseen category survives, metrics match manual sklearn scores and beat thresholds
- [ ] run them and confirm failure because `hw3.training` / `ModelMetrics` do not exist
- [ ] implement schema, pipeline, training and evaluation
- [ ] run targeted tests, full suite, ruff, ty
- [ ] commit

### Task 2: Train endpoint and error handling

**Files:** modify `main.py`, create `tests/test_day05_api.py`.
**Interfaces:** consumes training functions; produces `POST /model/train -> ModelMetrics`.

- [ ] write failing tests: success payload matches recomputation, missing file → `404`, empty frame → `400`, OpenAPI response schema, Day 1–4 regression
- [ ] run them and confirm `/model/train` returns `404`
- [ ] add the endpoint and boundary error handling
- [ ] run targeted tests, full suite, ruff, ty
- [ ] commit

### Task 3: Live proof and docs

**Files:** modify `README.md`, `AGENTS.md`, `LEARNINGS.md`.
**Interfaces:** consumes `/model/train`; no code signatures.

- [ ] start `uv run uvicorn main:app --reload`, wait for a real HTTP `200`
- [ ] `curl -X POST /model/train`; confirm accuracy/F1 and compare with a second call (determinism)
- [ ] `curl /docs`; confirm `200`
- [ ] stop the whole server process group and confirm port 8000 is free
- [ ] document pipeline, imbalance choice, endpoint and metrics in `README.md` and `AGENTS.md`
- [ ] append `# Day 5 — Baseline churn model` to `LEARNINGS.md`
- [ ] run full verification and commit

## Definition of Done

- [ ] Каждая строка требований доказана тестом или демо.
- [ ] Тесты были замечены падающими до реализации.
- [ ] Полный набор проверок зелёный.
- [ ] Демо показывает реальные accuracy/F1 и повторяемость.
- [ ] Day 1–4 работают.
- [ ] Коммиты раздельные: план, pipeline, эндпоинт, документы.
