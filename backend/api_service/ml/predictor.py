# Step 8: Prediction engine — orchestrates training, prediction, and persistence
import os
import logging
import numpy as np
from datetime import datetime
from sqlalchemy.orm import Session
from models import Stock, StockPrice, Prediction
from data_fetcher import fetch_stock_history
from ml.features import engineer_features, get_feature_columns, create_labels
from ml.models import EnsemblePredictor

logger = logging.getLogger(__name__)


def train_stock_model(ticker: str, db: Session, force_retrain: bool = False) -> str:
    """
    Train ML model for a specific stock.

    Steps:
    1. Fetch 2 years of historical data
    2. Engineer features (21+ indicators)
    3. Create labels (next-day direction)
    4. Train RF + XGBoost ensemble
    5. Save models to disk

    Returns a summary string.
    """
    # Check if model already exists
    model_path = os.path.join("models", f"{ticker}_rf.pkl")
    if os.path.exists(model_path) and not force_retrain:
        return f"Model for {ticker} already exists. Use force_retrain=True to retrain."

    logger.info(f"Training model for {ticker}...")

    # Fetch historical data
    df = fetch_stock_history(ticker, period="2y")
    if df is None or len(df) < 100:
        raise ValueError(f"Insufficient data for {ticker} (need at least 100 days, got {len(df) if df is not None else 0})")

    # Engineer features
    df = engineer_features(df)
    if len(df) < 50:
        raise ValueError(f"Insufficient data after feature engineering for {ticker}")

    # Prepare features and labels
    feature_cols = get_feature_columns()
    X = df[feature_cols].values
    y = create_labels(df).values

    # Remove any remaining NaN/Inf
    mask = ~(np.isnan(X).any(axis=1) | np.isinf(X).any(axis=1))
    X, y = X[mask], y[mask]

    if len(X) < 50:
        raise ValueError(f"Not enough clean samples for {ticker}")

    # Train ensemble
    ensemble = EnsemblePredictor()
    metrics = ensemble.train(X, y)

    # Save models
    ensemble.save(ticker)

    return (
        f"Model trained for {ticker}: "
        f"RF accuracy={metrics['rf_accuracy']:.2%}, "
        f"XGB accuracy={metrics['xgb_accuracy']:.2%}, "
        f"Ensemble avg={metrics['avg_accuracy']:.2%}"
    )


def predict_stock(ticker: str, db: Session) -> dict:
    """
    Generate a prediction for a stock using the trained ensemble model.

    Returns dict with signal, confidence, and metadata.
    """
    # Load model
    ensemble = EnsemblePredictor()
    if not ensemble.load(ticker):
        raise ValueError(f"No trained model found for {ticker}. Run training first.")

    # Fetch latest data
    df = fetch_stock_history(ticker, period="6mo")
    if df is None or df.empty:
        raise ValueError(f"Cannot fetch data for {ticker}")

    # Engineer features
    df = engineer_features(df)
    if df.empty:
        raise ValueError(f"No features could be computed for {ticker}")

    # Get features
    feature_cols = get_feature_columns()
    X = df[feature_cols].values

    # Remove NaN/Inf
    mask = ~(np.isnan(X).any(axis=1) | np.isinf(X).any(axis=1))
    X = X[mask]

    if len(X) == 0:
        raise ValueError(f"No valid feature data for {ticker}")

    # Predict
    signal, confidence = ensemble.predict(X)

    # Current price
    current_price = float(df["Close"].iloc[-1])

    return {
        "ticker": ticker,
        "signal": signal,
        "confidence": round(confidence, 2),
        "current_price": round(current_price, 2),
        "model_name": "ensemble",
        "features_used": len(feature_cols),
    }


def get_or_create_prediction(ticker: str, db: Session) -> dict:
    """
    Get latest prediction or create a new one.
    Called by the API endpoint.
    """
    stock = db.query(Stock).filter(Stock.ticker == ticker).first()
    if not stock:
        raise ValueError(f"Stock {ticker} not found in watchlist")

    try:
        result = predict_stock(ticker, db)

        # Store prediction in database
        prediction = Prediction(
            stock_id=stock.id,
            signal=result["signal"],
            confidence=result["confidence"],
            predicted_price=None,  # Direction prediction, not price
            current_price=result["current_price"],
            model_name=result["model_name"],
            features_used={"num_features": result["features_used"]},
        )
        db.add(prediction)
        db.commit()

        return result

    except Exception as e:
        logger.error(f"Prediction failed for {ticker}: {e}")
        raise
