"""Створення об'єктів із незміненого CSV попередньої роботи."""

from pathlib import Path

from kzp_lab06.loader import load_records as load_rows

from .models import OriginalPart, Part, ReplacementPart


def load_records(path: Path) -> list[Part]:
    """Перевіряє CSV спільним loader і створює конкретні підтипи."""
    parts = []
    for row in load_rows(path):
        # CSV не має поля kind; це навчальна класифікація, а не ознака справжності бренду.
        part_type = OriginalPart if row["manufacturer"] == "Bosch" else ReplacementPart
        parts.append(part_type(**row))
    return parts
