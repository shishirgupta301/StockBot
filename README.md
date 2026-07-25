# StockBot — Real-Time Indian Stock Market Alert Bot

A full-stack application that monitors Indian NSE/BSE stocks, sends Telegram alerts based on technical indicators (RSI, MACD, price thresholds), predicts BUY/SELL signals using ML (Random Forest + XGBoost ensemble), and provides a web dashboard for management.

## Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Frontend | Next.js 14 + TypeScript + Tailwind CSS | Dashboard, auth UI, charts |
| Auth | Django 5 + DRF + SimpleJWT | User registration, JWT login |
| API | FastAPI + Pandas + yfinance | Stock data, indicators, predictions |
| ML | scikit-learn + XGBoost | BUY/SELL signal predictions |
| Database | SQLite | Users, stocks, alerts, predictions |
| Scheduling | APScheduler | Market hour polling, daily reports |
| Alerts | Telegram Bot API | Push notifications |
| DevOps | Docker Compose | Container orchestration |

## Quick Start

### 1. Clone and configure

```bash
git clone <repo-url>
cd NP
cp .env.example .env
# Edit .env with your Telegram bot token and chat ID
```

### 2. Run with Docker (recommended)

```bash
docker compose up --build
```

**Default admin user is auto-created on first startup:**
- **Django Admin**: http://localhost:8000/admin/
  - Username: `admin`
  - Password: `admin12345`
- **Frontend**: http://localhost:3000
- **FastAPI Docs**: http://localhost:8001/docs

> Change the admin password in `.env` via `ADMIN_USERNAME`, `ADMIN_EMAIL`, `ADMIN_PASSWORD` before production use.

### 3. Run locally (without Docker)

**Backend Auth (Django):**
```bash
cd backend/auth_service
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -r requirements.txt
python manage.py migrate
python manage.py create_default_superuser
python manage.py runserver 8000
```

**Backend API (FastAPI):**
```bash
cd backend/api_service
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn main:app --reload --port 8001
```

**Frontend (Next.js):**
```bash
cd frontend
npm install
npm run dev
```

## Features

### Authentication
- User registration and login with JWT tokens
- Token refresh and blacklist support
- Django admin panel for user management

### Stock Monitoring
- Add/remove Indian NSE/BSE stocks to watchlist
- Real-time price data via Yahoo Finance (yfinance)
- Historical OHLCV data storage in SQLite

### Technical Indicators
- **RSI (14-period)**: Overbought (>70) and oversold (<30) detection
- **MACD (12, 26, 9)**: Bullish/bearish crossover alerts
- **Bollinger Bands**: Upper/lower band monitoring
- **SMA/EMA**: 20-day and 50-day moving averages
- **ATR**: Average True Range for volatility
- **OBV**: On-Balance Volume for volume momentum

### Alert System
- Configurable per-stock alert thresholds
- Alert deduplication with 4-hour cooldown
- Telegram push notifications with formatted messages
- Full alert history with filtering

### ML Predictions
- **Random Forest** (200 trees) + **XGBoost** (200 estimators) ensemble
- 21+ engineered features from technical indicators
- BUY/SELL/HOLD signals with confidence scores
- Weekly automatic model retraining
- Manual retrain trigger per stock

### Daily Reports
- Automated generation at 3:30 PM IST (market close)
- Per-stock summary: price, change%, RSI, MACD signal
- Top gainers/losers ranking
- Alerts and predictions summary
- Telegram delivery

### Web Dashboard
- **Dashboard**: Market overview, prediction summary, recent alerts
- **Watchlist**: Add/remove stocks, view live prices
- **Predictions**: ML signal grid with confidence bars
- **Alerts**: Configure thresholds, view alert history
- **Reports**: Daily report archive with expandable detail
- **Stock Detail**: Price chart, indicators panel, prediction history
- **Settings**: Telegram config, account info

## API Endpoints

### Auth (Django — port 8000)
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/register/` | User registration |
| POST | `/api/auth/jwt/create/` | Login → JWT tokens |
| POST | `/api/auth/jwt/refresh/` | Refresh access token |
| GET | `/api/auth/profile/` | Get current user |
| PUT | `/api/auth/profile/` | Update profile |

### Stock API (FastAPI — port 8001)
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/stocks/` | List watchlist stocks |
| POST | `/api/stocks/` | Add stock to watchlist |
| DELETE | `/api/stocks/{ticker}` | Remove stock |
| GET | `/api/stocks/{ticker}` | Stock detail + history |
| GET | `/api/stocks/{ticker}/indicators` | Technical indicators |
| GET | `/api/alerts/` | Alert history |
| GET | `/api/alerts/config` | Alert configurations |
| PUT | `/api/alerts/config/{ticker}` | Update alert config |
| POST | `/api/alerts/test` | Test Telegram delivery |
| GET | `/api/predictions/` | All latest predictions |
| GET | `/api/predictions/{ticker}` | Stock predictions |
| POST | `/api/predictions/train` | Trigger model training |
| GET | `/api/reports/` | All daily reports |
| GET | `/api/reports/{date}` | Specific report |
| GET | `/api/dashboard/` | Dashboard summary |
| GET | `/health` | Health check |

## Project Structure

```
NP/
├── backend/
│   ├── auth_service/          # Django — Auth + Admin
│   │   ├── manage.py
│   │   ├── auth_project/      # Django project settings
│   │   ├── accounts/          # User model + JWT auth
│   │   ├── Dockerfile
│   │   └── requirements.txt
│   └── api_service/           # FastAPI — Stock API
│       ├── main.py            # App entry point
│       ├── config.py          # Settings from .env
│       ├── database.py        # SQLAlchemy setup
│       ├── models.py          # ORM models
│       ├── schemas.py         # Pydantic schemas
│       ├── data_fetcher.py    # yfinance wrapper
│       ├── indicators.py      # RSI, MACD, Bollinger
│       ├── alert_engine.py    # Alert evaluation
│       ├── telegram_bot.py    # Telegram messaging
│       ├── daily_report.py    # Report generation
│       ├── scheduler.py       # APScheduler jobs
│       ├── routers/           # API route handlers
│       ├── ml/                # ML prediction engine
│       │   ├── features.py    # Feature engineering
│       │   ├── models.py      # RF + XGBoost + Ensemble
│       │   ├── predictor.py   # Train + predict
│       │   └── trainer.py     # Batch training
│       ├── Dockerfile
│       └── requirements.txt
├── frontend/                  # Next.js 14 Dashboard
│   ├── src/
│   │   ├── app/               # Pages (App Router)
│   │   ├── components/        # React components
│   │   ├── lib/               # API client + auth
│   │   ├── hooks/             # React hooks
│   │   └── types/             # TypeScript types
│   ├── Dockerfile
│   └── package.json
├── models/                    # Saved ML models (.pkl)
├── docker-compose.yml
├── .env.example
└── .gitignore
```

## Default Watchlist

The following Indian NSE stocks are configured by default:
- RELIANCE.NS (Reliance Industries)
- TCS.NS (Tata Consultancy Services)
- INFY.NS (Infosys)
- HDFCBANK.NS (HDFC Bank)
- ICICIBANK.NS (ICICI Bank)
- SBIN.NS (State Bank of India)
- BHARTIARTL.NS (Bharti Airtel)
- ITC.NS (ITC Limited)
- KOTAKBANK.NS (Kotak Mahindra Bank)
- LT.NS (Larsen & Toubro)

## Environment Variables

See `.env.example` for all configuration options. Key variables:

```env
TELEGRAM_BOT_TOKEN=your_bot_token    # Get from @BotFather
TELEGRAM_CHAT_ID=your_chat_id       # Get from @userinfobot
DJANGO_SECRET_KEY=your_secret_key   # Django security key
```

## Disclaimer

This tool is for **educational purposes only**. Stock market predictions are inherently uncertain. This system does not account for breaking news, macroeconomic changes, or company-specific events. **Always consult with qualified financial advisors before making investment decisions.**
