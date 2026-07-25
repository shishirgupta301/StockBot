# Step 7: Daily report generator — creates market summary after market close
import logging
from datetime import datetime
from sqlalchemy.orm import Session
from models import Stock, StockPrice, Alert, Prediction, DailyReport
from telegram_bot import send_daily_report

logger = logging.getLogger(__name__)


def generate_report(db: Session) -> dict:
    """
    Generate daily market report after market close.

    Report includes:
    - Per-stock summary (price, change, RSI, MACD signal, volume)
    - Top gainers / losers
    - Alerts triggered today
    - Prediction summary
    """
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    stocks = db.query(Stock).filter(Stock.is_active == True).all()

    stock_data = []
    for stock in stocks:
        latest = (
            db.query(StockPrice)
            .filter(StockPrice.stock_id == stock.id)
            .order_by(StockPrice.date.desc())
            .first()
        )
        if not latest:
            continue

        prev = (
            db.query(StockPrice)
            .filter(StockPrice.stock_id == stock.id, StockPrice.date < latest.date)
            .order_by(StockPrice.date.desc())
            .first()
        )

        change_pct = 0.0
        if prev and prev.close > 0:
            change_pct = ((latest.close - prev.close) / prev.close) * 100

        # Determine MACD signal
        macd_signal = "Neutral"
        if latest.macd is not None and latest.macd_signal is not None:
            macd_signal = "Bullish" if latest.macd > latest.macd_signal else "Bearish"

        # Determine RSI status
        rsi_status = "Neutral"
        if latest.rsi is not None:
            if latest.rsi > 70:
                rsi_status = "Overbought"
            elif latest.rsi < 30:
                rsi_status = "Oversold"

        stock_data.append({
            "ticker": stock.ticker,
            "name": stock.name,
            "close": latest.close,
            "change_pct": round(change_pct, 2),
            "rsi": round(latest.rsi, 1) if latest.rsi else None,
            "rsi_status": rsi_status,
            "macd_signal": macd_signal,
            "volume": latest.volume,
        })

    # Sort by change %
    stock_data.sort(key=lambda x: x["change_pct"], reverse=True)

    # Today's alerts
    alerts_today = (
        db.query(Alert)
        .filter(Alert.created_at >= today)
        .count()
    )

    # Predictions summary
    buy_count = sell_count = hold_count = 0
    for stock in stocks:
        pred = (
            db.query(Prediction)
            .filter(Prediction.stock_id == stock.id)
            .order_by(Prediction.created_at.desc())
            .first()
        )
        if pred:
            if pred.signal == "BUY":
                buy_count += 1
            elif pred.signal == "SELL":
                sell_count += 1
            else:
                hold_count += 1

    report_data = {
        "date": today.isoformat(),
        "stocks": stock_data,
        "alerts_count": alerts_today,
        "predictions": {"buy": buy_count, "sell": sell_count, "hold": hold_count},
    }

    return report_data


def format_report_telegram(report_data: dict) -> str:
    """Format report data into a readable Telegram message."""
    date_str = report_data["date"][:10]
    stocks = report_data["stocks"]

    lines = [
        f"DAILY MARKET REPORT — {date_str}",
        "=" * 40,
        "",
    ]

    # Top gainers
    gainers = [s for s in stocks if s["change_pct"] > 0][:3]
    if gainers:
        lines.append("TOP GAINERS:")
        for s in gainers:
            lines.append(f"  {s['ticker']}: INR {s['close']:,.2f} (+{s['change_pct']}%)")
        lines.append("")

    # Top losers
    losers = [s for s in stocks if s["change_pct"] < 0][-3:]
    losers.reverse()
    if losers:
        lines.append("TOP LOSERS:")
        for s in losers:
            lines.append(f"  {s['ticker']}: INR {s['close']:,.2f} ({s['change_pct']}%)")
        lines.append("")

    # Full stock list
    lines.append("ALL STOCKS:")
    lines.append("-" * 40)
    for s in stocks:
        rsi_str = f"RSI:{s['rsi']:.0f}({s['rsi_status'][:3]})" if s["rsi"] else "RSI:N/A"
        lines.append(
            f"  {s['ticker'][:12]:12s} | {s['close']:>10,.2f} | {s['change_pct']:>+6.2f}% | {rsi_str} | {s['macd_signal']}"
        )

    lines.append("")
    lines.append(f"Alerts triggered today: {report_data['alerts_count']}")
    pred = report_data["predictions"]
    lines.append(f"Predictions: {pred['buy']} BUY | {pred['sell']} SELL | {pred['hold']} HOLD")
    lines.append("")
    lines.append("Disclaimer: For educational purposes only. Not financial advice.")

    return "\n".join(lines)


def generate_and_send_report(db: Session):
    """
    Generate daily report and send via Telegram.
    Called by APScheduler at 3:30 PM IST after market close.
    """
    report_data = generate_report(db)
    report_text = format_report_telegram(report_data)

    # Save report to database
    report = DailyReport(
        report_date=datetime.utcnow(),
        report_data=report_data,
    )
    db.add(report)

    # Send via Telegram
    success = send_daily_report(report_text)
    report.sent_to_telegram = success
    report.sent_at = datetime.utcnow() if success else None

    db.commit()
    logger.info(f"Daily report generated and {'sent' if success else 'failed to send'}")
