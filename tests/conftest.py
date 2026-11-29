"""Спільний контрольний набір варіанта 4."""

from pathlib import Path

import pytest

from kzp_lab06.loader import load_records

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def records():
    """Читає реальний CSV лабораторної, щоб тести й CLI мали однаковий приклад."""
    return load_records(ROOT / "data" / "lab06.csv")
