# Step 4: FastAPI application entry point
# Initializes app, CORS, mounts routers, starts scheduler
import os
import threading
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from database import engine, Base, SessionLocal
import models  # noqa — must import before create_all so tables register with Base.metadata
from scheduler import start_scheduler

# Create all database tables on startup
Base.metadata.create_all(bind=engine)


def _auto_train_models():
    """Background: train ML models for any watchlist stocks missing a model, then generate predictions."""
    import logging
    logger = logging.getLogger(__name__)
    db = SessionLocal()
    try:
        from ml.predictor import train_stock_model, get_or_create_prediction
        stocks = db.query(models.Stock).filter(models.Stock.is_active == True).all()
        for stock in stocks:
            model_path = os.path.join("models", f"{stock.ticker}_rf.pkl")
            if os.path.exists(model_path):
                continue
            try:
                result = train_stock_model(stock.ticker, db, force_retrain=True)
                logger.info(f"Auto-trained: {result}")
            except Exception as e:
                logger.warning(f"Auto-train failed for {stock.ticker}: {e}")
        # Generate predictions for all stocks after training
        try:
            from ml.trainer import predict_all_watchlist
            predict_all_watchlist(db)
            logger.info("Auto-generated predictions for all watchlist stocks")
        except Exception as e:
            logger.warning(f"Auto-prediction failed: {e}")
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: init scheduler + background train models. Shutdown: clean up."""
    scheduler = start_scheduler()
    # Train models in background so API starts immediately
    train_thread = threading.Thread(target=_auto_train_models, daemon=True)
    train_thread.start()
    yield
    scheduler.shutdown()


app = FastAPI(
    title="StockBot API",
    description="Real-time stock alerts, technical indicators, and ML predictions for Indian stocks",
    version="1.0.0",
    lifespan=lifespan,
    redirect_slashes=False,
)

# CORS — allow Next.js dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Import and mount routers
from routers import stocks, alerts, predictions, reports, dashboard, search, holdings, scanner

app.include_router(stocks.router, prefix="/api/stocks", tags=["Stocks"])
app.include_router(alerts.router, prefix="/api/alerts", tags=["Alerts"])
app.include_router(predictions.router, prefix="/api/predictions", tags=["Predictions"])
app.include_router(reports.router, prefix="/api/reports", tags=["Reports"])
app.include_router(dashboard.router, prefix="/api/dashboard", tags=["Dashboard"])
app.include_router(search.router, prefix="/api/search", tags=["Search"])
app.include_router(holdings.router, prefix="/api/holdings", tags=["Holdings"])
app.include_router(scanner.router, prefix="/api/scanner", tags=["Scanner"])


@app.get("/health")
def health_check():
    """Health check endpoint for Docker and monitoring."""
    return {"status": "ok", "service": "stockbot-api"}
