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

