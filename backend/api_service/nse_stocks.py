# NSE India stock list — uses nsetools for stock codes (works from any IP)
import logging
import time
import json
from pathlib import Path

logger = logging.getLogger(__name__)

_CACHE_DIR = Path("/app/db")
_CACHE_FILE = _CACHE_DIR / "nse_stocks.json"
_CACHE_TTL = 86400  # 24 hours

_nse_cache = {"data": None, "ts": 0}


def _load_from_disk() -> list[dict] | None:
    try:
        if _CACHE_FILE.exists():
            data = json.loads(_CACHE_FILE.read_text())
            if time.time() - data.get("ts", 0) < _CACHE_TTL:
                return data["stocks"]
    except Exception:
        pass
    return None


def _save_to_disk(stocks: list[dict]):
    try:
        _CACHE_DIR.mkdir(parents=True, exist_ok=True)
        _CACHE_FILE.write_text(json.dumps({"stocks": stocks, "ts": time.time()}))
    except Exception as e:
        logger.warning(f"Failed to save NSE stock list: {e}")


def get_nse_stocks(force_refresh: bool = False) -> list[dict]:
    """
    Get all NSE listed equity stock codes.
    Returns list of {symbol, name} where name = symbol (resolved from yfinance later if needed).
    Cached in memory (1hr) and on disk (24hr).
    """
    now = time.time()

    if not force_refresh and _nse_cache["data"] and (now - _nse_cache["ts"]) < 3600:
        return _nse_cache["data"]

    if not force_refresh:
        cached = _load_from_disk()
        if cached:
            _nse_cache["data"] = cached
            _nse_cache["ts"] = now
            return cached

    # Fetch fresh — get_stock_codes() returns all NSE codes without hitting blocked APIs
    try:
        from nsetools import Nse
        nse = Nse()
        codes = nse.get_stock_codes()

        # Filter to likely EQ-series stocks (skip indices, ETFs, etc.)
        # NSE EQ codes are typically uppercase alphanumeric
        stocks = []
        for code in codes:
            if not code or not code.isupper():
                continue
            # Skip known non-equity patterns
            if any(code.startswith(p) for p in ("NIFTY", "BANKNIFTY", "INDIAVIX")):
                continue
            stocks.append({"symbol": code, "name": code})

        logger.info(f"Fetched {len(stocks)} NSE stock codes")

    except Exception as e:
        logger.error(f"Failed to get NSE codes: {e}")
        stocks = []

    if stocks:
        _nse_cache["data"] = stocks
        _nse_cache["ts"] = now
        _save_to_disk(stocks)
    else:
        if _nse_cache["data"]:
            stocks = _nse_cache["data"]
        elif _load_from_disk():
            stocks = _load_from_disk()
            _nse_cache["data"] = stocks
            _nse_cache["ts"] = now

    return stocks
