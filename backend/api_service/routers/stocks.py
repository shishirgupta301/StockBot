# Step 9: Stocks router — CRUD watchlist + stock data endpoints
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import Stock, StockPrice
from schemas import StockCreate, StockResponse, StockDetail, MessageResponse
from data_fetcher import fetch_current_price, fetch_stock_history

import logging
import yfinance as yf
from datetime import datetime

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("", response_model=list[StockResponse])
def list_stocks(db: Session = Depends(get_db)):
    """Get all watchlist stocks with latest prices. Falls back to live yfinance price if no DB data."""
    stocks = db.query(Stock).filter(Stock.is_active == True).all()
    result = []
    for stock in stocks:
        latest_price = (
            db.query(StockPrice)
            .filter(StockPrice.stock_id == stock.id)
            .order_by(StockPrice.date.desc())
            .first()
        )
        stock_data = StockResponse.model_validate(stock)
        if latest_price:
            stock_data.current_price = latest_price.close
            stock_data.rsi = latest_price.rsi
            prev = (
                db.query(StockPrice)
                .filter(StockPrice.stock_id == stock.id, StockPrice.date < latest_price.date)
                .order_by(StockPrice.date.desc())
                .first()
            )
            if prev:
                stock_data.day_change = round(latest_price.close - prev.close, 2)
                stock_data.day_change_pct = round(
                    ((latest_price.close - prev.close) / prev.close) * 100, 2
                )
        else:
            # No price in DB — try live yfinance fast_info
            try:
                info = yf.Ticker(stock.ticker).fast_info
                price = getattr(info, "last_price", None)
                prev_close = getattr(info, "previous_close", None)
                if price and price > 0:
                    stock_data.current_price = round(float(price), 2)
                    if prev_close and prev_close > 0:
                        stock_data.day_change = round(float(price) - float(prev_close), 2)
                        stock_data.day_change_pct = round(
                            ((float(price) - float(prev_close)) / float(prev_close)) * 100, 2
                        )
            except Exception as e:
                logger.warning(f"Live price fetch failed for {stock.ticker}: {e}")
        result.append(stock_data)
    return result


@router.get("/prices")
def get_live_prices(db: Session = Depends(get_db)):
    """Fetch live prices for all watchlist stocks from yfinance fast_info (lightweight)."""
    stocks = db.query(Stock).filter(Stock.is_active == True).all()
    tickers = [s.ticker for s in stocks]
    live = {}
    for ticker in tickers:
        try:
            info = yf.Ticker(ticker).fast_info
            price = getattr(info, "last_price", None)
            prev_close = getattr(info, "previous_close", None)
            if price and price > 0:
                change = round(float(price) - float(prev_close), 2) if prev_close else 0
                change_pct = round((change / float(prev_close)) * 100, 2) if prev_close else 0
                live[ticker] = {
                    "price": round(float(price), 2),
                    "change": change,
                    "change_pct": change_pct,
                }
        except Exception as e:
            logger.warning(f"Live price fetch failed for {ticker}: {e}")
    return live


@router.post("/refresh")
def refresh_stocks(db: Session = Depends(get_db)):
    """Backfill price data for all stocks with insufficient records (< 20)."""
    stocks = db.query(Stock).filter(Stock.is_active == True).all()
    refreshed = []
    for stock in stocks:
        count = db.query(StockPrice).filter(StockPrice.stock_id == stock.id).count()
        if count < 20:
            try:
                # Delete incomplete records and re-fetch
                db.query(StockPrice).filter(StockPrice.stock_id == stock.id).delete()
                db.commit()
                df = fetch_stock_history(stock.ticker, period="6mo", interval="1d")
                if df is not None and not df.empty:
                    from indicators import calculate_all_indicators
                    df = calculate_all_indicators(df)
                    for date_idx, row in df.iterrows():
                        price_record = StockPrice(
                            stock_id=stock.id,
                            date=date_idx.to_pydatetime() if hasattr(date_idx, 'to_pydatetime') else date_idx,
                            open=float(row["Open"]),
                            high=float(row["High"]),
                            low=float(row["Low"]),
                            close=float(row["Close"]),
                            volume=int(row.get("Volume", 0)),
                            rsi=float(row["RSI_14"]) if "RSI_14" in row and row["RSI_14"] == row["RSI_14"] else None,
                            macd=float(row["MACD"]) if "MACD" in row and row["MACD"] == row["MACD"] else None,
                            macd_signal=float(row["MACD_Signal"]) if "MACD_Signal" in row and row["MACD_Signal"] == row["MACD_Signal"] else None,
                            sma_20=float(row["SMA_20"]) if "SMA_20" in row and row["SMA_20"] == row["SMA_20"] else None,
                            sma_50=float(row["SMA_50"]) if "SMA_50" in row and row["SMA_50"] == row["SMA_50"] else None,
                        )
                        db.add(price_record)
                    db.commit()
                    refreshed.append(stock.ticker)
                    logger.info(f"Refreshed {len(df)} price records for {stock.ticker}")
            except Exception as e:
                logger.warning(f"Refresh failed for {stock.ticker}: {e}")
                db.rollback()
    return {"message": f"Refreshed {len(refreshed)} stocks", "refreshed": refreshed}


@router.post("", response_model=StockResponse, status_code=201)
def add_stock(stock_in: StockCreate, db: Session = Depends(get_db)):
    """Add a stock to the watchlist. Validates the ticker exists on Yahoo Finance."""
    # Enforce .NS suffix for NSE stocks if not provided
    ticker = stock_in.ticker.strip().upper()
    if not ticker.endswith((".NS", ".BO")):
        ticker = ticker + ".NS"

    existing = db.query(Stock).filter(Stock.ticker == ticker).first()
    if existing:
        if existing.is_active:
            raise HTTPException(400, f"Stock {ticker} already in watchlist")
        existing.is_active = True
        db.commit()
        db.refresh(existing)
        return StockResponse.model_validate(existing)

    # Validate ticker exists on Yahoo Finance
    try:
        info = yf.Ticker(ticker).fast_info
        price = getattr(info, "last_price", None)
        if price is None or price <= 0:
            raise HTTPException(400, f"Ticker {ticker} not found or no price data available")
    except HTTPException:
        raise
    except Exception as e:
        logger.warning(f"Ticker validation failed for {ticker}: {e}")
        raise HTTPException(400, f"Could not validate ticker {ticker}. Please check the symbol.")

    name = stock_in.name
    if not name:
        try:
            info = yf.Ticker(ticker).info
            name = info.get("shortName") or info.get("longName", ticker.replace(".NS", "").replace(".BO", ""))
        except Exception:
            name = ticker.replace(".NS", "").replace(".BO", "")

    stock = Stock(
        ticker=ticker,
        name=name,
        exchange=stock_in.exchange or ("NSE" if ticker.endswith(".NS") else "BSE"),
    )
    db.add(stock)
    db.commit()
    db.refresh(stock)

    # Fetch initial price data so the watchlist shows current price immediately
    try:
        df = fetch_stock_history(ticker, period="5d", interval="1d")
        if df is not None and not df.empty:
            from models import StockPrice
            from indicators import calculate_all_indicators
            df = calculate_all_indicators(df)
            for date_idx, row in df.iterrows():
                price_record = StockPrice(
                    stock_id=stock.id,
                    date=date_idx.to_pydatetime() if hasattr(date_idx, 'to_pydatetime') else date_idx,
                    open=float(row["Open"]),
                    high=float(row["High"]),
                    low=float(row["Low"]),
                    close=float(row["Close"]),
                    volume=int(row.get("Volume", 0)),
                    rsi=float(row["RSI_14"]) if "RSI_14" in row and row["RSI_14"] == row["RSI_14"] else None,
                    macd=float(row["MACD"]) if "MACD" in row and row["MACD"] == row["MACD"] else None,
                    macd_signal=float(row["MACD_Signal"]) if "MACD_Signal" in row and row["MACD_Signal"] == row["MACD_Signal"] else None,
                    sma_20=float(row["SMA_20"]) if "SMA_20" in row and row["SMA_20"] == row["SMA_20"] else None,
                    sma_50=float(row["SMA_50"]) if "SMA_50" in row and row["SMA_50"] == row["SMA_50"] else None,
                )
                db.add(price_record)
            db.commit()
            logger.info(f"Loaded {len(df)} price records for {ticker}")
    except Exception as e:
        logger.warning(f"Failed to fetch initial price data for {ticker}: {e}")

    return StockResponse.model_validate(stock)


@router.delete("/{ticker}", response_model=MessageResponse)
def remove_stock(ticker: str, db: Session = Depends(get_db)):
    """Remove a stock from the watchlist (soft delete)."""
    stock = db.query(Stock).filter(Stock.ticker == ticker).first()
    if not stock:
        raise HTTPException(404, f"Stock {ticker} not found")
    stock.is_active = False
    db.commit()
    return MessageResponse(message=f"Stock {ticker} removed from watchlist")


@router.get("/{ticker}", response_model=StockDetail)
def get_stock_detail(ticker: str, db: Session = Depends(get_db)):
    """Get full stock detail with historical prices and indicators."""
    stock = db.query(Stock).filter(Stock.ticker == ticker).first()
    if not stock:
        raise HTTPException(404, f"Stock {ticker} not found")

    prices = (
        db.query(StockPrice)
        .filter(StockPrice.stock_id == stock.id)
        .order_by(StockPrice.date.desc())
        .limit(60)
        .all()
    )

    historical = [
        {
            "date": p.date.isoformat(),
            "open": p.open,
            "high": p.high,
            "low": p.low,
            "close": p.close,
            "volume": p.volume,
            "rsi": p.rsi,
            "macd": p.macd,
        }
        for p in reversed(prices)
    ]

    indicators = {}
    if prices:
        latest = prices[0]
        indicators = {
            "rsi": latest.rsi,
            "macd": latest.macd,
            "macd_signal": latest.macd_signal,
            "sma_20": latest.sma_20,
            "sma_50": latest.sma_50,
            "bb_upper": latest.bb_upper,
            "bb_lower": latest.bb_lower,
        }

    return StockDetail(
        stock=StockResponse.model_validate(stock),
        historical_prices=historical,
        indicators=indicators,
    )


@router.get("/{ticker}/indicators")
def get_stock_indicators(ticker: str, db: Session = Depends(get_db)):
    """Get latest technical indicators for a stock."""
    stock = db.query(Stock).filter(Stock.ticker == ticker).first()
    if not stock:
        raise HTTPException(404, f"Stock {ticker} not found")

    latest = (
        db.query(StockPrice)
        .filter(StockPrice.stock_id == stock.id)
        .order_by(StockPrice.date.desc())
        .first()
    )
    if not latest:
        return {"message": "No price data available yet"}

    return {
        "ticker": ticker,
        "date": latest.date.isoformat(),
        "rsi": latest.rsi,
        "macd": latest.macd,
        "macd_signal": latest.macd_signal,
        "macd_histogram": latest.macd_histogram,
        "sma_20": latest.sma_20,
        "sma_50": latest.sma_50,
        "bb_upper": latest.bb_upper,
        "bb_lower": latest.bb_lower,
    }
