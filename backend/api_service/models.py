# Step 4: SQLAlchemy ORM models — stocks, alerts, predictions, reports
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Boolean, Text, ForeignKey, JSON
)
from sqlalchemy.orm import relationship
from database import Base


class Stock(Base):
    """Watchlist stock — user-configured stocks to monitor."""
    __tablename__ = "stocks"

    id = Column(Integer, primary_key=True, index=True)
    ticker = Column(String(20), unique=True, nullable=False, index=True)
    name = Column(String(100), nullable=True)
    exchange = Column(String(10), default="NSE")  # NSE or BSE
    is_active = Column(Boolean, default=True)
    added_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    prices = relationship("StockPrice", back_populates="stock", cascade="all, delete-orphan")
    alert_config = relationship("AlertConfig", back_populates="stock", uselist=False, cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="stock", cascade="all, delete-orphan")
    predictions = relationship("Prediction", back_populates="stock", cascade="all, delete-orphan")
    holdings = relationship("Holding", back_populates="stock", cascade="all, delete-orphan")


class StockPrice(Base):
    """Historical daily OHLCV price data for each stock."""
    __tablename__ = "stock_prices"

    id = Column(Integer, primary_key=True, index=True)
    stock_id = Column(Integer, ForeignKey("stocks.id"), nullable=False)
    date = Column(DateTime, nullable=False)
    open = Column(Float, nullable=False)
    high = Column(Float, nullable=False)
    low = Column(Float, nullable=False)
    close = Column(Float, nullable=False)
    volume = Column(Integer, default=0)

    # Technical indicators (computed and stored)
    rsi = Column(Float, nullable=True)
    macd = Column(Float, nullable=True)
    macd_signal = Column(Float, nullable=True)
    macd_histogram = Column(Float, nullable=True)
    sma_20 = Column(Float, nullable=True)
    sma_50 = Column(Float, nullable=True)
    bb_upper = Column(Float, nullable=True)
    bb_lower = Column(Float, nullable=True)

    stock = relationship("Stock", back_populates="prices")

    class Meta:
        unique_together = ("stock_id", "date")


class AlertConfig(Base):
    """Per-stock alert threshold configuration."""
    __tablename__ = "alert_configs"

    id = Column(Integer, primary_key=True, index=True)
    stock_id = Column(Integer, ForeignKey("stocks.id"), unique=True, nullable=False)
    rsi_overbought = Column(Float, default=70.0)
    rsi_oversold = Column(Float, default=30.0)
    macd_enabled = Column(Boolean, default=True)
    price_drop_pct = Column(Float, default=2.0)
    price_rise_pct = Column(Float, default=3.0)
    is_active = Column(Boolean, default=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    stock = relationship("Stock", back_populates="alert_config")


class Alert(Base):
    """Alert history — each triggered alert is logged here."""
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    stock_id = Column(Integer, ForeignKey("stocks.id"), nullable=False)
    alert_type = Column(String(50), nullable=False)  # rsi_overbought, rsi_oversold, macd_bullish, macd_bearish, price_drop, price_rise
    message = Column(Text, nullable=False)
    indicator_value = Column(Float, nullable=True)
    price_at_alert = Column(Float, nullable=True)
    sent = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    stock = relationship("Stock", back_populates="alerts")


class Prediction(Base):
    """ML prediction history — BUY/SELL signals with confidence."""
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, index=True)
    stock_id = Column(Integer, ForeignKey("stocks.id"), nullable=False)
    signal = Column(String(10), nullable=False)  # BUY, SELL, HOLD
    confidence = Column(Float, nullable=False)  # 0-100%
    predicted_price = Column(Float, nullable=True)
    current_price = Column(Float, nullable=True)
    model_name = Column(String(50), default="ensemble")
    features_used = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    stock = relationship("Stock", back_populates="predictions")


class DailyReport(Base):
    """Daily market reports — generated after market close."""
    __tablename__ = "daily_reports"

    id = Column(Integer, primary_key=True, index=True)
    report_date = Column(DateTime, unique=True, nullable=False)
    report_data = Column(JSON, nullable=False)
    sent_to_telegram = Column(Boolean, default=False)
    sent_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Holding(Base):
    """Stock holdings — tracks shares owned, buy price, and P&L."""
    __tablename__ = "holdings"

    id = Column(Integer, primary_key=True, index=True)
    stock_id = Column(Integer, ForeignKey("stocks.id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    avg_buy_price = Column(Float, nullable=False)
    buy_date = Column(DateTime, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    stock = relationship("Stock", back_populates="holdings")
