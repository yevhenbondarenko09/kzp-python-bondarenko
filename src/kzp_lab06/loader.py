"""Читання CSV та перетворення рядків на словники з числами."""

import csv
import math
from pathlib import Path

from .errors import DataError

FIELDS = ("article", "name", "quantity", "price", "manufacturer")


def load_records(path: Path) -> list[dict[str, str | int | float]]:
    """Читає строгий UTF-8 CSV; порожній файл повертає порожній список."""
    reader = None
    try:
        with path.open("r", encoding="utf-8", newline="") as source:
            reader = csv.DictReader(source, strict=True)
            if reader.fieldnames is None:
                return []
            if len(reader.fieldnames) != len(FIELDS) or set(reader.fieldnames) != set(FIELDS):
                raise DataError(f"Рядок 1: очікуються стовпці {','.join(FIELDS)}")
            records = []
            for row in reader:
                row_number = reader.line_num
                if None in row:
                    raise DataError(f"Рядок {row_number}: зайве поле CSV")
                record = {}
                for field in FIELDS:
                    value = row[field]
                    if value is None or not value.strip():
                        raise DataError(f"Рядок {row_number}: поле {field} відсутнє або порожнє")
                    value = value.strip()
                    if field in ("quantity", "price"):
                        try:
                            value = int(value) if field == "quantity" else float(value)
                        except ValueError as error:
                            raise DataError(
                                f"Рядок {row_number}: поле {field} має бути "
                                f"{'цілим числом' if field == 'quantity' else 'числом'}"
                            ) from error
                        if value < 0 or (field == "price" and not math.isfinite(value)):
                            raise DataError(
                                f"Рядок {row_number}: поле {field} має бути невід'ємним"
                                " скінченним числом"
                            )
                        if field == "price" and value == 0:
                            value = 0.0
                    record[field] = value
                try:
                    stock_value = record["quantity"] * record["price"]
                except OverflowError as error:
                    raise DataError(f"Рядок {row_number}: quantity * price завелике") from error
                if not math.isfinite(stock_value):
                    raise DataError(f"Рядок {row_number}: quantity * price завелике")
                records.append(record)
            return records
    except csv.Error as error:
        raise DataError(f"Рядок {reader.line_num}: пошкоджений CSV: {error}") from error
    except (OSError, UnicodeError) as error:
        raise DataError(f"Не вдалося прочитати UTF-8 файл {path}: {error}") from error
