# Holdings router — track stock portfolio positions and P&L
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import Stock, StockPrice, Holding
from schemas import HoldingCreate, HoldingUpdate, HoldingResponse, MessageResponse
from data_fetcher import fetch_current_price

router = APIRouter()


def _calc_holding(holding: Holding, db: Session) -> dict:
    """Calculate current value and P&L for a holding."""
    latest_price = (
        db.query(StockPrice)
        .filter(StockPrice.stock_id == holding.stock_id)
        .order_by(StockPrice.date.desc())
        .first()
    )
    current = latest_price.close if latest_price else None
    invested = holding.quantity * holding.avg_buy_price
    current_val = holding.quantity * current if current else 0
    pnl = current_val - invested if current else 0
    pnl_pct = (pnl / invested * 100) if invested > 0 and current else 0

    return {
        "id": holding.id,
        "stock_id": holding.stock_id,
        "ticker": holding.stock.ticker,
        "name": holding.stock.name,
        "quantity": holding.quantity,
        "avg_buy_price": holding.avg_buy_price,
        "buy_date": holding.buy_date,
        "notes": holding.notes,
        "current_price": current,
        "invested_value": round(invested, 2),
        "current_value": round(current_val, 2),
        "pnl": round(pnl, 2),
        "pnl_pct": round(pnl_pct, 2),
        "created_at": holding.created_at,
    }


@router.get("", response_model=list[HoldingResponse])
def list_holdings(db: Session = Depends(get_db)):
    """Get all stock holdings with P&L."""
    holdings = db.query(Holding).join(Stock).filter(Stock.is_active == True).all()
    return [_calc_holding(h, db) for h in holdings]


@router.post("", response_model=HoldingResponse, status_code=201)
def add_holding(holding_in: HoldingCreate, db: Session = Depends(get_db)):
    """Add a stock holding (quantity + avg buy price)."""
    ticker = holding_in.ticker.strip().upper()
    if not ticker.endswith((".NS", ".BO")):
        ticker = ticker + ".NS"

    stock = db.query(Stock).filter(Stock.ticker == ticker).first()
    if not stock:
        raise HTTPException(404, f"Stock {ticker} not found in watchlist. Add it first.")

    holding = Holding(
        stock_id=stock.id,
        quantity=holding_in.quantity,
        avg_buy_price=holding_in.avg_buy_price,
        buy_date=holding_in.buy_date,
        notes=holding_in.notes,
    )
    db.add(holding)
    db.commit()
    db.refresh(holding)
    return _calc_holding(holding, db)


@router.put("/{holding_id}", response_model=HoldingResponse)
def update_holding(holding_id: int, update: HoldingUpdate, db: Session = Depends(get_db)):
    """Update a stock holding."""
    holding = db.query(Holding).filter(Holding.id == holding_id).first()
    if not holding:
        raise HTTPException(404, f"Holding {holding_id} not found")

    data = update.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(holding, field, value)
    db.commit()
    db.refresh(holding)
    return _calc_holding(holding, db)


@router.delete("/{holding_id}", response_model=MessageResponse)
def delete_holding(holding_id: int, db: Session = Depends(get_db)):
    """Delete a stock holding."""
    holding = db.query(Holding).filter(Holding.id == holding_id).first()
    if not holding:
        raise HTTPException(404, f"Holding {holding_id} not found")
    db.delete(holding)
    db.commit()
    return MessageResponse(message=f"Holding {holding_id} deleted")
