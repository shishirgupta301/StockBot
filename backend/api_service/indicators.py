# Step 5: Technical indicators engine — RSI, MACD, Bollinger Bands, SMA/EMA
import numpy as np
import pandas as pd
from typing import Optional


def calculate_rsi(closes: pd.Series, period: int = 14) -> pd.Series:
    """
    Calculate Relative Strength Index (RSI).

    RSI > 70 → overbought (potential sell signal)
    RSI < 30 → oversold (potential buy signal)

    Formula: RSI = 100 - (100 / (1 + RS))
    where RS = avg_gain / avg_loss over 'period' days
    """
    delta = closes.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)

    avg_gain = gain.rolling(window=period, min_periods=period).mean()
    avg_loss = loss.rolling(window=period, min_periods=period).mean()

    # Use Wilder's smoothing for subsequent values
    for i in range(period, len(closes)):
        avg_gain.iloc[i] = (avg_gain.iloc[i - 1] * (period - 1) + gain.iloc[i]) / period
        avg_loss.iloc[i] = (avg_loss.iloc[i - 1] * (period - 1) + loss.iloc[i]) / period

    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    return rsi


def calculate_macd(
    closes: pd.Series,
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
) -> tuple[pd.Series, pd.Series, pd.Series]:
    """
    Calculate MACD (Moving Average Convergence Divergence).

    Returns:
        macd_line: Fast EMA - Slow EMA
        signal_line: EMA of MACD line
        histogram: MACD line - Signal line (divergence)

    MACD crossover above signal → bullish (buy)
    MACD crossover below signal → bearish (sell)
    """
    ema_fast = closes.ewm(span=fast, adjust=False).mean()
    ema_slow = closes.ewm(span=slow, adjust=False).mean()

    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal, adjust=False).mean()
    histogram = macd_line - signal_line

    return macd_line, signal_line, histogram


def calculate_bollinger_bands(
    closes: pd.Series,
    period: int = 20,
    num_std: float = 2.0,
) -> tuple[pd.Series, pd.Series, pd.Series]:
    """
    Calculate Bollinger Bands.

    Returns:
        upper: SMA + (num_std * standard_deviation)
        middle: SMA (20-day)
        lower: SMA - (num_std * standard_deviation)

    Price touching upper band → potential overbought
    Price touching lower band → potential oversold
    """
    middle = closes.rolling(window=period).mean()
    std_dev = closes.rolling(window=period).std()

    upper = middle + (num_std * std_dev)
    lower = middle - (num_std * std_dev)

    return upper, middle, lower


def calculate_sma(closes: pd.Series, period: int) -> pd.Series:
    """Calculate Simple Moving Average."""
    return closes.rolling(window=period).mean()


def calculate_ema(closes: pd.Series, period: int) -> pd.Series:
    """Calculate Exponential Moving Average."""
    return closes.ewm(span=period, adjust=False).mean()


def calculate_atr(
    highs: pd.Series,
    lows: pd.Series,
    closes: pd.Series,
    period: int = 14,
) -> pd.Series:
    """Calculate Average True Range (ATR) — volatility indicator."""
    prev_close = closes.shift(1)
    tr1 = highs - lows
    tr2 = (highs - prev_close).abs()
    tr3 = (lows - prev_close).abs()
    true_range = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    return true_range.rolling(window=period).mean()


def calculate_obv(closes: pd.Series, volumes: pd.Series) -> pd.Series:
    """Calculate On-Balance Volume (OBV) — volume momentum indicator."""
    obv = pd.Series(0.0, index=closes.index)
    for i in range(1, len(closes)):
        if closes.iloc[i] > closes.iloc[i - 1]:
            obv.iloc[i] = obv.iloc[i - 1] + volumes.iloc[i]
        elif closes.iloc[i] < closes.iloc[i - 1]:
            obv.iloc[i] = obv.iloc[i - 1] - volumes.iloc[i]
        else:
            obv.iloc[i] = obv.iloc[i - 1]
    return obv


def calculate_all_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate all technical indicators and add them as columns.

    Expects DataFrame with columns: Open, High, Low, Close, Volume
    Returns DataFrame with added indicator columns.
    """
    df = df.copy()

    # RSI
    df["RSI_14"] = calculate_rsi(df["Close"], period=14)

    # MACD
    df["MACD"], df["MACD_Signal"], df["MACD_Hist"] = calculate_macd(df["Close"])

    # Bollinger Bands
    df["BB_Upper"], df["BB_Middle"], df["BB_Lower"] = calculate_bollinger_bands(df["Close"])

    # Moving Averages
    df["SMA_20"] = calculate_sma(df["Close"], period=20)
    df["SMA_50"] = calculate_sma(df["Close"], period=50)
    df["EMA_12"] = calculate_ema(df["Close"], period=12)
    df["EMA_26"] = calculate_ema(df["Close"], period=26)

    # ATR (volatility)
    df["ATR_14"] = calculate_atr(df["High"], df["Low"], df["Close"], period=14)

    # OBV (volume)
    df["OBV"] = calculate_obv(df["Close"], df["Volume"])

    # Daily returns
    df["Daily_Return"] = df["Close"].pct_change()
    df["Volatility_20"] = df["Daily_Return"].rolling(window=20).std()

    return df
