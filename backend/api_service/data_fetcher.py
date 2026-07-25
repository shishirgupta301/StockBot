# Step 5: Yahoo Finance data fetcher — pulls OHLCV data for Indian NSE/BSE stocks
import time
import logging
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional

logger = logging.getLogger(__name__)


def fetch_stock_history(
    ticker: str,
    period: str = "6mo",
    interval: str = "1d",
) -> Optional[pd.DataFrame]:
    """
    Fetch historical OHLCV data for a stock from Yahoo Finance.

    Args:
        ticker: Stock ticker (e.g., 'RELIANCE.NS' for NSE)
        period: Data period ('1d', '5d', '1mo', '3mo', '6mo', '1y', '2y')
        interval: Data interval ('1m', '5m', '15m', '1h', '1d')

    Returns:
        DataFrame with columns: Open, High, Low, Close, Volume
        Returns None if fetch fails.
    """
    try:
        stock = yf.Ticker(ticker)
        df = stock.history(period=period, interval=interval)

        if df.empty:
            logger.warning(f"No data returned for {ticker}")
            return None

        # Clean up — keep only OHLCV columns
        df = df[["Open", "High", "Low", "Close", "Volume"]].copy()
        df.index.name = "Date"
        df.dropna(inplace=True)

        logger.info(f"Fetched {len(df)} rows for {ticker}")
        return df

    except Exception as e:
        logger.error(f"Failed to fetch data for {ticker}: {e}")
        return None


def fetch_current_price(ticker: str) -> Optional[dict]:
    """
    Fetch current/recent price data for a single stock.

    Returns dict with: ticker, price, change, change_pct, volume, market_cap
    Returns None if fetch fails.
    """
    try:
        stock = yf.Ticker(ticker)
        info = stock.info

        current_price = info.get("currentPrice") or info.get("regularMarketPrice")
        previous_close = info.get("previousClose")

        if not current_price:
            return None

        change = round(current_price - previous_close, 2) if previous_close else 0
        change_pct = round((change / previous_close) * 100, 2) if previous_close else 0

        return {
            "ticker": ticker,
            "name": info.get("shortName", ticker),
            "price": round(current_price, 2),
            "change": change,
            "change_pct": change_pct,
            "volume": info.get("volume", 0),
            "market_cap": info.get("marketCap", 0),
            "pe_ratio": info.get("trailingPE"),
            "fifty_two_week_high": info.get("fiftyTwoWeekHigh"),
            "fifty_two_week_low": info.get("fiftyTwoWeekLow"),
        }

    except Exception as e:
        logger.error(f"Failed to fetch current price for {ticker}: {e}")
        return None


def batch_fetch(tickers: list[str], period: str = "6mo") -> dict[str, pd.DataFrame]:
    """
    Batch fetch historical data for multiple tickers.
    Uses yfinance download() for efficiency.

    Returns dict mapping ticker -> DataFrame
    """
    try:
        data = yf.download(
            tickers,
            period=period,
            interval="1d",
            threads=True,
            progress=False,
            auto_adjust=True,
        )

        result = {}
        if len(tickers) == 1:
            # Single ticker returns flat DataFrame
            if not data.empty:
                result[tickers[0]] = data[["Open", "High", "Low", "Close", "Volume"]].dropna()
        else:
            # Multiple tickers returns MultiIndex columns
            for ticker in tickers:
                try:
                    ticker_data = data[ticker].dropna() if ticker in data.columns.get_level_values(0) else pd.DataFrame()
                    if not ticker_data.empty:
                        result[ticker] = ticker_data
                except (KeyError, TypeError):
                    logger.warning(f"No data in batch for {ticker}")

        logger.info(f"Batch fetched data for {len(result)}/{len(tickers)} tickers")
        return result

    except Exception as e:
        logger.error(f"Batch fetch failed: {e}")
        return {}
