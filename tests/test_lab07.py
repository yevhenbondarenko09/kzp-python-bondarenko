"""Модель ЛР7, протокол, знімок, сумісність ЛР6 та реальний CLI."""

import dataclasses
import subprocess
import sys
import tomllib

import pytest

from kzp_lab06.analysis import make_summary as legacy_summary
from kzp_lab06.loader import load_records as load_rows
from kzp_lab06.reporting import format_report as legacy_report
from kzp_lab07.analysis import make_summary, total_stock_value
from kzp_lab07.cli import main
from kzp_lab07.errors import DataError
from kzp_lab07.loader import load_records
from kzp_lab07.models import OriginalPart, Part, ReplacementPart
from kzp_lab07.reporting import format_report

from conftest import ROOT


@pytest.fixture
def parts():
    """Сім записів із двома підтипами й повним дублікатом."""
    return load_records(ROOT / "data" / "lab07.csv")


def test_subtype_formulas_and_equality():
    original = OriginalPart("A", "Фільтр", 4, 100, "Bosch")
    replacement = ReplacementPart("A", "Фільтр", 4, 100, "Bosch")
    assert original.stock_value() == 400
    assert replacement.stock_value() == 320
    assert original == OriginalPart(" A ", " Фільтр ", 4, 100, " Bosch ")
    assert original != replacement
    assert original != OriginalPart("A", "Фільтр", 5, 100, "Bosch")
    assert original.__eq__(object()) is NotImplemented
    assert original != object()
    assert str(original) == "A — Фільтр: 4 шт., 100.00 грн"
    assert repr(original) == (
        "OriginalPart(article='A', name='Фільтр', quantity=4, price=100.0, manufacturer='Bosch')"
    )
    with pytest.raises(TypeError):
        hash(original)
    with pytest.raises(NotImplementedError):
        Part("A", "Фільтр", 1, 2, "Bosch").stock_value()


@pytest.mark.parametrize("value", [-1, 1.5, True, "2", None])
def test_quantity_setter_rejects_invalid_without_mutation(value):
    part = OriginalPart("A", "Фільтр", 4, 100, "Bosch")
    with pytest.raises(ValueError, match="quantity"):
        part.quantity = value
    assert part.quantity == 4 and part.stock_value() == 400


@pytest.mark.parametrize("value", [-1, float("nan"), float("inf"), True, "2", None, 10**400])
def test_price_setter_rejects_invalid_without_mutation(value):
    part = OriginalPart("A", "Фільтр", 4, 100, "Bosch")
    with pytest.raises(ValueError, match="price"):
        part.price = value
    assert part.price == 100 and part.stock_value() == 400


def test_setters_zero_boundary_and_overflow():
    part = ReplacementPart("A", "Фільтр", 5, 100, "Bosch")
    assert not make_summary([part]).low_stock
    part.quantity = 0
    part.price = -0.0
    assert part.stock_value() == 0
    part.price = 1e308
    with pytest.raises(ValueError, match="quantity.*price"):
        part.quantity = 2
    assert part.quantity == 0
    part.price = 100
    part.quantity = 2
    with pytest.raises(ValueError, match="quantity.*price"):
        part.price = 1e308
    assert part.price == 100
    with pytest.raises(ValueError, match="quantity.*price"):
        part.price = 10**308
    assert part.price == 100


@pytest.mark.parametrize("field", ["article", "name", "manufacturer"])
def test_text_validation_and_read_only_fields(field):
    values = dict(article="A", name="Фільтр", quantity=1, price=2, manufacturer="Bosch")
    with pytest.raises(ValueError, match=field):
        OriginalPart(**(values | {field: " "}))
    part = OriginalPart(**values)
    with pytest.raises(AttributeError):
        setattr(part, field, "X")


def test_loader_subtypes_duplicate_and_totals(parts):
    assert len(parts) == 7
    assert isinstance(parts[0], OriginalPart)
    assert isinstance(parts[1], ReplacementPart)
    assert parts[0] == parts[-1] and parts[0] is not parts[-1]
    result = make_summary(parts)
    assert result.count == 7
    assert len(result.low_stock) == 5
    assert result.total_value == 3752.25
    assert result.adjusted_total_value == pytest.approx(3431.8)
    assert result.low_stock_units == 11
    assert result.manufacturers == {"Bosch", "Brembo", "Denso", "Osram"}
    assert dict(result.stock_value_by_manufacturer)["Bosch"] == 2150


def test_frozen_summary_is_a_stable_snapshot(parts):
    summary = make_summary(parts)
    assert dataclasses.is_dataclass(summary)
    assert summary == make_summary(parts)
    with pytest.raises(dataclasses.FrozenInstanceError):
        summary.count = 0
    with pytest.raises(dataclasses.FrozenInstanceError):
        summary.low_stock[0].quantity = 0
    before = format_report(summary)
    parts[0].quantity = 100
    assert format_report(summary) == before
    assert summary.total_value == 3752.25


def test_duck_typing_without_part_inheritance():
    class ExternalItem:
        article = "X"
        name = "Інша реалізація"
        quantity = 2
        price = 10.0
        manufacturer = "External"
        nominal_value = 20.0

        def stock_value(self):
            return 15.0

    item = ExternalItem()
    assert total_stock_value(iter([item])) == 15
    result = make_summary([item])
    assert result.total_value == 20 and result.adjusted_total_value == 15


def test_empty_input_and_empty_selection(parts):
    empty = make_summary([])
    assert empty.count == empty.total_value == empty.adjusted_total_value == 0
    assert empty.low_stock == () and empty.manufacturers == frozenset()
    assert empty.stock_value_by_manufacturer == ()
    assert total_stock_value([]) == 0
    result = make_summary(parts, threshold=0)
    assert result.low_stock == () and result.low_stock_units == 0
    assert result.total_value == 3752.25


@pytest.mark.parametrize("threshold", [-1, float("nan"), float("inf")])
def test_invalid_threshold_on_empty_input(threshold):
    with pytest.raises(ValueError, match="threshold"):
        make_summary([], threshold)


def test_aggregate_overflow():
    part = OriginalPart("A", "Фільтр", 1, 1e308, "Bosch")
    with pytest.raises(DataError):
        make_summary([part, part])
    with pytest.raises(DataError):
        total_stock_value([part, part])


@pytest.mark.parametrize("dataset", ["lab06.csv", "lab07.csv"])
@pytest.mark.parametrize("threshold", [0, 5, 5.5])
def test_full_report_matches_dictionary_version(dataset, threshold):
    source = ROOT / "data" / dataset
    old = legacy_report(
        legacy_summary(
            load_rows(source),
            "quantity",
            threshold=threshold,
            quantity="Одиниць у дефіцитних позиціях",
        )
    )
    objects = load_records(source)
    assert format_report(make_summary(objects, threshold)) == old
    assert format_report(make_summary(list(reversed(objects)), threshold)) == old


@pytest.mark.parametrize(
    "body",
    [
        "bad\n",
        "article,name,quantity,price,manufacturer\nA,X,no,1,Bosch\n",
        "article,name,quantity,price,manufacturer\nA,X,1,2\n",
        'article,name,quantity,price,manufacturer\nA,"Broken,1,2,Bosch\n',
    ],
)
def test_invalid_csv_preserves_context(tmp_path, body):
    source = tmp_path / "bad.csv"
    source.write_text(body, encoding="utf-8")
    with pytest.raises(DataError, match="Рядок"):
        load_records(source)


def test_invalid_number_has_cause_and_empty_loader(tmp_path):
    source = tmp_path / "input.csv"
    source.write_text(
        "article,name,quantity,price,manufacturer\nA,X,no,1,Bosch\n", encoding="utf-8"
    )
    with pytest.raises(DataError) as caught:
        load_records(source)
    assert isinstance(caught.value.__cause__, ValueError)
    for text in ("", "article,name,quantity,price,manufacturer\n"):
        source.write_text(text, encoding="utf-8")
        assert load_records(source) == []


def test_cli_protects_input_and_existing_report(tmp_path):
    source = tmp_path / "input.csv"
    before = (ROOT / "data" / "lab07.csv").read_bytes()
    source.write_bytes(before)
    assert main([str(source), str(source)]) == 2
    assert source.read_bytes() == before
    output = tmp_path / "report.txt"
    output.write_text("previous", encoding="utf-8")
    source.write_text("bad\n", encoding="utf-8")
    assert main([str(source), str(output)]) == 2
    assert output.read_text(encoding="utf-8") == "previous"


@pytest.mark.parametrize(
    "case", ["success", "missing", "bad_csv", "write_error", "threshold", "version"]
)
def test_real_cli_process(tmp_path, case):
    source = ROOT / "data" / "lab07.csv"
    output = tmp_path / "звіти" / "звіт.txt"
    if case == "missing":
        source = tmp_path / "missing.csv"
    elif case == "bad_csv":
        source = tmp_path / "bad.csv"
        source.write_text("bad\n", encoding="utf-8")
    elif case == "write_error":
        output = tmp_path
    arguments = [str(source), str(output)]
    if case == "threshold":
        arguments += ["--threshold=nan"]
    elif case == "version":
        arguments = ["--version"]
    result = subprocess.run(
        [sys.executable, "-I", "-m", "kzp_lab07.cli", *arguments],
        capture_output=True,
        encoding="utf-8",
        cwd=tmp_path,
        check=False,
    )
    assert result.returncode == (0 if case in ("success", "version") else 2)
    assert "Traceback" not in result.stderr
    if case == "success":
        expected = format_report(make_summary(load_records(source))).encode("utf-8")
        assert output.read_bytes() == expected
    elif case == "version":
        version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"][
            "version"
        ]
        assert result.stdout == f"kzp-lab07 {version}\n"
    else:
        assert "Помилка:" in result.stderr
