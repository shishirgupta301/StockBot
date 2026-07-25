# Step 9: Dashboard router — aggregated data for the frontend home page
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from database import get_db
from models import Stock, StockPrice, Alert, Prediction
from schemas import DashboardSummary

router = APIRouter()


@router.get("", response_model=DashboardSummary)
def get_dashboard(db: Session = Depends(get_db)):
    """
    Aggregated dashboard data:
    - Total active stocks
    - Alerts triggered today
    - Predictions summary (buy/sell/hold counts)
    - Top gainers and losers
    - Recent alerts
    """
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

    # Total active stocks
    total_stocks = db.query(Stock).filter(Stock.is_active == True).count()

    # Alerts today
    active_alerts = db.query(Alert).filter(Alert.created_at >= today).count()

    # Predictions summary — latest prediction per stock
    stocks = db.query(Stock).filter(Stock.is_active == True).all()
    buy_count = sell_count = hold_count = 0
    for stock in stocks:
        latest = (
            db.query(Prediction)
            .filter(Prediction.stock_id == stock.id)
            .order_by(Prediction.created_at.desc())
            .first()
        )
        if latest:
            if latest.signal == "BUY":
                buy_count += 1
            elif latest.signal == "SELL":
                sell_count += 1
            else:
                hold_count += 1

    # Top gainers and losers (by day change %)
    stock_perf = []
    for stock in stocks:
        latest = (
            db.query(StockPrice)
            .filter(StockPrice.stock_id == stock.id)
            .order_by(StockPrice.date.desc())
            .first()
        )
        if latest:
            prev = (
                db.query(StockPrice)
                .filter(StockPrice.stock_id == stock.id, StockPrice.date < latest.date)
                .order_by(StockPrice.date.desc())
                .first()
            )
            if prev and prev.close > 0:
                change_pct = ((latest.close - prev.close) / prev.close) * 100
                stock_perf.append({
                    "ticker": stock.ticker,
                    "name": stock.name,
                    "price": latest.close,
                    "change_pct": round(change_pct, 2),
                })

    stock_perf.sort(key=lambda x: x["change_pct"], reverse=True)
    positive = [s for s in stock_perf if s["change_pct"] > 0]
    negative = [s for s in stock_perf if s["change_pct"] < 0]
    top_gainers = positive[:3]
    top_losers = negative[-3:][::-1]

    # Recent alerts
    recent = (
        db.query(Alert)
        .order_by(Alert.created_at.desc())
        .limit(5)
        .all()
    )
    recent_alerts = [
        {
            "ticker": a.stock.ticker,
            "name": a.stock.name,
            "alert_type": a.alert_type,
            "message": a.message,
            "created_at": a.created_at.isoformat(),
        }
        for a in recent
    ]

    return DashboardSummary(
        total_stocks=total_stocks,
        active_alerts_today=active_alerts,
        predictions_summary={"buy": buy_count, "sell": sell_count, "hold": hold_count},
        top_gainers=top_gainers,
        top_losers=top_losers,
        recent_alerts=recent_alerts,
    )
