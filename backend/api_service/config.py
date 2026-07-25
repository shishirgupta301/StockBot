# Step 4: Configuration — loads all settings from .env file
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root (two levels up from this file)
load_dotenv(Path(__file__).resolve().parent.parent.parent / '.env')


class Settings:
    """Application settings loaded from environment variables."""

    # Server
    FASTAPI_HOST: str = os.getenv("FASTAPI_HOST", "0.0.0.0")
    FASTAPI_PORT: int = int(os.getenv("FASTAPI_PORT", "8001"))
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./stockbot.db")

    # Yahoo Finance — default Indian NSE stocks
    DEFAULT_WATCHLIST: list[str] = os.getenv(
        "DEFAULT_WATCHLIST",
        "RELIANCE.NS,TCS.NS,INFY.NS,HDFCBANK.NS,ICICIBANK.NS"
    ).split(",")

    # Technical Indicator Thresholds
    RSI_OVERBOUGHT: float = float(os.getenv("RSI_OVERBOUGHT", "70"))
    RSI_OVERSOLD: float = float(os.getenv("RSI_OVERSOLD", "30"))
    MACD_ENABLED: bool = os.getenv("MACD_ENABLED", "true").lower() == "true"
    PRICE_DROP_THRESHOLD: float = float(os.getenv("PRICE_DROP_THRESHOLD", "2.0"))
    PRICE_RISE_THRESHOLD: float = float(os.getenv("PRICE_RISE_THRESHOLD", "3.0"))

    # Scheduling (IST market hours)
    POLL_INTERVAL_MINUTES: int = int(os.getenv("POLL_INTERVAL_MINUTES", "5"))
    MARKET_OPEN_HOUR: int = int(os.getenv("MARKET_OPEN_HOUR", "9"))
    MARKET_OPEN_MINUTE: int = int(os.getenv("MARKET_OPEN_MINUTE", "15"))
    MARKET_CLOSE_HOUR: int = int(os.getenv("MARKET_CLOSE_HOUR", "15"))
    MARKET_CLOSE_MINUTE: int = int(os.getenv("MARKET_CLOSE_MINUTE", "30"))

    # Telegram Bot
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_CHAT_ID: str = os.getenv("TELEGRAM_CHAT_ID", "")

    # ML Prediction
    MODEL_LOOKBACK_MONTHS: int = int(os.getenv("MODEL_LOOKBACK_MONTHS", "24"))
    PREDICTION_CONFIDENCE_THRESHOLD: float = float(
        os.getenv("PREDICTION_CONFIDENCE_THRESHOLD", "60")
    )


settings = Settings()
