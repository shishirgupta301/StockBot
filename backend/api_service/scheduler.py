# Step 7: APScheduler — automatic scheduling for market hour polling and daily reports
import logging
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from database import SessionLocal
from config import settings

logger = logging.getLogger(__name__)


def is_market_hours() -> bool:
    """
    Check if current time is within Indian market hours (9:15 AM to 3:30 PM IST).
    Uses system time — ensure server is set to IST or adjust accordingly.
    """
    now = datetime.now()
    market_open = now.replace(
        hour=settings.MARKET_OPEN_HOUR,
        minute=settings.MARKET_OPEN_MINUTE,
        second=0,
        microsecond=0,
    )
    market_close = now.replace(
        hour=settings.MARKET_CLOSE_HOUR,
        minute=settings.MARKET_CLOSE_MINUTE,
        second=0,
        microsecond=0,
    )
    return market_open <= now <= market_close


def is_weekday() -> bool:
    """Check if today is a weekday (Mon-Fri). Indian markets are closed on weekends."""
    return datetime.now().weekday() < 5


def fetch_stock_data_job():
    """
    Job: Fetch latest stock data and compute indicators.
    Runs every POLL_INTERVAL_MINUTES during market hours.
    """
    if not is_weekday():
        return

    logger.info("Running stock data fetch job...")
    db = SessionLocal()
    try:
        from models import Stock, StockPrice
        from data_fetcher import fetch_stock_history
        from indicators import calculate_all_indicators

        stocks = db.query(Stock).filter(Stock.is_active == True).all()

        for stock in stocks:
            try:
                df = fetch_stock_history(stock.ticker, period="6mo")
                if df is None or df.empty:
                    continue

                # Calculate technical indicators
                df = calculate_all_indicators(df)

                # Store latest data points in database
                for date_idx, row in df.iterrows():
                    date_naive = date_idx.to_pydatetime().replace(tzinfo=None)
                    existing = (
                        db.query(StockPrice)
                        .filter(StockPrice.stock_id == stock.id, StockPrice.date == date_naive)
                        .first()
                    )
                    if existing:
                        # Update existing record
                        existing.open = row["Open"]
                        existing.high = row["High"]
                        existing.low = row["Low"]
                        existing.close = row["Close"]
                        existing.volume = int(row["Volume"])
                        existing.rsi = row.get("RSI_14")
                        existing.macd = row.get("MACD")
                        existing.macd_signal = row.get("MACD_Signal")
                        existing.macd_histogram = row.get("MACD_Hist")
                        existing.sma_20 = row.get("SMA_20")
                        existing.sma_50 = row.get("SMA_50")
                        existing.bb_upper = row.get("BB_Upper")
                        existing.bb_lower = row.get("BB_Lower")
                    else:
                        # Insert new record
                        price = StockPrice(
                            stock_id=stock.id,
                            date=date_naive,
                            open=row["Open"],
                            high=row["High"],
                            low=row["Low"],
                            close=row["Close"],
                            volume=int(row["Volume"]),
                            rsi=row.get("RSI_14"),
                            macd=row.get("MACD"),
                            macd_signal=row.get("MACD_Signal"),
                            macd_histogram=row.get("MACD_Hist"),
                            sma_20=row.get("SMA_20"),
                            sma_50=row.get("SMA_50"),
                            bb_upper=row.get("BB_Upper"),
                            bb_lower=row.get("BB_Lower"),
                        )
                        db.add(price)

                db.commit()
                logger.info(f"Updated price data for {stock.ticker}")

            except Exception as e:
                logger.error(f"Failed to fetch data for {stock.ticker}: {e}")
                db.rollback()

    finally:
        db.close()


def evaluate_alerts_job():
    """
    Job: Evaluate alert conditions for all stocks.
    Runs every POLL_INTERVAL_MINUTES during market hours.
    """
    if not is_weekday():
        return

    logger.info("Running alert evaluation job...")
    db = SessionLocal()
    try:
        from alert_engine import evaluate_all_stocks
        evaluate_all_stocks(db)
    finally:
        db.close()


def daily_report_job():
    """
    Job: Generate and send daily market report.
    Runs at 3:30 PM IST on weekdays (after market close).
    """
    if not is_weekday():
        return

    logger.info("Running daily report job...")
    db = SessionLocal()
    try:
        from daily_report import generate_and_send_report
        generate_and_send_report(db)
    finally:
        db.close()


def train_models_job():
    """
    Job: Retrain ML models for all stocks.
    Runs weekly on Monday at 2:00 AM (after market hours).
    """
    logger.info("Running weekly model retraining job...")
    db = SessionLocal()
    try:
        from ml.trainer import train_all_watchlist
        train_all_watchlist(db)
    finally:
        db.close()


def start_scheduler() -> BackgroundScheduler:
    """
    Initialize and start the APScheduler with all jobs.
    Returns the scheduler instance for cleanup on shutdown.
    """
    scheduler = BackgroundScheduler(timezone="Asia/Kolkata")

    # Job 1: Fetch stock data every 5 minutes during market hours (weekdays)
    scheduler.add_job(
        fetch_stock_data_job,
        trigger=IntervalTrigger(minutes=settings.POLL_INTERVAL_MINUTES),
        id="fetch_stock_data",
        name="Fetch stock data",
        replace_existing=True,
    )

    # Job 2: Evaluate alerts every 5 minutes during market hours (weekdays)
    scheduler.add_job(
        evaluate_alerts_job,
        trigger=IntervalTrigger(minutes=settings.POLL_INTERVAL_MINUTES),
        id="evaluate_alerts",
        name="Evaluate alerts",
        replace_existing=True,
    )

    # Job 3: Daily report at 3:30 PM IST on weekdays
    scheduler.add_job(
        daily_report_job,
        trigger=CronTrigger(
            day_of_week="mon-fri",
            hour=settings.MARKET_CLOSE_HOUR,
            minute=settings.MARKET_CLOSE_MINUTE,
            timezone="Asia/Kolkata",
        ),
        id="daily_report",
        name="Daily market report",
        replace_existing=True,
    )

    # Job 4: Weekly model retraining on Monday at 2:00 AM
    scheduler.add_job(
        train_models_job,
        trigger=CronTrigger(day_of_week="mon", hour=2, minute=0),
        id="train_models",
        name="Weekly model retraining",
        replace_existing=True,
    )

    scheduler.start()
    logger.info("APScheduler started with 4 jobs")
    return scheduler
