# Day 7 — Churn Prediction Endpoint Implementation Plan

**Goal:** Использовать сохранённую модель в `POST /predict`: принимать одного клиента или батч, возвращать класс churn и вероятности классов.
**Architecture:** `src/hw3/prediction.py` превращает `FeatureVectorChurn` в DataFrame, вызывает `predict`/`predict_proba` и собирает `PredictionResponseChurn`. `main.py` берёт текущий артефакт из реестра Day 6, нормализует single/batch и отдаёт ответ той же формы; при отсутствии модели возвращает `503`. OpenAPI получает примеры запроса и ответа.
**Tech Stack:** Python 3.13, uv, FastAPI, Pydantic v2, pandas, scikit-learn, joblib, pytest, ruff, ty.
**Spec:** День 7 `fastapi_churn_day07` из сообщения пользователя.

## Global Constraints

- Вход: `FeatureVectorChurn` или `list[FeatureVectorChurn]`.
- Выход повторяет форму входа: один объект → `PredictionResponseChurn`, список → `list[PredictionResponseChurn]`.
- `PredictionResponseChurn` содержит `churn: int` и `probabilities: dict[str, float]`; ключи — `"0"` и `"1"`, сумма вероятностей ≈ 1.
- Порядок батча сохраняется; вероятность берётся из `predict_proba`, класс — из `predict`.
- Модель не переобучается в `/predict`; используется только текущий артефакт из реестра Day 6.
- Если модель не загружена/не обучена → `503` с понятным сообщением и подсказкой про `POST /model/train`.
- Пустой батч `[]` возвращает `[]` без вызова модели.
- `/docs` должен показывать хотя бы один пример single-запроса, один batch-запроса, пример ответа и описание `503`.
- Старые тесты, ожидавшие echo-ответ `/predict`, обновляются под новое поведение.
- Day 1–6 остальные эндпоинты не меняются.

## Requirements → Proof

| Требование | Доказательство |
| --- | --- |
| Принимается один объект | API-тест: JSON-объект → `200`, ответ-объект с `churn` и `probabilities` |
| Принимается список | API-тест: JSON-массив из двух клиентов → `200`, массив из двух ответов в том же порядке |
| Предсказание идёт из модели | unit/API-тест: значения совпадают с `pipeline.predict`/`predict_proba` |
| Вероятности классов корректны | тест: ключи `{"0","1"}`, значения в `[0,1]`, сумма ≈ 1 |
| Ответ структурирован | тест: поля `PredictionResponseChurn`, OpenAPI ссылается на схему |
| Модель не обучена | тест: реестр пуст → `503`, detail содержит `POST /model/train` |
| Примеры в `/docs` | тест `/openapi.json`: request examples `single`/`batch`, response example, documented `503`; `/docs` отдаёт `200` |
| Пустой батч | тест: `[]` → `200 []` |
| Старые тесты обновлены | тесты Day 2–6 не ожидают echo и остаются зелёными |
| Нет регрессий | полный suite зелёный |

## Review Focus

- `predict_proba` возвращает колонки в порядке `pipeline.classes_`; нельзя предполагать порядок без проверки.
- DataFrame из Pydantic-моделей должен иметь те же 9 колонок и порядок, что при обучении.
- FastAPI union входа и выхода должен корректно отражаться в OpenAPI (`anyOf`) и не ломать single/batch.
- Registry может быть пустым; это штатная ситуация, а не `500`.
- Пустой список нельзя отправлять в sklearn `predict`.
- Примеры в `/docs` не должны расходиться с реальной формой ответа.
- Старые API-тесты Day 2, 3, 5, 6 вызывают `/predict` и ожидают echo — их нужно переписать.
- Регрессия training/status/dataset и загрузки модели.

## Tasks

### Task 1: Prediction core

**Files:** modify `src/hw3/schemas.py`, create `src/hw3/prediction.py`, create `tests/test_day07_prediction.py`.
**Interfaces:** adds `PredictionResponseChurn`; adds `predict_churn(pipeline: Pipeline, vectors: list[FeatureVectorChurn]) -> list[PredictionResponseChurn]`.

- [ ] write failing tests: single vector returns class and probabilities from pipeline, batch preserves order, keys are `"0"`/`"1"`, probabilities sum to 1, empty list returns `[]`
- [ ] run them and confirm failure because the module/schema do not exist
- [ ] implement the schema and prediction function
- [ ] run targeted tests, full suite, ruff, ty
- [ ] commit

### Task 2: Predict endpoint and docs examples

**Files:** modify `main.py`, modify `tests/test_day02_api.py`, `tests/test_day03_api.py`, `tests/test_day05_api.py`, `tests/test_day06_api.py`, create `tests/test_day07_api.py`.
**Interfaces:** consumes registry and `predict_churn`; produces `POST /predict` with single/batch union, `503` without model, OpenAPI examples.

- [ ] write failing tests: single/batch responses, match pipeline values, empty batch, `503` without model, OpenAPI examples and `503`, regression
- [ ] run them and confirm the endpoint still echoes / fails the new assertions
- [ ] implement union input/output, registry lookup, error and examples
- [ ] update old echo-based tests to the new contract
- [ ] run targeted tests, full suite, ruff, ty
- [ ] commit

### Task 3: Live client examples and docs

**Files:** modify `README.md`, `AGENTS.md`, `LEARNINGS.md`.
**Interfaces:** consumes `/predict`; no code signatures.

- [ ] start uvicorn with a saved model, wait for HTTP `200`
- [ ] call `/predict` for 3–4 разных профиля: лояльный, средний, рискованный
- [ ] call a batch and confirm response order and probabilities
- [ ] confirm `GET /docs` → `200` and examples are present
- [ ] stop the process group and confirm port 8000 is free
- [ ] document request/response and observed behaviour in `README.md` and `AGENTS.md`
- [ ] append `# Day 7 — Churn prediction endpoint` to `LEARNINGS.md`
- [ ] run full verification and commit

## Definition of Done

- [ ] Каждая строка требований доказана тестом или демо.
- [ ] Тесты были замечены падающими до реализации.
- [ ] Полный набор проверок зелёный.
- [ ] Демо показывает несколько разных клиентов и батч.
- [ ] Day 1–6 работают.
- [ ] Коммиты раздельные: план, prediction, API, документы.
