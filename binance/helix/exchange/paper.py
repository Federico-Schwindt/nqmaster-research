"""Broker de papel: mismos cálculos que el real, sin mandar nada al exchange.

Llena a mercado al precio de marca ± slippage, cobra comisión taker y aplica funding.
Se usa en modo papel (precios en vivo) y en replay (precios históricos).
"""
from __future__ import annotations

from .base import Broker, Fill, Filters, Position


class PaperBroker(Broker):
    mode = "paper"

    def __init__(self, cash: float, fee: float = 0.0005, slip_bps: float = 2.0):
        self.cash = float(cash)          # saldo de la billetera (PnL realizado, comisiones y funding incluidos)
        self.fee, self.slip = fee, slip_bps * 1e-4
        self._pos: dict[str, Position] = {}
        self._marks: dict[str, float] = {}
        self._filters: dict[str, Filters] = {}
        self.fees_paid = 0.0
        self.funding_paid = 0.0
        self.slip_of: dict[str, float] = {}      # slippage por símbolo (fracción); si falta usa self.slip

    # --- persistencia (el modo papel sobrevive a un reinicio del servidor)
    def dump(self) -> dict:
        return {"cash": self.cash, "fees_paid": self.fees_paid, "funding_paid": self.funding_paid,
                "pos": [[p.symbol, p.qty, p.entry, p.mark] for p in self._pos.values()]}

    def load(self, d: dict | None) -> None:
        if not d:
            return
        self.cash, self.fees_paid, self.funding_paid = float(d["cash"]), float(d.get("fees_paid", 0.0)), float(d.get("funding_paid", 0.0))
        self._pos = {s: Position(s, float(q), float(e), float(m)) for s, q, e, m in d.get("pos", [])}

    # --- datos de mercado que le da el corredor
    def set_marks(self, marks: dict[str, float]) -> None:
        self._marks.update({k: float(v) for k, v in marks.items() if v and v == v})
        for s, p in self._pos.items():
            if s in self._marks:
                p.mark = self._marks[s]

    def set_filters(self, filters: dict[str, Filters]) -> None:
        self._filters.update(filters)

    # --- interfaz
    def equity(self) -> float:
        return self.cash + sum(p.upnl for p in self._pos.values())

    def positions(self) -> dict[str, Position]:
        return dict(self._pos)

    def marks(self, symbols: list[str]) -> dict[str, float]:
        return {s: self._marks[s] for s in symbols if s in self._marks}

    def filters(self, symbol: str) -> Filters:
        return self._filters.get(symbol, Filters(step=1e-8, min_notional=0.0))

    def market_order(self, symbol: str, side: str, qty: float, reduce_only: bool = False, client_id: str = "") -> Fill | None:
        mark = self._marks.get(symbol)
        if not mark or qty <= 0:
            return None
        sgn = 1.0 if side == "BUY" else -1.0
        cur = self._pos.get(symbol)
        cur_qty = cur.qty if cur else 0.0
        if reduce_only:
            if cur_qty == 0.0 or sgn * cur_qty > 0:
                return None
            qty = min(qty, abs(cur_qty))
        price = mark * (1.0 + sgn * self.slip_of.get(symbol, self.slip))
        fee = abs(qty * price) * self.fee
        realized = 0.0
        new_qty = cur_qty + sgn * qty
        if cur and cur_qty * sgn < 0:                       # reduce o da vuelta
            closed = min(qty, abs(cur_qty))
            realized = closed * (price - cur.entry) * (1.0 if cur_qty > 0 else -1.0)
        if abs(new_qty) < 1e-12:
            self._pos.pop(symbol, None)
        elif cur and cur_qty * new_qty > 0 and abs(new_qty) > abs(cur_qty):     # agranda: promedia la entrada
            cur.entry = (cur.entry * abs(cur_qty) + price * qty) / abs(new_qty)
            cur.qty = new_qty
        elif cur and cur_qty * new_qty > 0:                 # achica: la entrada no cambia
            cur.qty = new_qty
        else:                                               # nueva o dada vuelta
            self._pos[symbol] = Position(symbol, new_qty, price, mark)
        self.cash += realized - fee
        self.fees_paid += fee
        return Fill(symbol, side, qty, price, fee, realized, exch_id=client_id)

    def apply_funding(self, symbol: str, rate: float, mark: float | None = None) -> float:
        """Marca de funding: el largo paga rate × nocional (si rate > 0). Devuelve el flujo de caja."""
        p = self._pos.get(symbol)
        if not p:
            return 0.0
        cash = -p.qty * (mark or p.mark) * rate
        self.cash += cash
        self.funding_paid -= cash
        return cash

    def settle(self, symbol: str, price: float) -> Fill | None:
        """Liquida un símbolo que dejó de cotizar al último precio, con la comisión y el slippage de una salida normal."""
        p = self._pos.pop(symbol, None)
        if not p:
            return None
        side = "SELL" if p.qty > 0 else "BUY"
        px = price * (1.0 + (-1.0 if p.qty > 0 else 1.0) * self.slip_of.get(symbol, self.slip))
        realized = p.qty * (px - p.entry)
        fee = abs(p.qty * px) * self.fee
        self.cash += realized - fee
        self.fees_paid += fee
        return Fill(symbol, side, abs(p.qty), px, fee, realized, exch_id="delist")
