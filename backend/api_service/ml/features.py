# Step 8: Feature engineering — creates 21+ technical features for ML models
import numpy as np
import pandas as pd
from indicators import calculate_all_indicators


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Create ML features from raw OHLCV data + technical indicators.

    Features (21+):
    - Price: Open, High, Low, Close, Volume
    - Moving Averages: SMA_20, SMA_50, EMA_12, EMA_26
    - Momentum: RSI_14, MACD, MACD_Signal, MACD_Hist
    - Volatility: BB_Upper, BB_Lower, BB_Width, ATR_14, Volatility_20
    - Volume: OBV
    - Returns: Daily_Return, High_Low_Ratio, Close_Open_Ratio
    """
    df = df.copy()

    # Calculate all technical indicators first
    df = calculate_all_indicators(df)

    # Derived features
    df["BB_Width"] = (df["BB_Upper"] - df["BB_Lower"]) / df["BB_Middle"]
    df["High_Low_Ratio"] = df["High"] / df["Low"]
    df["Close_Open_Ratio"] = df["Close"] / df["Open"]

    # Lag features (previous day values for pattern detection)
    df["RSI_14_prev"] = df["RSI_14"].shift(1)
    df["MACD_Hist_prev"] = df["MACD_Hist"].shift(1)
    df["Volume_SMA_20"] = df["Volume"].rolling(20).mean()
    df["Volume_Ratio"] = df["Volume"] / df["Volume_SMA_20"]

    # Drop rows with NaN values (from indicator warmup period)
    df.dropna(inplace=True)

    return df


def get_feature_columns() -> list[str]:
    """Return the list of feature column names used by ML models."""
    return [
        "Open", "High", "Low", "Close", "Volume",
        "SMA_20", "SMA_50", "EMA_12", "EMA_26",
        "RSI_14", "MACD", "MACD_Signal", "MACD_Hist",
        "BB_Upper", "BB_Lower", "BB_Width",
        "ATR_14", "Volatility_20",
        "OBV", "Daily_Return",
        "High_Low_Ratio", "Close_Open_Ratio",
        "Volume_Ratio",
    ]


def create_labels(df: pd.DataFrame, horizon: int = 1) -> pd.Series:
    """
    Create binary labels for classification.

    Label = 1 (BUY) if price goes UP after 'horizon' days
    Label = 0 (SELL) if price goes DOWN or stays same

    Returns Series of 0s and 1s.
    """
    future_return = df["Close"].shift(-horizon) / df["Close"] - 1
    labels = (future_return > 0).astype(int)
    return labels
