# hw3 — ML FastAPI: churn prediction

Учебный сервис на Python и FastAPI для предсказания оттока клиентов (churn).

Целевая переменная `churn`: `1` — клиент ушёл, `0` — остался. Модель обучается
на табличном датасете [`data/churn_dataset.csv`](data/churn_dataset.csv).

## Стек

- Python 3.13, управление зависимостями — [uv](https://docs.astral.sh/uv/)
- FastAPI + Uvicorn
- pandas, NumPy, scikit-learn, joblib
- pytest, httpx2
- [ruff](https://docs.astral.sh/ruff/) — линтер и форматтер
- [ty](https://github.com/astral-sh/ty) — type checker

## Подготовка окружения

```bash
uv sync
```

## Запуск

```bash
uv run uvicorn main:app --reload
```

Сервис слушает `http://127.0.0.1:8000`. Проверка:

```bash
curl http://127.0.0.1:8000/
# {"message":"ml churn service is running"}
```

### Эндпоинты

| Метод | Путь | Назначение |
| --- | --- | --- |
| `GET` | `/` | проверка, что сервис запущен |
| `POST` | `/predict` | один клиент или батч → класс `churn` и вероятности |
| `GET` | `/dataset/preview?n=5` | первые `n` строк датасета как `DatasetRowChurn[]` |
| `GET` | `/dataset/info` | строки, столбцы, признаки и распределение `churn` |
| `GET` | `/dataset/split-info` | размеры train/test и распределение `churn` в каждом |
| `POST` | `/model/train` | обучает baseline-модель, сохраняет её и возвращает accuracy/F1 |
| `GET` | `/model/status` | обучена ли модель, время обучения и метрики |

Интерактивная документация — `http://127.0.0.1:8000/docs`, OpenAPI — `/openapi.json`.

```bash
curl -X POST http://127.0.0.1:8000/predict \
  -H 'Content-Type: application/json' \
  -d '{"monthly_fee":19.99,"usage_hours":21.48,"support_requests":2,"account_age_months":1,"failed_payments":0,"region":"america","device_type":"mobile","payment_method":"card","autopay_enabled":1}'
# {"churn":0,"probabilities":{"0":0.536,"1":0.464}}

curl 'http://127.0.0.1:8000/dataset/preview?n=3'
curl http://127.0.0.1:8000/dataset/info
# {"rows":2000,"columns":10,...,"churn_distribution":{"0":1597,"1":403}}
curl http://127.0.0.1:8000/dataset/split-info
# {"train":{"rows":1600,...,"1":322},"test":{"rows":400,...,"1":81}}
curl -X POST http://127.0.0.1:8000/model/train
# {"accuracy":0.59,"f1":0.3543307086614173}
curl http://127.0.0.1:8000/model/status
# {"trained":true,"trained_at":"...","metrics":{"accuracy":0.59,"f1":0.354...}}
```

### Подготовка данных

`src/hw3/preprocessing.py` выделяет X/y, делит данные 80/20 со `stratify=y`
(`random_state=42`) и заполняет пропуски статистиками train-части: медианой для
числовых колонок и модой для категориальных. Строки без `churn` отбрасываются.

- Числовые признаки: `monthly_fee`, `usage_hours`, `support_requests`,
  `account_age_months`, `failed_payments`, `autopay_enabled`.
- Категориальные признаки: `region`, `device_type`, `payment_method`.
- Целевой признак: `churn`.
- `autopay_enabled` — числовой бинарный признак (`0`/`1`).

### Модель

`src/hw3/training.py` собирает единый `Pipeline`:

- числовые признаки: `SimpleImputer(median)` → `StandardScaler`;
- категориальные признаки: `SimpleImputer(most_frequent)` →
  `OneHotEncoder(handle_unknown="ignore")`;
- классификатор: `LogisticRegression(class_weight="balanced", random_state=42)`.

`POST /model/train` обучает pipeline на train-части и считает `accuracy` и `f1`
для класса `churn=1` на test. Baseline: accuracy ≈ `0.59`, F1 ≈ `0.35`.
Accuracy ниже доли класса `0` (≈ `0.80`), потому что balanced-модель учится
находить отток; для несбалансированных данных accuracy сама по себе обманчива.

### Сохранение модели

После успешного обучения `POST /model/train` сохраняет артефакт в
`models/churn_model.joblib` (каталог в `.gitignore`). Внутри — pipeline, метрики
и время обучения в UTC.

При старте приложение через lifespan загружает артефакт в модульный реестр.
Отсутствующий, битый или чужой файл не роняет сервис: в лог пишется warning,
а модель считается незагруженной. `GET /model/status` показывает состояние,
время последнего обучения и метрики, сохранённые вместе с моделью.

### Предсказание

`POST /predict` принимает один `FeatureVectorChurn` или список. Ответ повторяет
форму входа: объект → объект, массив → массив. Для каждого клиента возвращаются
класс `churn` и вероятности `{"0": ..., "1": ...}`. Батч сохраняет порядок.

Если модель ещё не обучена или не загружена, эндпоинт возвращает `503` с
подсказкой вызвать `POST /model/train`.

Проверка на разных профилях:

| Профиль | `churn` | P(0) | P(1) |
| --- | --- | --- | --- |
| лояльный: давно, много usage, autopay | 0 | 0.862 | 0.138 |
| средний: 1 месяц, 2 обращения | 0 | 0.536 | 0.464 |
| рискованный: 2 месяца, 8 обращений, 3 failed payments | 1 | 0.061 | 0.939 |
| без autopay: 6 месяцев, 4 обращения, 2 failed payments | 1 | 0.088 | 0.912 |

Вероятности — выход модели с `class_weight="balanced"`, а не откалиброванная
частота оттока.

Примеры запроса и ответа также видны в Swagger UI на `/docs`.

## Проверки

```bash
uv run pytest -q       # тесты
uv run ruff check .    # линтер
uv run ruff format --check .
uv run ty check        # проверка типов
```

## Структура

```text
main.py                  # точка входа FastAPI (uvicorn main:app)
data/churn_dataset.csv   # тренировочный датасет (2000 строк)
src/hw3/                 # пакет: схемы, датасет, pipeline, prediction, model store
tests/                   # тесты
docs/superpowers/plans/  # планы реализации по METHODOLOGY.md
METHODOLOGY.md           # процесс: требования -> план -> TDD -> демо
```

## Признаки датасета

| Признак | Описание |
| --- | --- |
| `monthly_fee` | ежемесячная стоимость тарифа |
| `usage_hours` | часы использования сервиса за последний месяц |
| `support_requests` | количество обращений в техподдержку |
| `account_age_months` | возраст аккаунта в месяцах |
| `failed_payments` | количество неудачных платежей |
| `region` | регион: `europe`, `asia`, `america`, `africa` |
| `device_type` | устройство: `mobile`, `desktop`, `tablet` |
| `payment_method` | оплата: `card`, `paypal`, `crypto` |
| `autopay_enabled` | автосписание: `0` или `1` |
| `churn` | целевой признак: `1` — ушёл, `0` — остался |

## Статус

- Day 1: приложение FastAPI и `GET /`.
- Day 2: Pydantic-модели признаков и временный `POST /predict`.
- Day 3: загрузка CSV в `DatasetRowChurn`, `GET /dataset/preview` и `/dataset/info`.
- Day 4: pandas-preprocessing, импутация по train и стратифицированный split 80/20.
- Day 5: LogisticRegression pipeline (scaling + one-hot) и `POST /model/train`.
- Day 6: joblib-сохранение модели, загрузка при старте и `GET /model/status`.
- Day 7: реальные предсказания churn для одного клиента и батча.

Дальше — по [`METHODOLOGY.md`](METHODOLOGY.md): требования → план → согласование →
TDD по задачам → демо → проверки → итоги.
