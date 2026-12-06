# Склад автозапчастин — Python ЛР6–7

[![Python CI](https://github.com/yevhenbondarenko09/kzp-python-bondarenko/actions/workflows/ci.yml/badge.svg)](https://github.com/yevhenbondarenko09/kzp-python-bondarenko/actions/workflows/ci.yml)

Бондаренко Євген Віталійович, КІ-304. Варіант 4, рівень 2.

ЛР7 продовжує ЛР6 у тому самому репозиторії та гілці `python/lab07`: CSV перетворюється на об'єкти `Part`, `OriginalPart`, `ReplacementPart`; аналіз працює через `StockItem` Protocol, а підсумок зберігається у frozen dataclass. Пакет ЛР6 і його CLI залишаються доступними.

## Запуск

Python >=3.11. Локальна перевірка: Windows, Python 3.14.2. Пакети застосунку використовують лише стандартну бібліотеку; dev-залежності описані в pyproject.toml.

У Windows:

```powershell
.\development_shell.bat
```

Скрипт створює/використовує `.venv`, установлює `.[dev]` і відкриває активований CMD. Потрібні Python у PATH та доступ до індексу пакетів. У цьому CMD:

```bat
kzp-lab07 --version
kzp-lab07 data\lab07.csv out\lab07-summary.txt
kzp-lab07 data\lab06.csv out\compatible.txt
kzp-lab06 data\lab06.csv out\lab06-summary.txt
python -m pytest
exit
```

PowerShell без активації:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m kzp_lab07.cli data/lab07.csv out/lab07-summary.txt
Get-Content -Encoding UTF8 out/lab07-summary.txt
```

macOS / Ubuntu:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
.venv/bin/python -m kzp_lab07.cli data/lab07.csv out/lab07-summary.txt
```

CLI приймає вхідний CSV, вихідний звіт, `--threshold` (типово 5.0), `--version`. Код 0 означає успіх, 2 — очікувану помилку. Пошкоджений CSV не затирає попередній звіт; вхід і вихід, включно з hardlink/symlink, мають бути різними файлами. Наявний вихідний файл перезаписується; запис не атомарний при збої диска.

## Дані та підтипи

Формат CSV з ЛР6 незмінний: UTF-8 без BOM, кома, поля `article,name,quantity,price,manufacturer`. Спільний reader перевіряє заголовок, типи, відсутні значення, лапки, від'ємні й нескінченні числа та повідомляє номер фізичного рядка і першопричину. Нуль байтів або правильний заголовок без записів означають порожній набір.

`data/lab06.csv` зберігає 6 контрольних записів. `data/lab07.csv` містить ті самі 6 записів і повний повтор A: усього 7 записів, обидва підтипи, числову межу quantity=5 та нульові значення. Помилкові CSV й порожній вхід створюються тестами в tmp_path.

Loader використовує навчальне правило вибору підтипу: нормалізований manufacturer `Bosch` → OriginalPart, решта → ReplacementPart. Класифікація виконується під час завантаження зі збереженням п'яти початкових колонок CSV.

| Значення | Формула / призначення |
| --- | --- |
| `nominal_value` | quantity * price, як у ЛР6 |
| OriginalPart.stock_value() | nominal_value * 1.0 |
| ReplacementPart.stock_value() | nominal_value * 0.8 |
| ReportSummary.total_value | Сума номінальних вартостей для сумісного звіту |
| ReportSummary.adjusted_total_value | Поліморфна сума stock_value(), доступна через Python API |

Для сумісності з ЛР6 текстовий звіт містить номінальну вартість `quantity * price`. Оцінка за коефіцієнтами підтипів доступна через `adjusted_total_value` у Python API. Попередній формат, включно із заголовком `звіт ЛР6`, збережено.

| Набір | Дефіцитних позицій | Номінальна вартість | Оцінка підтипів |
| --- | --- | --- | --- |
| lab06.csv | 4 | 3352.25 | 3031.80 |
| lab07.csv | 5 | 3752.25 | 3431.80 |

Приклад API:

```python
from pathlib import Path
from kzp_lab07.loader import load_records
from kzp_lab07.analysis import make_summary

parts = load_records(Path("data/lab07.csv"))
summary = make_summary(parts)
assert summary.total_value == 3752.25
assert round(summary.adjusted_total_value, 2) == 3431.80
parts[0].quantity = 10  # setter перевіряє інваріант
assert summary.low_stock[0].quantity == 4  # підсумок є знімком
```

## Структура

| Модуль | Відповідальність |
| --- | --- |
| kzp_lab07/models.py | Part, властивості, спеціальні методи, підтипи, Protocol, frozen dataclasses |
| kzp_lab07/loader.py | Перевірений CSV → конкретні об'єкти |
| kzp_lab07/analysis.py | Відбір і суми через спільний контракт; без перевірок конкретних підтипів |
| kzp_lab07/reporting.py | Формування звіту з незмінного підсумку у форматі ЛР6 |
| kzp_lab07/errors.py | Спільний DataError із ЛР6 |
| kzp_lab07/cli.py | Аргументи, шляхи, версія і коди завершення |
| kzp_lab06/ | Словникова реалізація ЛР6 та спільні функції читання й запису |
| tests/test_lab07.py | Властивості, рівність, підтипи, протокол, підсумок, CSV, сумісність і CLI |

Part дозволяє змінювати quantity/price тільки через setter; текстові поля доступні для читання. Рівність враховує конкретний підтип і всі п'ять полів; змінні сутності не хешуються. Сортування звіту виконується через key. ReportSummary містить тільки числа, frozenset і tuple, включно з frozen PartSnapshot, тому зміни сутностей не змінюють уже обчислений звіт.

## Перевірки й wheel

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m build --wheel
python -m venv .venv-lab07-wheel
.\.venv-lab07-wheel\Scripts\python.exe -m pip install --no-deps dist/kzp_autoparts-7.0.0-py3-none-any.whl
.\.venv-lab07-wheel\Scripts\python.exe -I -m kzp_lab07.cli --version
.\.venv-lab07-wheel\Scripts\kzp-lab07.exe data/lab07.csv out/wheel-lab07.txt
```

Локальні результати: 107 passed, 1 skipped (створення symlink потребує дозволу Windows). Перевірки Ruff і форматування пройшли успішно. Wheel 7.0.0 установлено в чисте середовище без dev-залежностей; перевірено запуск обох CLI та збіг звітів.

Реалізацію та перевірку вимог рівня 2 наведено в [розділі 7 звіту](REPORT.md#7-тестування): спеціальні методи й Protocol, loader з контекстом помилок, setter-и, frozen dataclass, CLI, pytest, Ruff та встановлення wheel в окреме середовище.
