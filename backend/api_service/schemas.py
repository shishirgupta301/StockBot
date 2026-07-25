# Step 4: Pydantic schemas — request/response validation for all endpoints
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


# ============================================
# Stock schemas
# ============================================
class StockCreate(BaseModel):
    """Request: add stock to watchlist."""
    ticker: str = Field(..., min_length=1, max_length=20, examples=["RELIANCE.NS"])
    name: Optional[str] = Field(None, max_length=100)
    exchange: str = Field("NSE", max_length=10)


class StockResponse(BaseModel):
    """Response: stock with current price data."""
    id: int
    ticker: str
    name: Optional[str]
    exchange: str
    is_active: bool
    added_at: datetime
    # Current market data (populated at runtime)
    current_price: Optional[float] = None
    day_change: Optional[float] = None
    day_change_pct: Optional[float] = None
    rsi: Optional[float] = None

    class Config:
        from_attributes = True


class StockDetail(BaseModel):
    """Response: full stock detail with historical data and indicators."""
    stock: StockResponse
    historical_prices: list[dict] = []
    indicators: dict = {}


# ============================================
# Alert schemas
# ============================================
class AlertConfigUpdate(BaseModel):
    """Request: update alert thresholds for a stock."""
    rsi_overbought: Optional[float] = Field(None, ge=0, le=100)
    rsi_oversold: Optional[float] = Field(None, ge=0, le=100)
    macd_enabled: Optional[bool] = None
    price_drop_pct: Optional[float] = Field(None, gt=0)
    price_rise_pct: Optional[float] = Field(None, gt=0)
    is_active: Optional[bool] = None


class AlertConfigResponse(BaseModel):
    """Response: alert configuration for a stock."""
    id: int
    stock_id: int
    ticker: str
    rsi_overbought: float
    rsi_oversold: float
    macd_enabled: bool
    price_drop_pct: float
    price_rise_pct: float
    is_active: bool

    class Config:
        from_attributes = True


class AlertResponse(BaseModel):
    """Response: single alert record."""
    id: int
    stock_id: int
    ticker: str
    alert_type: str
    message: str
    indicator_value: Optional[float]
    price_at_alert: Optional[float]
    sent: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ============================================
# Prediction schemas
# ============================================
class PredictionResponse(BaseModel):
    """Response: ML prediction for a stock."""
    id: int
    stock_id: int
    ticker: str
    name: Optional[str] = None
    signal: str  # BUY, SELL, HOLD
    confidence: float
    predicted_price: Optional[float]
    current_price: Optional[float]
    model_name: str
    created_at: datetime

    class Config:
        from_attributes = True


class TrainRequest(BaseModel):
    """Request: trigger model training for a stock."""
    ticker: str
    force_retrain: bool = False


# ============================================
# Report schemas
# ============================================
class ReportResponse(BaseModel):
    """Response: daily market report."""
    id: int
    report_date: datetime
    report_data: dict
    sent_to_telegram: bool
    sent_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


# ============================================
# Holding schemas
# ============================================
class HoldingCreate(BaseModel):
    """Request: add or update stock holding."""
    ticker: str = Field(..., min_length=1)
    quantity: int = Field(..., gt=0)
    avg_buy_price: float = Field(..., gt=0)
    buy_date: Optional[datetime] = None
    notes: Optional[str] = Field(None, max_length=500)

class HoldingUpdate(BaseModel):
    """Request: update a stock holding."""
    quantity: Optional[int] = Field(None, gt=0)
    avg_buy_price: Optional[float] = Field(None, gt=0)
    notes: Optional[str] = Field(None, max_length=500)

class HoldingResponse(BaseModel):
    """Response: stock holding with P&L."""
    id: int
    stock_id: int
    ticker: str
    name: Optional[str]
    quantity: int
    avg_buy_price: float
    buy_date: Optional[datetime]
    notes: Optional[str]
    current_price: Optional[float] = None
    invested_value: float = 0.0
    current_value: float = 0.0
    pnl: float = 0.0
    pnl_pct: float = 0.0
    created_at: datetime
    class Config:
        from_attributes = True

# ============================================
# Dashboard schemas
# ============================================
class DashboardSummary(BaseModel):
    """Response: aggregated dashboard data."""
    total_stocks: int
    active_alerts_today: int
    predictions_summary: dict  # {buy: N, sell: N, hold: N}
    top_gainers: list[dict]
    top_losers: list[dict]
    recent_alerts: list[dict]


# ============================================
# Generic response schemas
# ============================================
class MessageResponse(BaseModel):
    """Generic message response."""
    message: str
    success: bool = True
