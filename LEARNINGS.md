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

# Day 3 — Dataset loading and preview

## CSV is a boundary, so validate at the boundary

- `csv.DictReader` yields strings; `DatasetRowChurn.model_validate(row)` turns
  them into `float`/`int` and rejects malformed rows with `ValidationError`.
- A stored `list[DatasetRowChurn]` is enough for 2000 rows and keeps types visible
  to FastAPI. A DataFrame would be useful for vectorized preprocessing later.
- The default path comes from `Path(__file__).resolve().parents[2]`, so `uvicorn`
  and pytest resolve `data/churn_dataset.csv` regardless of the working directory.

## JSON forces string dictionary keys

- `churn` is `0`/`1`, but JSON object keys must be strings, so the response uses
  `{"0": 1597, "1": 403}`.
- Keeping both classes in the dictionary (even a zero count) makes the contract
  stable for clients and future model metrics.

## Serving from real data

- `GET /dataset/preview?n=3` returns models, so OpenAPI documents an array of
  `DatasetRowChurn` without extra response classes.
- `n` is validated by FastAPI (`ge=1`): zero and negative values return `422`
  before the handler runs.

## Demo process management

- `uvicorn --reload` logs "Uvicorn running" before the child app finishes startup;
  a curl fired on that line can still get connection errors. Wait for an actual
  `200`, not for the banner.
- A previous demo's reloader can survive if only the wrapper PID is killed, and
  then quietly serve later requests. Free the port before the run and kill the
  whole process group after it.
- Verification: 28 tests green, ruff and ty clean; live preview returned 3 typed
  rows, info returned 2000 rows / 10 columns / 1597 and 403, `/docs` returned 200.

## Next

- Move from preview-only data access to train/test preparation when the next
  spec asks for it.

# Day 4 — Preprocessing and train/test split

## Two representations, two jobs

- `load_dataset()` → `list[DatasetRowChurn]` is the API boundary: validation and
  OpenAPI schemas come from the model.
- `load_dataframe()` → `pandas.DataFrame` is the ML boundary: dtypes, NaN-aware
  operations and scikit-learn interoperability.
- Keeping both is deliberate. Converting models to a DataFrame for every split
  would add work without changing the result.

## Missing values without leakage

- Features are imputed with train-only statistics: median for numeric columns,
  mode for categorical ones; test gets the same fill values.
- Fitting imputation on the full frame before splitting would leak test
  distribution into training.
- Rows with a missing `churn` are dropped, not imputed: a synthetic label teaches
  the model noise.
- The dataset has no missing values, so tests inject `NaN` to keep the path
  exercised.

## Stratification

- `train_test_split(..., test_size=0.2, random_state=42, stratify=y)` gives
  1600 train and 400 test rows.
- Full churn share is 20.15%; train is 20.125%, test is 20.25%.
- Class counts are 1278/322 in train and 319/81 in test; without stratification
  the smaller class can drift between splits.

## Feature taxonomy

- Numeric: `monthly_fee`, `usage_hours`, `support_requests`,
  `account_age_months`, `failed_payments`, `autopay_enabled`.
- Categorical: `region`, `device_type`, `payment_method`.
- `autopay_enabled` is a 0/1 numeric flag, so it needs no categorical encoding
  at this stage.

## Verification

- 40 tests green, ruff and ty clean.
- Live `/dataset/split-info` returned 1600/400 with the distributions above,
  and `/docs` returned `200`.

# Day 5 — Baseline churn model

## Pipeline is the unit of deployment

- `Pipeline(ColumnTransformer(...), LogisticRegression(...))` fits preprocessing
  and model together; Day 6 can save and load one object.
- Numeric: median imputer → `StandardScaler`. Categorical: most-frequent imputer
  → `OneHotEncoder(handle_unknown="ignore")`.
- `handle_unknown="ignore"` means a new `region`/`device_type`/`payment_method`
  value cannot crash prediction.

## Accuracy lies on imbalanced data

- `churn=1` is 20.15% of the data; predicting `0` for everyone already gives
  about 79.75% accuracy on the test set.
- Default `LogisticRegression`: accuracy 78.75%, F1 4.49% — it found only 2 of
  81 churners.
- With `class_weight="balanced"`: accuracy 59.0%, F1 35.4%; confusion matrix
  `[[191, 128], [36, 45]]`.
- The balanced model is more useful for churn, but its accuracy looks worse.
  Positive-class F1 and the confusion matrix matter more than accuracy alone.

## Fit boundaries

- All preprocessing is fitted inside the pipeline on `X_train` only; evaluation
  uses the deterministic Day 4 test split.
- `prepare_data` runs in both train and evaluate; `random_state=42` makes the
  split identical. A future API could pass one split object to both.
- F1 is explicitly `pos_label=1`; macro-F1 would quietly mix in the majority
  class and hide the churn performance.

## API errors

- Missing CSV → `404 "Dataset not found"`; empty DataFrame → `400 "Dataset is empty"`.
- A `ValueError` from sklearn (for example, a single-class dataset) is converted
  to `400` at the API boundary instead of leaking a traceback.

## Verification

- 50 tests green, ruff and ty clean.
- Two live `POST /model/train` calls returned identical
  `{"accuracy":0.59,"f1":0.3543307086614173}`; `/docs` returned `200`.

# Day 6 — Model persistence

## Save the artifact, not just the estimator

- A joblib pipeline alone would lose the metrics and training time on restart.
  `ModelArtifact` bundles the pipeline, `ModelMetrics` and a UTC `trained_at`.
- The artifact lives at `models/churn_model.joblib` and is gitignored; it is
  runtime state, not source code.
- `load_churn_model` checks `isinstance(artifact, ModelArtifact)`, so a wrong or
  stale pickle fails loudly instead of producing a confusing attribute error.
- joblib/pickle can execute arbitrary code: only load trusted local artifacts.

## Startup lifecycle

- A small module registry holds the current artifact; FastAPI lifespan loads the
  saved file when the process starts.
- A missing file is normal. A corrupt or foreign file logs a warning and leaves
  the registry empty, so the service still starts and reports `trained=false`.
- `TestClient` must be used as a context manager (`with TestClient(app)`) to run
  lifespan. A module-level client sends requests without running startup, which
  would let a startup test pass or fail for the wrong reason.

## New side effects break old tests

- Adding persistence to `POST /model/train` made the existing Day 5 API tests
  write `models/churn_model.joblib` into the real repository during test runs.
- Fixed with an autouse fixture that redirects `DEFAULT_MODEL_PATH` to `tmp_path`
  and resets the registry. Any new filesystem side effect in an endpoint needs
  isolation in every older test that calls that endpoint.

## Restart proof

- First process: status `trained=false`, train → `trained=true`, artifact 5437 B.
- After stopping the reloader and starting a new uvicorn process, status was
  byte-identical: same `trained_at` (`2026-12-11T13:31:03.419275Z`) and metrics.
- 65 tests green, ruff and ty clean; `/docs` returned `200`.

# Day 7 — Churn prediction endpoint

## Response shape follows the request

- One JSON object returns one `PredictionResponseChurn`; a JSON array returns an
  array in the same order. `isinstance(payload, list)` decides the branch.
- An empty batch returns `[]` without calling sklearn, which would otherwise
  reject a zero-row frame.
- The union of `FeatureVectorChurn | list[FeatureVectorChurn]` gives OpenAPI an
  `anyOf` body and keeps single/batch validation in Pydantic.

## Probabilities come from `predict_proba`, not guesses

- `predict` gives the class; `predict_proba` gives one column per class.
- The column order follows `pipeline.classes_`, so keys are built by zipping
  `classes_` with the probability row. Assuming `[0, 1]` happens to work here but
  is fragile.
- A DataFrame from `FeatureVectorChurn.model_dump()` has the same 9 columns and
  order as training, so the `ColumnTransformer` selects the right features.
- Probabilities sum to 1 but are not calibrated: `class_weight="balanced"` shifts
  them, so they are scores rather than real churn frequencies.

## Model availability is API state

- No artifact in the registry → `503 "Model is not trained. Call POST
  /model/train first."` This is a server-state error, not a validation error.
- Malformed payloads still get `422` before the handler runs.
- `/predict` never retrains; it only uses the loaded pipeline.

## Docs examples are part of the contract

- `Body(openapi_examples=...)` adds single and batch request examples;
  `responses={200: ..., 503: ...}` adds response examples and the error.
- Tests inspect `/openapi.json` for the example keys, so a FastAPI upgrade that
  drops them will be noticed.
- The old echo contract lived in Day 2–6 tests. Those assertions had to be
  removed or rewritten when the endpoint changed; keeping them would have tested
  a feature that no longer exists.

## Observed client behaviour

- Loyal client: `churn=0`, P(1)=0.138.
- Average client: `churn=0`, P(1)=0.464 — close to the decision boundary.
- Risky client: `churn=1`, P(1)=0.939.
- No-autopay client: `churn=1`, P(1)=0.912.
- The balanced model separates the obvious profiles, but the middle case shows
  that a class label alone hides uncertainty; probabilities are useful.

## Verification

- 77 tests green, ruff and ty clean.
- Live single and batch predictions matched direct pipeline output, `/docs`
  showed request/response examples and documented `503`; port 8000 was freed.

