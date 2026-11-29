"""Повний звіт, стабільний порядок і файлові помилки."""

import pytest

from kzp_lab06.analysis import make_summary
from kzp_lab06.errors import DataError
from kzp_lab06.reporting import format_report, write_report

EXPECTED = """Склад автозапчастин — звіт ЛР6
Записів: 6
Поріг дефіциту: quantity < 5
Дефіцитних позицій: 4
  A — Фільтр, масляний; кількість: 4; ціна: 100.00 грн; виробник: Bosch
  C — Свічка "Іскра"; кількість: 0; ціна: 0.00 грн; виробник: Denso
  D — Лампа фари; кількість: 2; ціна: 50.50 грн; виробник: Osram
  F — Фільтр повітряний; кількість: 1; ціна: 150.00 грн; виробник: Bosch
Виробники (4): Bosch, Brembo, Denso, Osram
Вартість запасу за виробниками:
  Bosch: 1750.00 грн
  Brembo: 1501.25 грн
  Denso: 0.00 грн
  Osram: 101.00 грн
Загальна вартість запасу: 3352.25 грн
Одиниць у дефіцитних позиціях: 7.00
"""


def test_full_report_and_reversed_input(records):
    for rows in (records, list(reversed(records))):
        assert (
            format_report(make_summary(rows, "quantity", quantity="Одиниць у дефіцитних позиціях"))
            == EXPECTED
        )


def test_empty_report_and_empty_selection(records):
    assert format_report(make_summary([])) == (
        "Склад автозапчастин — звіт ЛР6\nЗаписів: 0\n"
        "Поріг дефіциту: quantity < 5\nДефіцитних позицій: 0\n  Немає\n"
        "Виробники (0): немає\nВартість запасу за виробниками:\n  Немає\n"
        "Загальна вартість запасу: 0.00 грн\n"
    )
    result = format_report(make_summary(records, threshold=0))
    assert "Дефіцитних позицій: 0\n  Немає\n" in result
    assert "Загальна вартість запасу: 3352.25 грн" in result


def test_write_creates_directory_and_utf8_lf(tmp_path):
    output = tmp_path / "звіти" / "summary.txt"
    write_report(output, EXPECTED)
    assert output.read_bytes() == EXPECTED.encode("utf-8")


def test_write_failure_preserves_cause(tmp_path):
    with pytest.raises(DataError, match="записати звіт") as caught:
        write_report(tmp_path, EXPECTED)
    assert isinstance(caught.value.__cause__, OSError)
