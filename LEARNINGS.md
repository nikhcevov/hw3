# Learnings

Notes written after each task or assignment day, following
[`METHODOLOGY.md`](METHODOLOGY.md). Each entry records concepts, failure modes
and measured results — not a changelog.

# Day 1 — FastAPI basics

## The app object is the contract

- `app = FastAPI()` is the ASGI callable uvicorn imports; the module path
  (`main:app`) is the real interface, not the filename.
- A sync endpoint returning `dict[str, str]` is serialized to JSON by FastAPI.
  No manual `JSONResponse` is needed for this contract.

## TestClient is the fast feedback loop

- `TestClient(app)` calls the ASGI app in-process; a test proves status and body
  before starting a server.
- Exact-body assertion (`== {...}`) catches accidental extra fields and casing.
- A real `uvicorn main:app --reload` run afterwards is still required: it proves
  the import path and startup command the user will actually use.

## Tooling notes

- Starlette's TestClient now prefers `httpx2`; with plain `httpx` it emits a
  deprecation warning. The dev dependency was switched to `httpx2`.
- `pythonpath = ["."]` in pytest settings makes the root `main.py` importable
  with the src layout.
- Verification: 4 tests green, ruff and ty clean; the live demo returned HTTP
  200 and `{"message":"ml churn service is running"}`.

## Next

- Add dataset loading and more endpoints only when the next day's spec asks for
  them.

# Day 2 — Pydantic churn models

## Inheritance expresses the dataset contract

- `DatasetRowChurn(FeatureVectorChurn)` adds only `churn`; `model_fields` shows
  all ten fields without duplication.
- `FeatureVectorChurn.model_fields` is the authoritative field list; tests compare
  field names and dumped values, not merely "the model constructs".
- Pydantic coerces compatible values by default. The spec only asked for types,
  so Day 2 does not add enums or range constraints.

## FastAPI derives docs from annotations

- `def predict(payload: FeatureVectorChurn) -> FeatureVectorChurn` is enough:
  FastAPI builds both the request body and the 200 response schema from the same
  model.
- `/openapi.json` links both to `#/components/schemas/FeatureVectorChurn`; `/docs`
  renders the form and "Try it out" from it.
- Invalid or incomplete JSON is rejected by FastAPI with `422` before the handler.

## Type-checking tests

- Spreading an untyped `dict` (`Model(**DATA)`) makes ty treat every value as a
  union and report invalid arguments. `Model.model_validate(DATA)` keeps the test
  behavior while accepting `Any`.
- Verification: 15 tests green, ruff and ty clean; live checks returned `200` for
  `/`, `/predict` and `/docs`, and echoed the exact feature vector.

## Next

- Replace the echo with real preprocessing and model calls only when the next
  spec asks for it.

