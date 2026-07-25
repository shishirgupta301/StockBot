# Step 9: Alerts router — alert config + history endpoints
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import Stock, AlertConfig, Alert
from schemas import AlertConfigUpdate, AlertConfigResponse, AlertResponse, MessageResponse

router = APIRouter()


@router.get("", response_model=list[AlertResponse])
def list_alerts(
    ticker: str = None,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    """Get alert history, optionally filtered by ticker."""
    query = db.query(Alert).join(Stock)
    if ticker:
        query = query.filter(Stock.ticker == ticker)
    alerts = query.order_by(Alert.created_at.desc()).limit(limit).all()

    return [
        AlertResponse(
            id=a.id,
            stock_id=a.stock_id,
            ticker=a.stock.ticker,
            alert_type=a.alert_type,
            message=a.message,
            indicator_value=a.indicator_value,
            price_at_alert=a.price_at_alert,
            sent=a.sent,
            created_at=a.created_at,
        )
        for a in alerts
    ]


@router.get("/config", response_model=list[AlertConfigResponse])
def list_alert_configs(db: Session = Depends(get_db)):
    """Get alert configuration for all stocks."""
    configs = db.query(AlertConfig).join(Stock).all()
    return [
        AlertConfigResponse(
            id=c.id,
            stock_id=c.stock_id,
            ticker=c.stock.ticker,
            rsi_overbought=c.rsi_overbought,
            rsi_oversold=c.rsi_oversold,
            macd_enabled=c.macd_enabled,
            price_drop_pct=c.price_drop_pct,
            price_rise_pct=c.price_rise_pct,
            is_active=c.is_active,
        )
        for c in configs
    ]


@router.put("/config/{ticker}", response_model=AlertConfigResponse)
def update_alert_config(
    ticker: str,
    update: AlertConfigUpdate,
    db: Session = Depends(get_db),
):
    """Update alert thresholds for a specific stock."""
    stock = db.query(Stock).filter(Stock.ticker == ticker).first()
    if not stock:
        raise HTTPException(404, f"Stock {ticker} not found")

    config = db.query(AlertConfig).filter(AlertConfig.stock_id == stock.id).first()
    if not config:
        config = AlertConfig(stock_id=stock.id)
        db.add(config)

    # Update only provided fields
    update_data = update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(config, field, value)

    db.commit()
    db.refresh(config)

    return AlertConfigResponse(
        id=config.id,
        stock_id=config.stock_id,
        ticker=ticker,
        rsi_overbought=config.rsi_overbought,
        rsi_oversold=config.rsi_oversold,
        macd_enabled=config.macd_enabled,
        price_drop_pct=config.price_drop_pct,
        price_rise_pct=config.price_rise_pct,
        is_active=config.is_active,
    )


@router.post("/test", response_model=MessageResponse)
def send_test_alert():
    """Send a test message to Telegram to verify bot configuration."""
    from telegram_bot import send_message
    from config import settings

    if not settings.TELEGRAM_BOT_TOKEN:
        return MessageResponse(message="Telegram bot token not configured", success=False)

    success = send_message(
        "StockBot Test Alert\n"
        "This is a test message from your Stock Market Alert Bot.\n"
        "If you see this, Telegram integration is working!",
        settings.TELEGRAM_CHAT_ID,
    )
    return MessageResponse(
        message="Test alert sent successfully" if success else "Failed to send test alert",
        success=success,
    )
