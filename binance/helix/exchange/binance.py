"""Adaptador REST de Binance USDⓈ-M Futures (real y testnet).

- Las claves se leen solo del entorno (BINANCE_API_KEY / BINANCE_API_SECRET, vía binance/.env).
- No existe ninguna función de retiro o transferencia: el bot no puede sacar fondos.
- `doctor()` se niega a dar el visto bueno si la clave permite retiros.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import time
from urllib.parse import urlencode

import requests

from .base import Broker, Fill, Filters, Position, round_qty

LIVE = "https://fapi.binance.com"
TESTNET = "https://testnet.binancefuture.com"
SAPI = "https://api.binance.com"


class BinanceError(RuntimeError):
    def __init__(self, status: int, code: int | None, msg: str):
        super().__init__(f"Binance HTTP {status} código {code}: {msg}")
        self.status, self.code, self.msg = status, code, msg


class BinanceUM:
    """Cliente mínimo: datos públicos y endpoints firmados (HMAC-SHA256)."""

    def __init__(self, key: str = "", secret: str = "", base: str = LIVE, recv_window: int = 5000,
                 session: requests.Session | None = None, timeout: int = 15):
        self.key, self._secret, self.base = key, secret.encode(), base.rstrip("/")
        self.recv_window, self.timeout = recv_window, timeout
        self.s = session or requests.Session()
        self._offset_ms = 0
        self.weight_soft, self.used_weight = 1600, 0           # el límite de Binance es 2400 de peso por minuto e IP

    @classmethod
    def from_env(cls, mode: str = "live") -> "BinanceUM":
        pre = "BINANCE_TESTNET_" if mode == "testnet" else "BINANCE_"
        base = os.environ.get("HELIX_BINANCE_BASE") or (TESTNET if mode == "testnet" else LIVE)
        return cls(os.environ.get(pre + "API_KEY", ""), os.environ.get(pre + "API_SECRET", ""), base)

    # ---- transporte
    def sign(self, query: str) -> str:
        return hmac.new(self._secret, query.encode(), hashlib.sha256).hexdigest()

    def _request(self, method: str, url: str, params: dict | None = None, signed: bool = False, tries: int = 3):
        params = {k: v for k, v in (params or {}).items() if v is not None}
        headers = {"X-MBX-APIKEY": self.key} if (signed or self.key) else {}
        last = None
        for k in range(tries):
            p = dict(params)
            if signed:
                if not self.key or not self._secret:
                    raise BinanceError(0, None, "faltan BINANCE_API_KEY / BINANCE_API_SECRET en el entorno")
                p["timestamp"] = int(time.time() * 1000) + self._offset_ms
                p["recvWindow"] = self.recv_window
                q = urlencode(p)
                q += "&signature=" + self.sign(q)
            else:
                q = urlencode(p)
            try:
                r = self.s.request(method, url + ("?" + q if q else ""), headers=headers, timeout=self.timeout)
            except requests.RequestException as e:
                last = BinanceError(0, None, f"red: {e!r}")
                time.sleep(1.0 + k)
                continue
            self._throttle(r.headers)
            if r.status_code == 200:
                return r.json()
            try:
                j = r.json()
                code, msg = j.get("code"), j.get("msg", r.text[:200])
            except ValueError:
                code, msg = None, r.text[:200]
            if r.status_code == 451:
                raise BinanceError(451, code, "Binance no atiende esta región/IP (restricción geográfica)")
            if r.status_code in (429, 418):                     # límite de tasa: esperar lo que pide
                time.sleep(min(60.0, float(r.headers.get("Retry-After", 2 + 2 * k))))
                last = BinanceError(r.status_code, code, msg)
                continue
            if code == -1021 and signed:                       # reloj desfasado: sincroniza y reintenta
                self.sync_time()
                last = BinanceError(r.status_code, code, msg)
                continue
            if r.status_code >= 500:
                last = BinanceError(r.status_code, code, msg)
                time.sleep(1.0 + k)
                continue
            raise BinanceError(r.status_code, code, msg)
        raise last or BinanceError(0, None, "sin respuesta")

    def _throttle(self, headers) -> None:
        """Frena antes de llegar al límite de peso por minuto del exchange (el encabezado dice cuánto va usado)."""
        try:
            used = int(headers.get("X-MBX-USED-WEIGHT-1M") or 0)
        except (TypeError, ValueError):
            return
        self.used_weight = used
        if used >= self.weight_soft:
            time.sleep(61.0 - time.time() % 60.0)              # hasta que empiece el minuto siguiente

    def public(self, path: str, **params):
        return self._request("GET", self.base + path, params)

    def signed(self, method: str, path: str, **params):
        return self._request(method, self.base + path, params, signed=True)

    def sync_time(self) -> int:
        t = self.public("/fapi/v1/time")["serverTime"]
        self._offset_ms = int(t) - int(time.time() * 1000)
        return self._offset_ms

    # ---- datos de mercado
    def exchange_info(self) -> dict:
        return self.public("/fapi/v1/exchangeInfo")

    def klines(self, symbol: str, interval: str = "1h", start_ms: int | None = None, end_ms: int | None = None, limit: int = 1500) -> list:
        return self.public("/fapi/v1/klines", symbol=symbol, interval=interval, startTime=start_ms, endTime=end_ms, limit=limit)

    def funding_history(self, symbol: str, start_ms: int | None = None, limit: int = 1000) -> list:
        return self.public("/fapi/v1/fundingRate", symbol=symbol, startTime=start_ms, limit=limit)

    def premium_index(self) -> list:
        return self.public("/fapi/v1/premiumIndex")

    def ticker_24h(self) -> list:
        return self.public("/fapi/v1/ticker/24hr")

    # ---- cuenta
    def account(self) -> dict:
        return self.signed("GET", "/fapi/v2/account")

    def position_risk(self) -> list:
        return self.signed("GET", "/fapi/v2/positionRisk")

    def position_mode_dual(self) -> bool:
        return bool(self.signed("GET", "/fapi/v1/positionSide/dual").get("dualSidePosition"))

    def commission_rate(self, symbol: str) -> dict:
        return self.signed("GET", "/fapi/v1/commissionRate", symbol=symbol)

    def user_trades(self, symbol: str, start_ms: int | None = None, limit: int = 1000) -> list:
        return self.signed("GET", "/fapi/v1/userTrades", symbol=symbol, startTime=start_ms, limit=limit)

    def income(self, income_type: str = "FUNDING_FEE", start_ms: int | None = None, limit: int = 1000) -> list:
        return self.signed("GET", "/fapi/v1/income", incomeType=income_type, startTime=start_ms, limit=limit)

    def set_leverage(self, symbol: str, leverage: int) -> dict:
        return self.signed("POST", "/fapi/v1/leverage", symbol=symbol, leverage=leverage)

    def new_order(self, symbol: str, side: str, qty: float, reduce_only: bool = False, client_id: str = "") -> dict:
        return self.signed("POST", "/fapi/v1/order", symbol=symbol, side=side, type="MARKET", quantity=f"{qty:.12f}".rstrip("0").rstrip("."),
                           reduceOnly="true" if reduce_only else None, newClientOrderId=client_id or None, newOrderRespType="RESULT")

    def get_order(self, symbol: str, client_id: str) -> dict:
        return self.signed("GET", "/fapi/v1/order", symbol=symbol, origClientOrderId=client_id)

    def api_restrictions(self) -> dict:
        """Permisos de la clave (solo cuenta real)."""
        return self._request("GET", SAPI + "/sapi/v1/account/apiRestrictions", {}, signed=True)


def exchange_meta(client: BinanceUM) -> tuple[dict[str, Filters], dict[str, str]]:
    """Filtros de orden y tipo de subyacente por símbolo, de exchangeInfo (dato público).

    Tipo: COIN para perpetuos cripto; EQUITY / COMMODITY / ... para los TradFi; OTHER para el resto.
    """
    filters, types = {}, {}
    for s in client.exchange_info()["symbols"]:
        f = {x["filterType"]: x for x in s.get("filters", [])}
        lot = f.get("MARKET_LOT_SIZE") or f.get("LOT_SIZE") or {}
        filters[s["symbol"]] = Filters(step=float(lot.get("stepSize", 0.001)), min_qty=float(lot.get("minQty", 0.0)),
                                       min_notional=float(f.get("MIN_NOTIONAL", {}).get("notional", 5.0)))
        ct, ut = s.get("contractType"), s.get("underlyingType", "COIN")
        tradfi = "TradFi" in (s.get("underlyingSubType") or []) or ct == "TRADIFI_PERPETUAL"
        if s.get("status") not in (None, "TRADING") or ct not in ("PERPETUAL", "TRADIFI_PERPETUAL"):
            types[s["symbol"]] = "OTHER"
        elif tradfi:
            types[s["symbol"]] = ut if ut not in ("COIN", "PREMARKET") else "TRADFI"
        else:
            types[s["symbol"]] = "COIN" if ut in ("COIN", "PREMARKET") else ut
    return filters, types


class BinanceBroker(Broker):
    def __init__(self, client: BinanceUM, mode: str = "live", fee: float = 0.0005):
        self.c, self.mode, self.fee = client, mode, fee
        self._filters: dict[str, Filters] = {}
        self._types: dict[str, str] = {}
        self._t0 = int(time.time() * 1000)

    @property
    def funding_paid(self) -> float:
        """Funding neto pagado desde que arrancó el proceso (positivo = pagado), del historial de ingresos."""
        try:
            return -sum(float(x["income"]) for x in self.c.income("FUNDING_FEE", start_ms=self._t0))
        except Exception:
            return 0.0

    def load_filters(self) -> None:
        self._filters, self._types = exchange_meta(self.c)

    def tradable_crypto(self) -> set[str]:
        if not self._types:
            self.load_filters()
        return {s for s, t in self._types.items() if t == "COIN"}

    def symbol_types(self) -> dict[str, str]:
        if not self._types:
            self.load_filters()
        return dict(self._types)

    def equity(self) -> float:
        return float(self.c.account()["totalMarginBalance"])

    def positions(self) -> dict[str, Position]:
        out = {}
        for p in self.c.position_risk():
            q = float(p["positionAmt"])
            if q != 0.0:
                out[p["symbol"]] = Position(p["symbol"], q, float(p["entryPrice"]), float(p["markPrice"]))
        return out

    def marks(self, symbols: list[str]) -> dict[str, float]:
        want = set(symbols)
        return {x["symbol"]: float(x["markPrice"]) for x in self.c.premium_index() if x["symbol"] in want}

    def filters(self, symbol: str) -> Filters:
        if not self._filters:
            self.load_filters()
        return self._filters.get(symbol, Filters())

    def market_order(self, symbol: str, side: str, qty: float, reduce_only: bool = False, client_id: str = "") -> Fill | None:
        f = self.filters(symbol)
        q = abs(round_qty(qty, f.step))
        if q <= 0 or q < f.min_qty:
            return None
        try:
            r = self.c.new_order(symbol, side, q, reduce_only, client_id)
        except BinanceError as e:
            if e.status == 0 and client_id:                     # sin respuesta: la orden pudo haber entrado
                time.sleep(2.0)
                r = self.c.get_order(symbol, client_id)
            else:
                raise
        done = float(r.get("executedQty", 0.0))
        if done <= 0:
            return None
        px = float(r.get("avgPrice", 0.0)) or float(r.get("price", 0.0))
        return Fill(symbol, side, done, px, abs(done * px) * self.fee, 0.0, exch_id=str(r.get("orderId", "")))

    def doctor(self) -> list[tuple[str, bool, str]]:
        """Chequeos previos a operar. Devuelve [(nombre, ok, detalle)]."""
        out: list[tuple[str, bool, str]] = []

        def chk(name, fn):
            try:
                ok, detail = fn()
            except Exception as e:  # el diagnóstico nunca corta: informa
                ok, detail = False, str(e)[:200]
            out.append((name, ok, detail))

        chk("conexión y reloj", lambda: (True, f"desfase {self.c.sync_time()} ms"))
        if self.mode == "live":
            def perms():
                r = self.c.api_restrictions()
                bad = [k for k in ("enableWithdrawals", "enableInternalTransfer", "permitsUniversalTransfer") if r.get(k)]
                ok = not bad and bool(r.get("enableFutures")) and bool(r.get("ipRestrict"))
                why = (f"PELIGRO, permisos de más: {bad}. " if bad else "") + ("" if r.get("enableFutures") else "falta permiso de futuros. ") \
                    + ("" if r.get("ipRestrict") else "sin lista blanca de IP. ")
                return ok, why or "sin retiros, futuros habilitado, IP restringida"
            chk("permisos de la clave", perms)
        chk("modo de posición (one-way)", lambda: ((not self.c.position_mode_dual()), "hedge mode apagado" if not self.c.position_mode_dual() else "apagá el hedge mode"))
        chk("saldo", lambda: (True, f"margen total {float(self.c.account()['totalMarginBalance']):.2f} USDT"))
        fee = lambda r: f"maker {float(r['makerCommissionRate']) * 100:.4f} %  taker {float(r['takerCommissionRate']) * 100:.4f} %"
        chk("comisión BTCUSDT", lambda: (True, fee(self.c.commission_rate("BTCUSDT"))))

        def tradfi():                                       # informativo: el sistema no opera TradFi y el símbolo puede no existir en testnet
            try:
                return True, fee(self.c.commission_rate("QQQUSDT"))
            except Exception as e:
                return True, f"no disponible acá ({str(e)[:80]})"
        chk("comisión QQQUSDT (informativo)", tradfi)
        return out
