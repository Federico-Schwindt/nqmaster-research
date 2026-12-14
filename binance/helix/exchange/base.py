"""Interfaz común de brokers: el corredor no sabe si opera en papel, testnet o real."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Position:
    symbol: str
    qty: float            # con signo: + largo, − corto
    entry: float
    mark: float

    @property
    def notional(self) -> float:
        return self.qty * self.mark

    @property
    def upnl(self) -> float:
        return self.qty * (self.mark - self.entry)


@dataclass
class Fill:
    symbol: str
    side: str             # BUY | SELL
    qty: float
    price: float
    fee: float
    realized: float = 0.0
    exch_id: str = ""


@dataclass
class Filters:
    step: float = 0.001   # incremento mínimo de cantidad
    min_qty: float = 0.0
    min_notional: float = 5.0


class Broker:
    mode = "base"

    def equity(self) -> float: ...
    def positions(self) -> dict[str, Position]: ...
    def marks(self, symbols: list[str]) -> dict[str, float]: ...
    def filters(self, symbol: str) -> Filters: ...
    def market_order(self, symbol: str, side: str, qty: float, reduce_only: bool = False, client_id: str = "") -> Fill | None: ...


def round_qty(qty: float, step: float) -> float:
    """Redondea hacia cero al múltiplo de `step` (nunca opera de más)."""
    if step <= 0:
        return qty
    n = int(abs(qty) / step + 1e-9)
    return (1 if qty >= 0 else -1) * round(n * step, 12)
