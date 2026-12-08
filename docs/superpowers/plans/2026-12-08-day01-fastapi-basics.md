# Day 1 — FastAPI Basics Implementation Plan

**Goal:** Поднять минимальный FastAPI-сервис с одним эндпоинтом и доказать, что он отвечает под uvicorn.
**Architecture:** Один корневой `main.py` создаёт `app = FastAPI()` и объявляет `GET /`. Тест через `TestClient` фиксирует контракт ответа, демо проверяет реальный запуск `uvicorn main:app --reload`.
**Tech Stack:** Python 3.13, uv, FastAPI, uvicorn, pytest, httpx (TestClient), ruff, ty.
**Spec:** День 1 `fastapi_churn_day01` из сообщения пользователя от 2026-12-08.

## Global Constraints

- `fastapi` и `uvicorn[standard]` уже объявлены в `pyproject.toml`; версии фиксирует `uv.lock`.
- Точка входа запускается ровно как в задании: `uvicorn main:app --reload` из корня проекта.
- Ответ `GET /` — словарь ровно `{"message": "ml churn service is running"}`.
- Данные, `hw2` и подготовленная структура проекта не меняются.
- Никакой логики ML, моделей и дополнительных эндпоинтов в Day 1 нет.

## Requirements → Proof

| Требование | Доказательство |
| --- | --- |
| fastapi и uvicorn установлены | `uv sync` без ошибок; `uv run python -c "import fastapi, uvicorn"` печатает версии |
| Создан `main.py` с `app = FastAPI()` | тест импортирует `main.app` и проверяет, что это `FastAPI` |
| `GET /` возвращает нужный словарь | `TestClient` проверяет `200` и точный JSON |
| Приложение запускается под uvicorn | демо: `uv run uvicorn main:app --reload`, `curl /`, ответ `200` и нужный JSON |
| Проект остаётся зелёным | `pytest`, `ruff check`, `ruff format --check`, `ty check` |

## Review Focus

- Импорт `main` из тестов при src-layout — нужен `pythonpath = ["."]` в pytest.
- Точное совпадение тела ответа, без лишних полей и другого регистра.
- Поведение при завершающем слэше и неверном методе — контракт только `GET /`.
- Демо не должно оставлять процесс uvicorn или занятый порт после проверки.
- `--reload` в демо не должен маскировать ошибку импорта: проверяем реальный HTTP-ответ.

## Tasks

### Task 1: FastAPI app and root endpoint

**Files:** create `main.py`, create `tests/test_day01.py`, modify `pyproject.toml`.
**Interfaces:** produces `main.app: FastAPI`; `GET / -> dict[str, str]`.

- [ ] add `pythonpath = ["."]` to `[tool.pytest.ini_options]`
- [ ] write `tests/test_day01.py`: `app` is `FastAPI`, `GET /` → `200` и `{"message": "ml churn service is running"}`
- [ ] run the test and confirm it fails because `main` does not exist
- [ ] implement minimal `main.py`
- [ ] run targeted test, then full suite
- [ ] run `ruff check`, `ruff format --check`, `ty check`
- [ ] commit

### Task 2: Run proof and docs

**Files:** modify `README.md`, `AGENTS.md`, `LEARNINGS.md`.
**Interfaces:** consumes the run command from Task 1; no code signatures.

- [ ] start `uv run uvicorn main:app --reload` on a free port
- [ ] `curl` `GET /`, confirm status and exact JSON, stop the server
- [ ] document the run command in `README.md` and `AGENTS.md`
- [ ] append `# Day 1 — FastAPI basics` to `LEARNINGS.md`
- [ ] run the full verification again
- [ ] commit

## Definition of Done

- [ ] Все строки таблицы требований доказаны.
- [ ] Тест был замечен падающим до реализации.
- [ ] Полный набор проверок зелёный.
- [ ] Демо на реальном `uvicorn` показывает нужный ответ.
- [ ] Два отдельных коммита: код и документы.
