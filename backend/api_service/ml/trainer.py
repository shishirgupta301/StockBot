# Step 8: Batch training pipeline — trains models for all watchlist stocks
import logging
from sqlalchemy.orm import Session
from models import Stock
from ml.predictor import train_stock_model

logger = logging.getLogger(__name__)


def train_all_watchlist(db: Session) -> dict:
    """
    Train ML models for all active stocks in the watchlist.
    Called by the weekly retraining scheduler job.

    Returns dict with results for each stock.
    """
    stocks = db.query(Stock).filter(Stock.is_active == True).all()
    results = {}

    for stock in stocks:
        try:
            result = train_stock_model(stock.ticker, db, force_retrain=True)
            results[stock.ticker] = {"status": "success", "message": result}
            logger.info(f"Training completed for {stock.ticker}: {result}")
        except Exception as e:
            results[stock.ticker] = {"status": "failed", "error": str(e)}
            logger.error(f"Training failed for {stock.ticker}: {e}")

    success_count = sum(1 for r in results.values() if r["status"] == "success")
    logger.info(f"Batch training completed: {success_count}/{len(stocks)} successful")

    return results


def predict_all_watchlist(db: Session) -> dict:
    """
    Generate predictions for all active stocks.
    Called after data fetching to update prediction signals.
    """
    from ml.predictor import get_or_create_prediction

    stocks = db.query(Stock).filter(Stock.is_active == True).all()
    results = {}

    for stock in stocks:
        try:
            result = get_or_create_prediction(stock.ticker, db)
            results[stock.ticker] = result
        except Exception as e:
            results[stock.ticker] = {"error": str(e)}
            logger.warning(f"Prediction failed for {stock.ticker}: {e}")

    return results
