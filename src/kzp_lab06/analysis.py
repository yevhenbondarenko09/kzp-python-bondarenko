"""Відбір дефіцитних позицій і підсумки запасу без файлових операцій."""

import math

from .errors import DataError


def low_stock(records: list[dict], threshold: float = 5.0) -> list[dict]:
    """Повертає записи з quantity строго нижче невід'ємного скінченного порога."""
    if not math.isfinite(threshold) or threshold < 0:
        raise ValueError("threshold має бути невід'ємним скінченним числом")
    return [record for record in records if record["quantity"] < threshold]


def make_summary(records: list[dict], *metrics: str, threshold: float = 5.0, **labels: str) -> dict:
    """Рахує весь запас і вибрані суми quantity/price для дефіцитних позицій."""
    if any(metric not in ("quantity", "price") for metric in metrics):
        raise ValueError("Відомі метрики: quantity, price")
    if any(field not in metrics for field in labels):
        raise ValueError("Підпис має відповідати вибраній метриці")
    names = [labels.get(metric, metric) for metric in metrics]
    if len(set(names)) != len(names) or any(not name.strip() for name in names):
        raise ValueError("Підписи метрик мають бути непорожніми й унікальними")
    selected = low_stock(records, threshold)
    manufacturers = {record["manufacturer"] for record in records}
    totals = dict.fromkeys(sorted(manufacturers), 0.0)
    for record in records:
        totals[record["manufacturer"]] += record["quantity"] * record["price"]
    total = sum(totals.values(), 0.0)
    if not math.isfinite(total):
        raise DataError("Загальна вартість запасу завелика")
    metric_totals = {}
    for metric, name in zip(metrics, names, strict=True):
        value = sum((record[metric] for record in selected), 0)
        if isinstance(value, float) and not math.isfinite(value):
            raise DataError(f"Сума метрики {metric} завелика")
        metric_totals[name] = value
    return {
        "count": len(records),
        "threshold": threshold,
        "low_stock": selected,
        "manufacturers": manufacturers,
        "stock_value_by_manufacturer": totals,
        "total_value": total,
        "metrics": metric_totals,
    }
