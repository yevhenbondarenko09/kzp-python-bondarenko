"""Детермінований текстовий звіт та його запис у UTF-8."""

from pathlib import Path

from .errors import DataError


def format_report(summary: dict) -> str:
    """Сортує виробників і дефіцитні записи, форматує ціни до двох знаків."""
    lines = [
        "Склад автозапчастин — звіт ЛР6",
        f"Записів: {summary['count']}",
        f"Поріг дефіциту: quantity < {summary['threshold']:g}",
        f"Дефіцитних позицій: {len(summary['low_stock'])}",
    ]
    for record in sorted(
        summary["low_stock"],
        key=lambda item: (
            item["article"],
            item["name"],
            item["manufacturer"],
            item["quantity"],
            item["price"],
        ),
    ):
        lines.append(
            f"  {record['article']} — {record['name']}; кількість: {record['quantity']}; "
            f"ціна: {record['price']:.2f} грн; виробник: {record['manufacturer']}"
        )
    if not summary["low_stock"]:
        lines.append("  Немає")
    manufacturers = sorted(summary["manufacturers"])
    lines.append(f"Виробники ({len(manufacturers)}): {', '.join(manufacturers) or 'немає'}")
    lines.append("Вартість запасу за виробниками:")
    for manufacturer, value in sorted(summary["stock_value_by_manufacturer"].items()):
        lines.append(f"  {manufacturer}: {value:.2f} грн")
    if not manufacturers:
        lines.append("  Немає")
    lines.append(f"Загальна вартість запасу: {summary['total_value']:.2f} грн")
    for name, value in sorted(summary["metrics"].items()):
        lines.append(f"{name}: {value:.2f}")
    return "\n".join(lines) + "\n"


def write_report(path: Path, text: str) -> None:
    """Створює каталог і записує звіт через with із переносами LF."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="\n") as target:
            target.write(text)
    except OSError as error:
        raise DataError(f"Не вдалося записати звіт {path}: {error}") from error
