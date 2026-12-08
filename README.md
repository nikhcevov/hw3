# hw3 — ML FastAPI: churn prediction

Учебный сервис на Python и FastAPI для предсказания оттока клиентов (churn).

Целевая переменная `churn`: `1` — клиент ушёл, `0` — остался. Модель обучается
на табличном датасете [`data/churn_dataset.csv`](data/churn_dataset.csv).

## Стек

- Python 3.13, управление зависимостями — [uv](https://docs.astral.sh/uv/)
- FastAPI + Uvicorn
- pandas, NumPy, scikit-learn, joblib
- pytest, httpx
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
src/hw3/                 # исходный код пакета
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

## План работ

Пока репозиторий только подготовлен: структура, зависимости, датасет и
инструменты проверки. Реализация сервиса будет идти по [`METHODOLOGY.md`](METHODOLOGY.md):
требования → план → согласование → TDD по задачам → демо → проверки → итоги.
