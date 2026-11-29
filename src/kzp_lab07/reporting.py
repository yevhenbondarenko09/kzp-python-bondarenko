"""Сумісне форматування незмінного об'єктного підсумку."""

from dataclasses import asdict

from kzp_lab06.reporting import format_report as format_legacy_report
from kzp_lab06.reporting import write_report as write_report

from .models import ReportSummary


def format_report(summary: ReportSummary) -> str:
    """Зберігає повний зовнішній формат ЛР6, включно із заголовком."""
    return format_legacy_report(
        {
            "count": summary.count,
            "threshold": summary.threshold,
            "low_stock": [asdict(part) for part in summary.low_stock],
            "manufacturers": summary.manufacturers,
            "stock_value_by_manufacturer": dict(summary.stock_value_by_manufacturer),
            "total_value": summary.total_value,
            "metrics": {"Одиниць у дефіцитних позиціях": summary.low_stock_units},
        }
    )
