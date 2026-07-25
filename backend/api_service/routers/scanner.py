# Market Scanner — scans NSE/BSE stocks for BUY/SELL signals
# Supports curated list (~70) or full NSE list (~2000+) with background polling progress
import json
import logging
import time
import threading
import uuid
from fastapi import APIRouter, Query, HTTPException
import yfinance as yf
import pandas as pd
import numpy as np
from indicators import calculate_all_indicators

logger = logging.getLogger(__name__)
router = APIRouter()

# Simple in-memory cache (5 min TTL)
_scan_cache = {"data": None, "ts": 0, "cap": "ALL"}
SCAN_CACHE_TTL = 300

# Batch size for full NSE scan
BATCH_SIZE = 50

# Background scan tasks: scan_id -> {status, scanned, total, batch, total_batches, data, error}
_scan_tasks: dict[str, dict] = {}

# ============================================
# Curated stock list (legacy — ~70 stocks)
# ============================================
CURATED_STOCKS = {
    "RELIANCE.NS": ("Reliance Industries", "LARGECAP"),
    "TCS.NS": ("Tata Consultancy Services", "LARGECAP"),
    "HDFCBANK.NS": ("HDFC Bank", "LARGECAP"),
    "INFY.NS": ("Infosys", "LARGECAP"),
    "ICICIBANK.NS": ("ICICI Bank", "LARGECAP"),
    "HINDUNILVR.NS": ("Hindustan Unilever", "LARGECAP"),
    "ITC.NS": ("ITC", "LARGECAP"),
    "SBIN.NS": ("State Bank of India", "LARGECAP"),
    "BHARTIARTL.NS": ("Bharti Airtel", "LARGECAP"),
    "KOTAKBANK.NS": ("Kotak Mahindra Bank", "LARGECAP"),
    "LT.NS": ("Larsen & Toubro", "LARGECAP"),
    "AXISBANK.NS": ("Axis Bank", "LARGECAP"),
    "ASIANPAINT.NS": ("Asian Paints", "LARGECAP"),
    "HCLTECH.NS": ("HCL Technologies", "LARGECAP"),
    "SUNPHARMA.NS": ("Sun Pharma", "LARGECAP"),
    "TATAMOTORS.NS": ("Tata Motors", "LARGECAP"),
    "WIPRO.NS": ("Wipro", "LARGECAP"),
    "ULTRACEMCO.NS": ("UltraTech Cement", "LARGECAP"),
    "ONGC.NS": ("ONGC", "LARGECAP"),
    "NTPC.NS": ("NTPC", "LARGECAP"),
    "POWERGRID.NS": ("Power Grid Corp", "LARGECAP"),
    "TITAN.NS": ("Titan Company", "LARGECAP"),
    "BAJFINANCE.NS": ("Bajaj Finance", "LARGECAP"),
    "MARUTI.NS": ("Maruti Suzuki", "LARGECAP"),
    "TATASTEEL.NS": ("Tata Steel", "LARGECAP"),
    "ADANIENT.NS": ("Adani Enterprises", "LARGECAP"),
    "ADANIPORTS.NS": ("Adani Ports", "LARGECAP"),
    "JSWSTEEL.NS": ("JSW Steel", "LARGECAP"),
    "COALINDIA.NS": ("Coal India", "LARGECAP"),
    "LICI.NS": ("Life Insurance Corp", "LARGECAP"),
    "DRREDDY.NS": ("Dr. Reddy's Labs", "MIDCAP"),
    "CIPLA.NS": ("Cipla", "MIDCAP"),
    "DIVISLAB.NS": ("Divi's Labs", "MIDCAP"),
    "EICHERMOT.NS": ("Eicher Motors", "MIDCAP"),
    "HEROMOTOCO.NS": ("Hero MotoCorp", "MIDCAP"),
    "BAJAJFINSV.NS": ("Bajaj Finserv", "MIDCAP"),
    "TECHM.NS": ("Tech Mahindra", "MIDCAP"),
    "BRITANNIA.NS": ("Britannia Industries", "MIDCAP"),
    "NESTLEIND.NS": ("Nestle India", "MIDCAP"),
    "INDUSINDBK.NS": ("IndusInd Bank", "MIDCAP"),
    "APOLLOHOSP.NS": ("Apollo Hospitals", "MIDCAP"),
    "TATACONSUM.NS": ("Tata Consumer", "MIDCAP"),
    "HINDALCO.NS": ("Hindalco", "MIDCAP"),
    "GRASIM.NS": ("Grasim Industries", "MIDCAP"),
    "BPCL.NS": ("BPCL", "MIDCAP"),
    "HAVELLS.NS": ("Havells India", "MIDCAP"),
    "DABUR.NS": ("Dabur India", "MIDCAP"),
    "PIDILITIND.NS": ("Pidilite Industries", "MIDCAP"),
    "MARICO.NS": ("Marico", "MIDCAP"),
    "GODREJCP.NS": ("Godrej Consumer", "MIDCAP"),
    "PFC.NS": ("Power Finance Corp", "MIDCAP"),
    "RECLTD.NS": ("REC Ltd", "MIDCAP"),
    "BANKBARODA.NS": ("Bank of Baroda", "MIDCAP"),
    "PNB.NS": ("Punjab National Bank", "MIDCAP"),
    "CANBK.NS": ("Canara Bank", "MIDCAP"),
    "ZOMATO.NS": ("Zomato", "MIDCAP"),
    "TRENT.NS": ("Trent Ltd", "MIDCAP"),
    "MOTHERSON.NS": ("Motherson Sumi", "MIDCAP"),
    "IDFCFIRSTB.NS": ("IDFC First Bank", "SMALLCAP"),
    "JUBLFOOD.NS": ("Jubilant Foodworks", "SMALLCAP"),
    "DEEPAKNTR.NS": ("Deepak Nitrite", "SMALLCAP"),
    "DIXON.NS": ("Dixon Technologies", "SMALLCAP"),
    "VOLTAS.NS": ("Voltas", "SMALLCAP"),
    "BALKRISIND.NS": ("Balkrishna Industries", "SMALLCAP"),
    "POLYCAB.NS": ("Polycab India", "SMALLCAP"),
    "ASTRAL.NS": ("Astral Ltd", "SMALLCAP"),
    "IRCTC.NS": ("IRCTC", "SMALLCAP"),
    "COLPAL.NS": ("Colgate-Palmolive", "SMALLCAP"),
    "BERGEPAINT.NS": ("Berger Paints", "SMALLCAP"),
    "ACC.NS": ("ACC", "SMALLCAP"),
    "AMBUJACEM.NS": ("Ambuja Cements", "SMALLCAP"),
}


def _compute_signal(rsi, macd_val, macd_sig, prev_macd, prev_sig, price, sma_20, sma_50):
    """Compute BUY/SELL/HOLD signal + reasons from indicators."""
    signal = "HOLD"
    reasons = []

    if rsi is not None:
        if rsi < 30:
            signal = "BUY"
            reasons.append(f"RSI oversold ({rsi:.1f})")
        elif rsi < 35:
            reasons.append(f"RSI near oversold ({rsi:.1f})")
        elif rsi > 70:
            signal = "SELL"
            reasons.append(f"RSI overbought ({rsi:.1f})")

    if macd_val is not None and macd_sig is not None and prev_macd is not None and prev_sig is not None:
        if prev_macd <= prev_sig and macd_val > macd_sig:
            if signal != "SELL":
                signal = "BUY"
            reasons.append("MACD bullish crossover")
        elif prev_macd >= prev_sig and macd_val < macd_sig:
            if signal != "BUY":
                signal = "SELL"
            reasons.append("MACD bearish crossover")

    if sma_20 is not None and sma_50 is not None and price is not None:
        if price > sma_20 > sma_50:
            reasons.append("Price above SMA20 > SMA50 (uptrend)")
            if signal == "HOLD":
                signal = "BUY"
        elif price < sma_20 < sma_50:
            reasons.append("Price below SMA20 < SMA50 (downtrend)")
            if signal == "HOLD":
                signal = "SELL"

    confidence = 50.0
    if signal == "BUY":
        if rsi and rsi < 30:
            confidence += 20
        if any("MACD bullish" in r for r in reasons):
            confidence += 15
        if sma_20 and price and price > sma_20:
            confidence += 10
    elif signal == "SELL":
        if rsi and rsi > 70:
            confidence += 20
        if any("MACD bearish" in r for r in reasons):
            confidence += 15
    else:
        confidence = 40

    return signal, round(min(confidence, 99), 1), reasons


def _scan_batch(tickers: list[str]) -> dict[str, dict]:
    """Batch download 3mo history for all tickers, compute indicators, return signals."""
    raw = yf.download(
        tickers,
        period="3mo",
        interval="1d",
        threads=True,
        progress=False,
        auto_adjust=True,
    )

    results = {}

    for ticker in tickers:
        try:
            if len(tickers) == 1:
                df = raw.copy()
            else:
                try:
                    df = raw.xs(ticker, level=1, axis=1).copy()
                except KeyError:
                    continue

            if df.empty or len(df) < 20:
                continue

            needed = ["Open", "High", "Low", "Close", "Volume"]
            if not all(c in df.columns for c in needed):
                continue
            df = df[needed].copy()
            df.dropna(inplace=True)

            if len(df) < 20:
                continue

            price = round(float(df["Close"].iloc[-1]), 2)
            prev_close = float(df["Close"].iloc[-2])
            change_pct = round(((price - prev_close) / prev_close) * 100, 2)

            df = calculate_all_indicators(df)
            latest = df.iloc[-1]
            prev = df.iloc[-2]

            rsi = float(latest["RSI_14"]) if pd.notna(latest.get("RSI_14")) else None
            macd_val = float(latest["MACD"]) if pd.notna(latest.get("MACD")) else None
            macd_sig = float(latest["MACD_Signal"]) if pd.notna(latest.get("MACD_Signal")) else None
            sma_20 = float(latest["SMA_20"]) if pd.notna(latest.get("SMA_20")) else None
            sma_50 = float(latest["SMA_50"]) if pd.notna(latest.get("SMA_50")) else None
            volume = int(latest["Volume"]) if pd.notna(latest.get("Volume")) else 0
            prev_macd = float(prev["MACD"]) if pd.notna(prev.get("MACD")) else None
            prev_sig = float(prev["MACD_Signal"]) if pd.notna(prev.get("MACD_Signal")) else None

            signal, confidence, reasons = _compute_signal(
                rsi, macd_val, macd_sig, prev_macd, prev_sig, price, sma_20, sma_50
            )

            # Look up name/cap from curated or use symbol
            curated = CURATED_STOCKS.get(ticker)
            if curated:
                name, cap = curated
            else:
                name = ticker.replace(".NS", "").replace(".BO", "")
                cap = ""

            results[ticker] = {
                "ticker": ticker,
                "name": name,
                "exchange": "NSE" if ticker.endswith(".NS") else "BSE",
                "market_cap": cap,
                "price": price,
                "change_pct": change_pct,
                "rsi": round(rsi, 1) if rsi else None,
                "macd": round(macd_val, 2) if macd_val else None,
                "macd_signal": round(macd_sig, 2) if macd_sig else None,
                "sma_20": round(sma_20, 2) if sma_20 else None,
                "sma_50": round(sma_50, 2) if sma_50 else None,
                "volume": volume,
                "signal": signal,
                "confidence": confidence,
                "reasons": reasons,
            }

        except Exception as e:
            logger.warning(f"Scan failed for {ticker}: {e}")

    return results


def _build_stock_list(source: str, cap: str) -> list[str]:
    """Build list of tickers to scan based on source and cap filter."""
    if source == "nse-all":
        from nse_stocks import get_nse_stocks
        stocks = get_nse_stocks()
        tickers = [f"{s['symbol']}.NS" for s in stocks]
    else:
        # Curated list
        cap_upper = cap.upper()
        if cap_upper in ("LARGECAP", "MIDCAP", "SMALLCAP"):
            tickers = [t for t, (_, c) in CURATED_STOCKS.items() if c == cap_upper]
        else:
            tickers = list(CURATED_STOCKS.keys())

    return tickers


def _format_sse(event: str, data: dict) -> str:
    """Format a Server-Sent Event."""
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


def _run_background_scan(scan_id: str, tickers: list[str], source: str, cap: str):
    """Run scan in background thread, updating _scan_tasks for polling."""
    task = _scan_tasks[scan_id]
    total = len(tickers)
    batches = [tickers[i:i + BATCH_SIZE] for i in range(0, len(tickers), BATCH_SIZE)]
    all_results = {}
    scanned = 0

    for i, batch in enumerate(batches):
        try:
            batch_results = _scan_batch(batch)
            all_results.update(batch_results)
            scanned += len(batch)
            task["scanned"] = scanned
            task["batch"] = i + 1
        except Exception as e:
            scanned += len(batch)
            task["scanned"] = scanned
            task["batch"] = i + 1
            task["error"] = str(e)

    # Build final result
    stocks = list(all_results.values())
    order = {"BUY": 0, "HOLD": 1, "SELL": 2}
    stocks.sort(key=lambda x: (order.get(x["signal"], 1), -x["confidence"]))

    buy_count = sum(1 for s in stocks if s["signal"] == "BUY")
    sell_count = sum(1 for s in stocks if s["signal"] == "SELL")
    hold_count = sum(1 for s in stocks if s["signal"] == "HOLD")

    task["data"] = {
        "total_scanned": len(stocks),
        "summary": {"buy": buy_count, "hold": hold_count, "sell": sell_count},
        "stocks": stocks,
    }
    task["status"] = "complete"

    if source == "curated":
        _scan_cache["data"] = task["data"]
        _scan_cache["ts"] = time.time()
        _scan_cache["cap"] = cap


@router.get("")
def scan_market(
    force: bool = Query(False, description="Force re-scan, bypass cache"),
    cap: str = Query("ALL", description="Market cap filter: ALL, LARGECAP, MIDCAP, SMALLCAP"),
    source: str = Query("curated", description="Stock source: curated (~70) or nse-all (full NSE list)"),
):
    """Scan NSE/BSE stocks for BUY/SELL signals. Results cached for 5 minutes."""
    now = time.time()

    # For curated list, use cache
    if source == "curated" and not force and _scan_cache["data"] and _scan_cache.get("cap") == cap and (now - _scan_cache["ts"]) < SCAN_CACHE_TTL:
        return _scan_cache["data"]

    tickers = _build_stock_list(source, cap)
    results = _scan_batch(tickers)

    stocks = list(results.values())
    order = {"BUY": 0, "HOLD": 1, "SELL": 2}
    stocks.sort(key=lambda x: (order.get(x["signal"], 1), -x["confidence"]))

    buy_count = sum(1 for s in stocks if s["signal"] == "BUY")
    sell_count = sum(1 for s in stocks if s["signal"] == "SELL")
    hold_count = sum(1 for s in stocks if s["signal"] == "HOLD")

    data = {
        "total_scanned": len(stocks),
        "summary": {"buy": buy_count, "hold": hold_count, "sell": sell_count},
        "stocks": stocks,
    }

    if source == "curated":
        _scan_cache["data"] = data
        _scan_cache["ts"] = now
        _scan_cache["cap"] = cap

    return data


@router.get("/stocks")
def list_all_stocks():
    """Get full NSE stock list for search/display. Cached 24h."""
    from nse_stocks import get_nse_stocks
    stocks = get_nse_stocks()
    return {
        "total": len(stocks),
        "stocks": stocks,
    }


@router.post("/start")
def start_scan(
    cap: str = Query("ALL"),
    source: str = Query("nse-all"),
):
    """Start a background scan. Returns scan_id to poll for progress."""
    scan_id = str(uuid.uuid4())[:8]
    tickers = _build_stock_list(source, cap)
    total = len(tickers)

    _scan_tasks[scan_id] = {
        "status": "scanning",
        "scanned": 0,
        "total": total,
        "batch": 0,
        "total_batches": (total + BATCH_SIZE - 1) // BATCH_SIZE,
        "data": None,
        "error": None,
    }

    t = threading.Thread(target=_run_background_scan, args=(scan_id, tickers, source, cap), daemon=True)
    t.start()

    return {"scan_id": scan_id, "total": total}


@router.get("/status/{scan_id}")
def scan_status(scan_id: str):
    """Poll scan progress."""
    task = _scan_tasks.get(scan_id)
    if not task:
        raise HTTPException(404, "Scan not found")

    return {
        "status": task["status"],
        "scanned": task["scanned"],
        "total": task["total"],
        "batch": task["batch"],
        "total_batches": task["total_batches"],
    }


@router.get("/result/{scan_id}")
def scan_result(scan_id: str):
    """Get completed scan results."""
    task = _scan_tasks.get(scan_id)
    if not task:
        raise HTTPException(404, "Scan not found")
    if task["status"] != "complete":
        raise HTTPException(400, "Scan not complete yet")
    return task["data"]


@router.get("/{ticker}")
def scan_single(ticker: str):
    """Scan a single stock by ticker."""
    results = _scan_batch([ticker])
    if ticker in results:
        return results[ticker]
    return {"error": f"Could not scan {ticker}"}
