"""Аналіз об'єктів через контракт без розгалужень за підтипами."""

import math
from collections.abc import Iterable, Sequence

from .errors import DataError
from .models import PartSnapshot, ReportSummary, StockItem


def total_stock_value(parts: Iterable[StockItem]) -> float:
    """Поліморфно підсумовує оцінки, включно зі сторонніми реалізаціями контракту."""
    total = sum((part.stock_value() for part in parts), 0.0)
    if not math.isfinite(total):
        raise DataError("Оцінка запасу завелика")
    return total


def make_summary(parts: Sequence[StockItem], threshold: float = 5.0) -> ReportSummary:
    """Повертає знімок сумісного звіту й оцінку запасу за правилами підтипів."""
    if not math.isfinite(threshold) or threshold < 0:
        raise ValueError("threshold має бути невід'ємним скінченним числом")
    selected = [part for part in parts if part.quantity < threshold]
    manufacturers = frozenset(part.manufacturer for part in parts)
    totals = dict.fromkeys(sorted(manufacturers), 0.0)
    for part in parts:
        totals[part.manufacturer] += part.nominal_value
    total = sum(totals.values(), 0.0)
    if not math.isfinite(total):
        raise DataError("Загальна вартість запасу завелика")
    return ReportSummary(
        count=len(parts),
        threshold=threshold,
        low_stock=tuple(
            PartSnapshot(part.article, part.name, part.quantity, part.price, part.manufacturer)
            for part in selected
        ),
        manufacturers=manufacturers,
        stock_value_by_manufacturer=tuple(totals.items()),
        total_value=total,
        adjusted_total_value=total_stock_value(parts),
        low_stock_units=sum(part.quantity for part in selected),
    )
