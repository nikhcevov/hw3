# Agent instructions

## New day or new assignment

Before writing production code for a new day, read and follow
[`METHODOLOGY.md`](METHODOLOGY.md):

1. Extract the requirements into a table with a proof for each row.
2. Write a plan to `docs/superpowers/plans/YYYY-MM-DD-<name>.md`.
3. Wait for approval of the plan before coding.
4. Implement one task at a time with TDD: failing test -> minimal code ->
   targeted tests -> full suite -> commit.
5. Run the demo on real input.
6. Append a `# Day N — <topic>` section to `LEARNINGS.md`.

Do not skip the plan or the tests. Do not start a later task before the
current one is committed.

## Project facts

- Assignment: ML FastAPI service predicting customer churn (`fastapi_churn_overall`).
- Python 3.13; dependencies and commands via `uv`.
- Package lives in `src/hw3/`; tests in `tests/`.
- Training dataset: `data/churn_dataset.csv` (2000 rows, 10 columns).
- Model artifact: `models/churn_model.joblib` (gitignored); loaded at startup.
- Service: `uv run uvicorn main:app --reload`; `GET /` returns a status message,
  `POST /predict` predicts churn for one client or a batch (503 without a model),
  `GET /dataset/preview?n=5` and `GET /dataset/info` read
  `data/churn_dataset.csv`, `GET /dataset/split-info` reports the stratified
  80/20 split, `POST /model/train` fits and saves the baseline pipeline,
  `GET /model/status` reports its state and metrics; Swagger UI at `/docs`.
- Full test suite: `uv run pytest -q`.
- Lint: `uv run ruff check .`; format: `uv run ruff format .`.
- Types: `uv run ty check`.
- Plans live in `docs/superpowers/plans/`; learnings in `LEARNINGS.md`.
- Keep earlier days working when adding a new one.
- Commit each task separately and never mix unrelated changes.
