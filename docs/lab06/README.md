# Склад автозапчастин — лабораторна робота № 6

[![Python CI](https://github.com/yevhenbondarenko09/kzp-python-bondarenko/actions/workflows/ci.yml/badge.svg)](https://github.com/yevhenbondarenko09/kzp-python-bondarenko/actions/workflows/ci.yml)

Бондаренко Євген Віталійович, КІ-304. Варіант 4, рівень 2.

Python-пакет читає CSV складу, відбирає дефіцитні позиції (`quantity < threshold`), рахує вартість запасу за виробниками та формує текстовий звіт. Типовий поріг становить `5.0`. Python-роботи зберігаються в репозиторії kzp-python-bondarenko.

## Встановлення та запуск

Потрібен Python >= 3.11. Локально перевірено Windows і Python 3.14.2. Готовий пакет працює лише зі стандартною бібліотекою; pytest, ruff і build потрібні для розробки.

У Windows запустіть `development_shell.bat` подвійним клацанням або з PowerShell:

```powershell
.\development_shell.bat
```

Скрипт переходить у каталог проєкту, перевіряє Python >= 3.11, створює `.venv`, якщо його немає, установлює `.[dev]` та відкриває CMD з активованим середовищем. Потрібні Python у PATH і доступ до індексу пакетів. Повторний запуск використовує наявне середовище; помилка підготовки повертає код 1. У відкритому CMD:

```bat
kzp-lab06 data\lab06.csv out\lab06-summary.txt
python -m pytest
exit
```

PowerShell, із кореня репозиторію, без активації середовища:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m kzp_lab06.cli --version
.\.venv\Scripts\python.exe -m kzp_lab06.cli data/lab06.csv out/lab06-summary.txt
.\.venv\Scripts\kzp-lab06.exe data/lab06.csv out/no-deficit.txt --threshold 0
Get-Content -Encoding UTF8 out/lab06-summary.txt
```

Прямий виклик інтерпретатора не потребує зміни PowerShell Execution Policy. За бажанням середовище можна активувати через `.\.venv\Scripts\Activate.ps1`.

macOS / Ubuntu:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
.venv/bin/python -m kzp_lab06.cli --version
.venv/bin/kzp-lab06 data/lab06.csv out/lab06-summary.txt
```

CLI повертає `0` після успіху й `2` при помилці CSV, читання, запису, шляхів або параметрів. Повідомлення про помилку надходить у stderr у UTF-8. Вхід і вихід мають бути різними файлами, зокрема після розкриття символічних і жорстких посилань. Каталог звіту створюється автоматично; наявний вихідний звіт перезаписується.

## Формат CSV і результат

UTF-8 без BOM, роздільник — кома. Заголовок містить рівно п'ять унікальних полів; порядок колонок може змінюватися:

```csv
article,name,quantity,price,manufacturer
A," Фільтр, масляний ",4,100.00, Bosch
B,Колодки передні,5,300.25,Brembo
C,"Свічка ""Іскра""",0,0.00,Denso
D,Лампа фари,2,50.50,Osram
E,Ремінь,6,200.00,Bosch
F,Фільтр повітряний,1,150.00,Bosch
```

`article`, `name`, `manufacturer` очищуються від крайових пробілів і мають бути непорожніми. `quantity` перетворюється на невід'ємне ціле, `price` — на невід'ємне скінченне число з десятковою крапкою. Коми, лапки й багаторядкові поля читає `csv.DictReader`. Порожній файл або лише правильний заголовок означає порожній список; неправильний заголовок і відсутня клітинка є помилкою. Дублікати записів зберігаються та враховуються в сумах, множина виробників усуває лише повтори назв.

Для [data/lab06.csv](../../data/lab06.csv): 6 записів, 4 дефіцитні позиції, 4 виробників і загальна вартість **3352.25 грн**. `quantity=5` не потрапляє до дефіцитних за порога 5; за порога 0 відбір порожній, а вартість усього запасу незмінна. Повний текст звіту — в [REPORT.md](REPORT.md).

## Модулі та перевірки

| Файл | Відповідальність |
| --- | --- |
| `src/kzp_lab06/loader.py` | DictReader, заголовок, типізація й валідація |
| `src/kzp_lab06/analysis.py` | Відбір, множина, агрегати, `*args` і `**kwargs` |
| `src/kzp_lab06/reporting.py` | Сортування, форматування та запис через `with` |
| `src/kzp_lab06/errors.py` | DataError зі збереженням першопричини |
| `src/kzp_lab06/cli.py` | Шляхи, поріг, `--version`, коди завершення |
| `tests/` | Коректні, порожні, граничні й пошкоджені дані, CLI та файли |
| `.github/workflows/ci.yml` | Автоматичні перевірки pytest, ruff і wheel на трьох ОС |

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m build --wheel
python -m venv .venv-wheel
.\.venv-wheel\Scripts\python.exe -m pip install --no-deps dist/kzp_autoparts-6.0.0-py3-none-any.whl
.\.venv-wheel\Scripts\python.exe -m kzp_lab06.cli --version
.\.venv-wheel\Scripts\kzp-lab06.exe data/lab06.csv out/wheel-summary.txt
```

На Unix використовуйте `.venv/bin/python`, `.venv-wheel/bin/python` і `.venv-wheel/bin/kzp-lab06`. Версія `6.0.0` задана в `pyproject.toml`, CLI читає встановлені метадані. Wheel містить тільки `kzp_lab06` і метадані.

Перевірки запускаються локально командами вище та автоматично в [GitHub Actions](../../.github/workflows/ci.yml) після push і pull request. Матриця містить Windows, macOS та Ubuntu з Python 3.11 і 3.14. Кожен job перевіряє код і тести, збирає wheel та запускає встановлений пакет в окремому середовищі.

Ruff перевіряє пакет і тести. `.venv*`, `build`, `dist`, `*.egg-info` і кеші ігноруються Git. Результати тестування, опис реалізації та використання ШІ наведено в [REPORT.md](REPORT.md).
