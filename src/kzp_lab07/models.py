"""Сутності запасу, спільний контракт і незмінні знімки результатів."""

import math
from dataclasses import dataclass
from typing import Protocol


def _nominal_value(quantity: int, price: float) -> float:
    """Перевіряє скінченність вартості до зміни стану сутності."""
    try:
        value = quantity * price
        finite = math.isfinite(value)
    except OverflowError as error:
        raise ValueError("quantity * price завелике") from error
    if not finite:
        raise ValueError("quantity * price завелике")
    return value


class StockItem(Protocol):
    """Контракт аналізу, який не вимагає наслідування від Part."""

    @property
    def article(self) -> str:
        """Артикул запчастини."""
        ...

    @property
    def name(self) -> str:
        """Назва запчастини."""
        ...

    @property
    def quantity(self) -> int:
        """Кількість одиниць запасу."""
        ...

    @property
    def price(self) -> float:
        """Ціна одиниці запасу."""
        ...

    @property
    def manufacturer(self) -> str:
        """Виробник запчастини."""
        ...

    @property
    def nominal_value(self) -> float:
        """Повертає номінальну вартість для сумісного звіту."""
        ...

    def stock_value(self) -> float:
        """Повертає оцінку запасу за правилами конкретного підтипу."""
        ...


class Part:
    """Спільний стан запчастини з перевіреними кількістю та ціною."""

    def __init__(
        self, article: str, name: str, quantity: int, price: float, manufacturer: str
    ) -> None:
        """Нормалізує текст і встановлює числа через перевірені властивості."""
        for field, value in (("article", article), ("name", name), ("manufacturer", manufacturer)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} має бути непорожнім текстом")
        self._article = article.strip()
        self._name = name.strip()
        self._manufacturer = manufacturer.strip()
        self.quantity = quantity
        self.price = price

    @property
    def article(self) -> str:
        """Незмінний артикул."""
        return self._article

    @property
    def name(self) -> str:
        """Нормалізована назва."""
        return self._name

    @property
    def manufacturer(self) -> str:
        """Нормалізований виробник."""
        return self._manufacturer

    @property
    def quantity(self) -> int:
        """Повертає кількість одиниць запасу."""
        return self._quantity

    @quantity.setter
    def quantity(self, value: int) -> None:
        """Приймає невід'ємне ціле; помилка залишає попередній стан."""
        if type(value) is not int or value < 0:
            raise ValueError("quantity має бути невід'ємним цілим числом")
        _nominal_value(value, getattr(self, "_price", 0.0))
        self._quantity = value

    @property
    def price(self) -> float:
        """Повертає ціну одиниці запасу."""
        return self._price

    @price.setter
    def price(self, value: float) -> None:
        """Приймає скінченну невід'ємну ціну та перевіряє добуток."""
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("price має бути невід'ємним скінченним числом")
        try:
            valid = math.isfinite(value) and value >= 0
        except OverflowError as error:
            raise ValueError("price завелике") from error
        if not valid:
            raise ValueError("price має бути невід'ємним скінченним числом")
        _nominal_value(self.quantity, value)
        self._price = float(value) if value else 0.0

    @property
    def nominal_value(self) -> float:
        """Вартість quantity * price без коефіцієнтів підтипу."""
        return self.quantity * self.price

    def stock_value(self) -> float:
        """Вимагає реалізації оцінки запасу в підтипі."""
        raise NotImplementedError("Оберіть OriginalPart або ReplacementPart")

    def __str__(self) -> str:
        """Коротке подання для читача."""
        return f"{self.article} — {self.name}: {self.quantity} шт., {self.price:.2f} грн"

    def __repr__(self) -> str:
        """Діагностичне подання з конкретним підтипом і всіма полями."""
        return (
            f"{type(self).__name__}(article={self.article!r}, name={self.name!r}, "
            f"quantity={self.quantity!r}, price={self.price!r}, manufacturer={self.manufacturer!r})"
        )

    def __eq__(self, other: object) -> bool:
        """Рівність повного стану лише в межах одного конкретного підтипу."""
        if not isinstance(other, Part):
            return NotImplemented
        return type(self) is type(other) and (
            self.article,
            self.name,
            self.quantity,
            self.price,
            self.manufacturer,
        ) == (other.article, other.name, other.quantity, other.price, other.manufacturer)


class OriginalPart(Part):
    """Оригінальна запчастина з коефіцієнтом оцінки 1.0."""

    def stock_value(self) -> float:
        """Оцінює запас без знижки."""
        return self.nominal_value * 1.0


class ReplacementPart(Part):
    """Запчастина-аналог з навчальним коефіцієнтом оцінки 0.8."""

    def stock_value(self) -> float:
        """Оцінює запас зі знижкою 20 відсотків."""
        return self.nominal_value * 0.8


@dataclass(frozen=True)
class PartSnapshot:
    """Зберігає поля звіту незалежно від подальших змін сутності."""

    article: str
    name: str
    quantity: int
    price: float
    manufacturer: str


@dataclass(frozen=True)
class ReportSummary:
    """Незмінний підсумок із номінальною та поліморфною оцінкою запасу."""

    count: int
    threshold: float
    low_stock: tuple[PartSnapshot, ...]
    manufacturers: frozenset[str]
    stock_value_by_manufacturer: tuple[tuple[str, float], ...]
    total_value: float
    adjusted_total_value: float
    low_stock_units: int
