"""Відбір, множина виробників, суми та довільні аргументи."""

import pytest

from kzp_lab06.analysis import low_stock, make_summary
from kzp_lab06.errors import DataError


def test_variant_four_totals(records):
    summary = make_summary(records)
    assert summary["count"] == 6
    assert [row["article"] for row in summary["low_stock"]] == ["A", "C", "D", "F"]
    assert summary["manufacturers"] == {"Bosch", "Brembo", "Denso", "Osram"}
    assert summary["stock_value_by_manufacturer"] == {
        "Bosch": 1750.0,
        "Brembo": 1501.25,
        "Denso": 0.0,
        "Osram": 101.0,
    }
    assert summary["total_value"] == 3352.25


def test_args_defaults_kwargs_and_threshold(records):
    result = make_summary(records, "quantity", "price", quantity="Одиниці", price="Ціни")
    assert result["metrics"] == {"Одиниці": 7, "Ціни": 300.5}
    assert make_summary(records, "quantity", threshold=1)["metrics"] == {"quantity": 0}
    assert make_summary(records, "quantity", threshold=0)["metrics"] == {"quantity": 0}
    assert low_stock(records, 0) == []
    assert [row["article"] for row in low_stock(records, 5.5)] == ["A", "B", "C", "D", "F"]


def test_empty_and_single_record(records):
    result = make_summary([], "price", price="Ціни")
    assert result["count"] == 0
    assert result["manufacturers"] == set()
    assert result["stock_value_by_manufacturer"] == {}
    assert result["total_value"] == 0.0
    assert result["metrics"] == {"Ціни": 0}
    assert make_summary(records[:1])["total_value"] == 400.0


def test_duplicates_count_twice_but_manufacturer_once(records):
    result = make_summary([records[0], records[0]], "quantity")
    assert result["count"] == 2
    assert result["manufacturers"] == {"Bosch"}
    assert result["total_value"] == 800.0
    assert result["metrics"] == {"quantity": 8}


@pytest.mark.parametrize("threshold", [-1, float("inf"), float("nan")])
def test_invalid_threshold_even_for_empty_input(threshold):
    with pytest.raises(ValueError, match="threshold"):
        make_summary([], threshold=threshold)


@pytest.mark.parametrize("records", [[], [{"quantity": 1, "price": 2, "manufacturer": "A"}]])
def test_unknown_metric_even_after_filter(records):
    with pytest.raises(ValueError, match="Відомі метрики"):
        make_summary(records, "missing", threshold=0)


@pytest.mark.parametrize(
    ("metrics", "labels"),
    [
        ((), {"missing": "X"}),
        (("quantity", "price"), {"quantity": "X", "price": "X"}),
        (("quantity",), {"quantity": " "}),
        (("quantity", "quantity"), {}),
    ],
)
def test_invalid_labels(metrics, labels):
    with pytest.raises(ValueError):
        make_summary([], *metrics, **labels)


def test_aggregate_overflow_is_rejected():
    records = [{"quantity": 1, "price": 1e308, "manufacturer": "A"}] * 2
    with pytest.raises(DataError, match="Загальна вартість"):
        make_summary(records)


def test_analysis_does_not_mutate_records(records):
    before = [record.copy() for record in records]
    make_summary(records, "quantity")
    assert records == before
