"""Типізація, граничні значення та діагностика CSV."""

import pytest

from kzp_lab06.errors import DataError
from kzp_lab06.loader import load_records

HEADER = "article,name,quantity,price,manufacturer\n"


def test_sample_normalizes_text_and_numbers(records):
    assert len(records) == 6
    assert records[0] == {
        "article": "A",
        "name": "Фільтр, масляний",
        "quantity": 4,
        "price": 100.0,
        "manufacturer": "Bosch",
    }
    assert isinstance(records[0]["quantity"], int)
    assert isinstance(records[0]["price"], float)
    assert records[2]["name"] == 'Свічка "Іскра"'
    assert records[2]["quantity"] == records[2]["price"] == 0


@pytest.mark.parametrize("text", ["", HEADER, HEADER + "\n"])
def test_empty_csv(tmp_path, text):
    source = tmp_path / "input.csv"
    source.write_text(text, encoding="utf-8")
    assert load_records(source) == []


@pytest.mark.parametrize(
    ("row", "field"),
    [
        ("A,Filter,no,1,Bosch", "quantity"),
        ("A,Filter,1.5,1,Bosch", "quantity"),
        ("A,Filter,-1,1,Bosch", "quantity"),
        ("A,Filter,1,no,Bosch", "price"),
        ("A,Filter,1,-1,Bosch", "price"),
        ("A,Filter,1,nan,Bosch", "price"),
        ("A,Filter,1,inf,Bosch", "price"),
        ("A,Filter,1,-inf,Bosch", "price"),
        ("A,Filter,,1,Bosch", "quantity"),
        ("A,Filter,1,,Bosch", "price"),
        ("A,Filter,1,1", "manufacturer"),
        ("A,Filter,1,1, ", "manufacturer"),
        (",Filter,1,1,Bosch", "article"),
        ("A, ,1,1,Bosch", "name"),
        ("A,Filter,2,1e308,Bosch", r"quantity \* price"),
    ],
)
def test_invalid_value_names_row_and_field(tmp_path, row, field):
    source = tmp_path / "input.csv"
    source.write_text(HEADER + row + "\n", encoding="utf-8")
    with pytest.raises(DataError, match=f"Рядок 2:.*{field}"):
        load_records(source)


def test_number_error_preserves_cause(tmp_path):
    source = tmp_path / "input.csv"
    source.write_text(HEADER + "A,Filter,no,1,Bosch\n", encoding="utf-8")
    with pytest.raises(DataError) as caught:
        load_records(source)
    assert isinstance(caught.value.__cause__, ValueError)


@pytest.mark.parametrize(
    "header",
    [
        "article,name,quantity,price",
        "article,name,quantity,price,price",
        "article,name,quantity,price,manufacturer,extra",
    ],
)
def test_invalid_header(tmp_path, header):
    source = tmp_path / "input.csv"
    source.write_text(header + "\n", encoding="utf-8")
    with pytest.raises(DataError, match="Рядок 1.*стовпці"):
        load_records(source)


@pytest.mark.parametrize("row", ['A,"Filter,1,2,Bosch\n', 'A,"Filter"x,1,2,Bosch\n'])
def test_broken_quotes(tmp_path, row):
    source = tmp_path / "input.csv"
    source.write_text(HEADER + row, encoding="utf-8")
    with pytest.raises(DataError, match="пошкоджений CSV") as caught:
        load_records(source)
    assert caught.value.__cause__ is not None


def test_extra_value(tmp_path):
    source = tmp_path / "input.csv"
    source.write_text(HEADER + "A,Filter,1,2,Bosch,extra\n", encoding="utf-8")
    with pytest.raises(DataError, match="Рядок 2: зайве поле"):
        load_records(source)


def test_duplicates_are_preserved(tmp_path):
    source = tmp_path / "input.csv"
    source.write_text(HEADER + "A,Filter,1,2,Bosch\n" * 2, encoding="utf-8")
    records = load_records(source)
    assert len(records) == 2
    assert records[0] == records[1]


def test_multiline_crlf_and_reordered_header(tmp_path):
    source = tmp_path / "input.csv"
    source.write_bytes(
        b'manufacturer,price,quantity,name,article\r\nBosch,2,1,"Filter\r\nOil",A\r\n'
    )
    assert load_records(source)[0]["name"] == "Filter\r\nOil"


@pytest.mark.parametrize("kind", ["missing", "directory", "invalid_utf8"])
def test_unreadable_file_preserves_cause(tmp_path, kind):
    source = tmp_path / "input.csv"
    if kind == "directory":
        source.mkdir()
    elif kind == "invalid_utf8":
        source.write_bytes(b"\xff")
    with pytest.raises(DataError, match="прочитати UTF-8") as caught:
        load_records(source)
    assert isinstance(caught.value.__cause__, (OSError, UnicodeError))
