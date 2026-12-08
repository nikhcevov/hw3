# Day 2 — Pydantic Churn Models Implementation Plan

**Goal:** Описать признаки churn двумя Pydantic-моделями и проверить их через временный `POST /predict` и `/docs`.
**Architecture:** Модели живут в `src/hw3/schemas.py`: `FeatureVectorChurn` — входные признаки, `DatasetRowChurn` наследует их и добавляет `churn`. `main.py` импортирует входную модель и возвращает её из `POST /predict`, поэтому FastAPI строит схему запроса и ответа автоматически.
**Tech Stack:** Python 3.13, uv, FastAPI, Pydantic v2, pytest, TestClient (httpx2), ruff, ty.
**Spec:** День 2 `fastapi_churn_day02` из сообщения пользователя.

## Global Constraints

- Сохраняем Day 1: `GET /` возвращает `{"message": "ml churn service is running"}`.
- Поля и типы строго по заданию: 9 признаков в `FeatureVectorChurn`, плюс `churn: int` только в `DatasetRowChurn`.
- `DatasetRowChurn` наследуется от `FeatureVectorChurn`, поля не дублируются.
- `POST /predict` — временный: принимает `FeatureVectorChurn` и возвращает те же данные, без ML-логики.
- Никаких дополнительных ограничений (enum, диапазоны, `extra="forbid"`), которых нет в задании.
- `DatasetRowChurn` не обязан появляться в `/docs`: он пока не используется эндпоинтом.

## Requirements → Proof

| Требование | Доказательство |
| --- | --- |
| `FeatureVectorChurn` с 9 полями и нужными типами | unit-тест: модель принимает валидный словарь, `model_dump()` совпадает, набор полей равен ожидаемому |
| `DatasetRowChurn` содержит те же признаки + `churn` | unit-тест: модель принимает полный словарь, `churn` доступен, набор полей = 9 + 1 |
| `POST /predict` принимает `FeatureVectorChurn` | API-тест: валидный JSON → `200`, ответ равен отправленному JSON |
| Схема видна в `/docs` | тест `/openapi.json`: путь `/predict` есть, request/response ссылаются на `FeatureVectorChurn`; демо: `/docs` отдаёт `200` |
| Day 1 не сломан | существующий тест `GET /` остаётся зелёным |
| Проект зелёный | `pytest`, `ruff check`, `ruff format --check`, `ty check` |

## Review Focus

- Pydantic v2 API (`BaseModel`, `model_dump`), без устаревших v1-вызовов.
- Наследование не теряет и не переименовывает поля; `churn` идёт только в строке датасета.
- Ответ `/predict` действительно повторяет вход, а не пустой объект или обёртку.
- `/docs` и `/openapi.json` строятся без ошибок и показывают схему запроса/ответа.
- Невалидный или неполный вход даёт `422`, сервер не падает.
- Регрессия Day 1 после добавления нового роутера.

## Tasks

### Task 1: Pydantic models

**Files:** create `src/hw3/schemas.py`, create `tests/test_day02_schemas.py`.
**Interfaces:** produces `FeatureVectorChurn`, `DatasetRowChurn` (subclass) with exact field names/types.

- [ ] write failing tests for both models: valid data, dumped fields, `churn` only in `DatasetRowChurn`
- [ ] run them and confirm failure because `hw3.schemas` does not exist
- [ ] implement the two models with the minimum field declarations
- [ ] run targeted tests
- [ ] run full suite, ruff, ty
- [ ] commit

### Task 2: Temporary predict endpoint

**Files:** modify `main.py`, create `tests/test_day02_api.py`.
**Interfaces:** consumes `FeatureVectorChurn`; produces `POST /predict -> FeatureVectorChurn` and OpenAPI schema.

- [ ] write failing tests: valid POST returns same JSON; missing field returns `422`; `/openapi.json` exposes the request/response schema; `GET /` still works
- [ ] run them and confirm `/predict` returns `404`
- [ ] add the endpoint with the model as request and response
- [ ] run targeted tests, then full suite, ruff, ty
- [ ] commit

### Task 3: Live proof and docs

**Files:** modify `README.md`, `AGENTS.md`, `LEARNINGS.md`.
**Interfaces:** consumes `/predict` and `/docs`; no code signatures.

- [ ] start `uv run uvicorn main:app --reload`
- [ ] `curl POST /predict` with a full feature vector; confirm echoed JSON
- [ ] `curl /docs` and `/openapi.json`; confirm `200` and the schemas
- [ ] stop the server and confirm the port is free
- [ ] document endpoints in `README.md` and `AGENTS.md`
- [ ] append `# Day 2 — Pydantic churn models` to `LEARNINGS.md`
- [ ] run full verification and commit

## Definition of Done

- [ ] Каждая строка требований доказана тестом или демо.
- [ ] Тесты были замечены падающими до реализации.
- [ ] Полный набор проверок зелёный.
- [ ] Демо показывает echo-ответ и доступные `/docs`.
- [ ] Day 1 работает.
- [ ] Коммиты раздельные: план, модели, эндпоинт, документы.
