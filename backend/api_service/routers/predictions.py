# Step 9: Predictions router — ML prediction endpoints
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import Stock, Prediction
from schemas import PredictionResponse, TrainRequest, MessageResponse

router = APIRouter()


@router.get("", response_model=list[PredictionResponse])
def list_predictions(db: Session = Depends(get_db)):
    """Get latest prediction for each active stock. Auto-generates if models exist but no predictions."""
    stocks = db.query(Stock).filter(Stock.is_active == True).all()
    result = []
    for stock in stocks:
        latest = (
            db.query(Prediction)
            .filter(Prediction.stock_id == stock.id)
            .order_by(Prediction.created_at.desc())
            .first()
        )
        if latest:
            result.append(
                PredictionResponse(
                    id=latest.id,
                    stock_id=latest.stock_id,
                    ticker=stock.ticker,
                    name=stock.name,
                    signal=latest.signal,
                    confidence=latest.confidence,
                    predicted_price=latest.predicted_price,
                    current_price=latest.current_price,
                    model_name=latest.model_name,
                    created_at=latest.created_at,
                )
            )
        else:
            # No prediction yet — try to generate one if model exists
            try:
                from ml.predictor import get_or_create_prediction
                get_or_create_prediction(stock.ticker, db)
                latest = (
                    db.query(Prediction)
                    .filter(Prediction.stock_id == stock.id)
                    .order_by(Prediction.created_at.desc())
                    .first()
                )
                if latest:
                    result.append(
                        PredictionResponse(
                            id=latest.id,
                            stock_id=latest.stock_id,
                            ticker=stock.ticker,
                            name=stock.name,
                            signal=latest.signal,
                            confidence=latest.confidence,
                            predicted_price=latest.predicted_price,
                            current_price=latest.current_price,
                            model_name=latest.model_name,
                            created_at=latest.created_at,
                        )
                    )
            except Exception:
                pass  # No model trained yet — skip
    return result


@router.get("/{ticker}", response_model=list[PredictionResponse])
def get_stock_predictions(ticker: str, limit: int = 30, db: Session = Depends(get_db)):
    """Get prediction history for a specific stock."""
    stock = db.query(Stock).filter(Stock.ticker == ticker).first()
    if not stock:
        raise HTTPException(404, f"Stock {ticker} not found")

    predictions = (
        db.query(Prediction)
        .filter(Prediction.stock_id == stock.id)
        .order_by(Prediction.created_at.desc())
        .limit(limit)
        .all()
    )

    return [
        PredictionResponse(
            id=p.id,
            stock_id=p.stock_id,
            ticker=ticker,
            name=stock.name,
            signal=p.signal,
            confidence=p.confidence,
            predicted_price=p.predicted_price,
            current_price=p.current_price,
            model_name=p.model_name,
            created_at=p.created_at,
        )
        for p in predictions
    ]


@router.post("/train", response_model=MessageResponse)
def trigger_training(req: TrainRequest, db: Session = Depends(get_db)):
    """Trigger ML model training for a specific stock, then generate a prediction."""
    stock = db.query(Stock).filter(Stock.ticker == req.ticker).first()
    if not stock:
        raise HTTPException(404, f"Stock {req.ticker} not found")

    from ml.predictor import train_stock_model, get_or_create_prediction
    try:
        result = train_stock_model(req.ticker, db, force_retrain=req.force_retrain)
        # Generate prediction immediately after training
        try:
            get_or_create_prediction(req.ticker, db)
        except Exception:
            pass
        return MessageResponse(message=result)
    except Exception as e:
        return MessageResponse(message=f"Training failed: {str(e)}", success=False)


@router.post("/train-all", response_model=MessageResponse)
def trigger_train_all(db: Session = Depends(get_db)):
    """Train ML models for all active stocks and generate predictions."""
    from ml.trainer import train_all_watchlist, predict_all_watchlist
    try:
        results = train_all_watchlist(db)
        success = sum(1 for r in results.values() if r.get("status") == "success")
        fail = len(results) - success
        # Generate predictions for all stocks
        predict_all_watchlist(db)
        return MessageResponse(message=f"Training complete: {success} succeeded, {fail} failed. Predictions generated.")
    except Exception as e:
        return MessageResponse(message=f"Batch training failed: {str(e)}", success=False)
