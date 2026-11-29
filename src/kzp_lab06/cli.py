"""Командний інтерфейс: CSV → аналіз → текстовий звіт."""

import argparse
import sys
from importlib.metadata import version
from pathlib import Path

from .analysis import make_summary
from .errors import DataError
from .loader import load_records
from .reporting import format_report, write_report


def main(argv: list[str] | None = None) -> int:
    """Повертає 0 після запису або 2 при помилці даних, шляхів чи параметрів."""
    parser = argparse.ArgumentParser(prog="kzp-lab06", description=__doc__)
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {version('kzp-autoparts')}"
    )
    parser.add_argument("input_csv", type=Path)
    parser.add_argument("output_report", type=Path)
    parser.add_argument("--threshold", type=float, default=5.0)
    args = parser.parse_args(argv)
    try:
        if args.input_csv.resolve() == args.output_report.resolve() or (
            args.output_report.exists() and args.input_csv.samefile(args.output_report)
        ):
            raise DataError("Вхідний CSV і вихідний звіт мають бути різними файлами")
        records = load_records(args.input_csv)
        summary = make_summary(
            records, "quantity", threshold=args.threshold, quantity="Одиниць у дефіцитних позиціях"
        )
        write_report(args.output_report, format_report(summary))
    except (DataError, OSError, ValueError) as error:
        if hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(encoding="utf-8")
        print(f"Помилка: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
