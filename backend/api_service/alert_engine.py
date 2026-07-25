# Step 6: Alert engine — evaluates stock indicators and triggers Telegram alerts
import logging
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from models import Stock, StockPrice, AlertConfig, Alert
from config import settings

logger = logging.getLogger(__name__)

# Cooldown: don't repeat same alert type within 4 hours
ALERT_COOLDOWN_HOURS = 4


def is_alert_on_cooldown(db: Session, stock_id: int, alert_type: str) -> bool:
    """Check if a recent alert of this type was already sent within cooldown period."""
    cooldown_until = datetime.utcnow() - timedelta(hours=ALERT_COOLDOWN_HOURS)
    recent = (
        db.query(Alert)
        .filter(
            Alert.stock_id == stock_id,
            Alert.alert_type == alert_type,
            Alert.created_at >= cooldown_until,
        )
        .first()
    )
    return recent is not None


def create_alert(
    db: Session,
    stock_id: int,
    alert_type: str,
    message: str,
    indicator_value: float = None,
    price_at_alert: float = None,
) -> Alert:
    """Create and persist an alert record."""
    alert = Alert(
        stock_id=stock_id,
        alert_type=alert_type,
        message=message,
        indicator_value=indicator_value,
        price_at_alert=price_at_alert,
        sent=False,
    )
    db.add(alert)
    db.flush()
    return alert


def evaluate_stock(db: Session, stock: Stock, latest_price: StockPrice, config: AlertConfig):
    """
    Evaluate alert conditions for a single stock.

    Checks:
    1. RSI overbought/oversold
    2. MACD bullish/bearish crossover
    3. Price drop/rise thresholds
    """
    if not config or not config.is_active:
        return

    ticker = stock.ticker
    triggered = []

    # --- RSI Alerts ---
    if latest_price.rsi is not None:
        if latest_price.rsi >= config.rsi_overbought:
            if not is_alert_on_cooldown(db, stock.id, "rsi_overbought"):
                alert = create_alert(
                    db, stock.id, "rsi_overbought",
                    f"{ticker}: RSI at {latest_price.rsi:.1f} (overbought threshold: {config.rsi_overbought})",
                    indicator_value=latest_price.rsi,
                    price_at_alert=latest_price.close,
                )
                triggered.append(alert)

        elif latest_price.rsi <= config.rsi_oversold:
            if not is_alert_on_cooldown(db, stock.id, "rsi_oversold"):
                alert = create_alert(
                    db, stock.id, "rsi_oversold",
                    f"{ticker}: RSI at {latest_price.rsi:.1f} (oversold threshold: {config.rsi_oversold})",
                    indicator_value=latest_price.rsi,
                    price_at_alert=latest_price.close,
                )
                triggered.append(alert)

    # --- MACD Alerts ---
    if config.macd_enabled and latest_price.macd is not None and latest_price.macd_signal is not None:
        # Get previous day's MACD data
        prev_price = (
            db.query(StockPrice)
            .filter(StockPrice.stock_id == stock.id, StockPrice.date < latest_price.date)
            .order_by(StockPrice.date.desc())
            .first()
        )

        if prev_price and prev_price.macd is not None and prev_price.macd_signal is not None:
            # Bullish crossover: MACD crosses above signal
            if prev_price.macd <= prev_price.macd_signal and latest_price.macd > latest_price.macd_signal:
                if not is_alert_on_cooldown(db, stock.id, "macd_bullish"):
                    alert = create_alert(
                        db, stock.id, "macd_bullish",
                        f"{ticker}: MACD bullish crossover — MACD crossed above signal line",
                        indicator_value=latest_price.macd,
                        price_at_alert=latest_price.close,
                    )
                    triggered.append(alert)

            # Bearish crossover: MACD crosses below signal
            elif prev_price.macd >= prev_price.macd_signal and latest_price.macd < latest_price.macd_signal:
                if not is_alert_on_cooldown(db, stock.id, "macd_bearish"):
                    alert = create_alert(
                        db, stock.id, "macd_bearish",
                        f"{ticker}: MACD bearish crossover — MACD crossed below signal line",
                        indicator_value=latest_price.macd,
                        price_at_alert=latest_price.close,
                    )
                    triggered.append(alert)

    # --- Price Threshold Alerts ---
    prev_price = (
        db.query(StockPrice)
        .filter(StockPrice.stock_id == stock.id, StockPrice.date < latest_price.date)
        .order_by(StockPrice.date.desc())
        .first()
    )

    if prev_price and prev_price.close > 0:
        pct_change = ((latest_price.close - prev_price.close) / prev_price.close) * 100

        if pct_change <= -config.price_drop_pct:
            if not is_alert_on_cooldown(db, stock.id, "price_drop"):
                alert = create_alert(
                    db, stock.id, "price_drop",
                    f"{ticker}: Price dropped {pct_change:.2f}% (threshold: -{config.price_drop_pct}%)",
                    indicator_value=pct_change,
                    price_at_alert=latest_price.close,
                )
                triggered.append(alert)

        elif pct_change >= config.price_rise_pct:
            if not is_alert_on_cooldown(db, stock.id, "price_rise"):
                alert = create_alert(
                    db, stock.id, "price_rise",
                    f"{ticker}: Price rose {pct_change:.2f}% (threshold: +{config.price_rise_pct}%)",
                    indicator_value=pct_change,
                    price_at_alert=latest_price.close,
                )
                triggered.append(alert)

    # Send triggered alerts via Telegram
    if triggered:
        from telegram_bot import send_alert

        for alert in triggered:
            success = send_alert(
                ticker=ticker,
                alert_type=alert.alert_type,
                message=alert.message,
                price=alert.price_at_alert,
                indicator_value=alert.indicator_value,
            )
            alert.sent = success

        db.commit()
        logger.info(f"Triggered {len(triggered)} alerts for {ticker}")


def evaluate_all_stocks(db: Session):
    """
    Main entry point — evaluate alerts for all active stocks.
    Called by APScheduler on each poll cycle.
    """
    stocks = db.query(Stock).filter(Stock.is_active == True).all()

    for stock in stocks:
        # Get latest price
        latest = (
            db.query(StockPrice)
            .filter(StockPrice.stock_id == stock.id)
            .order_by(StockPrice.date.desc())
            .first()
        )
        if not latest:
            continue

        # Get alert config (create default if none exists)
        config = db.query(AlertConfig).filter(AlertConfig.stock_id == stock.id).first()
        if not config:
            config = AlertConfig(
                stock_id=stock.id,
                rsi_overbought=settings.RSI_OVERBOUGHT,
                rsi_oversold=settings.RSI_OVERSOLD,
                macd_enabled=settings.MACD_ENABLED,
                price_drop_pct=settings.PRICE_DROP_THRESHOLD,
                price_rise_pct=settings.PRICE_RISE_THRESHOLD,
            )
            db.add(config)
            db.flush()

        evaluate_stock(db, stock, latest, config)

    logger.info(f"Alert evaluation completed for {len(stocks)} stocks")
