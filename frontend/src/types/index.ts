// Step 10: TypeScript type definitions for the entire app

// ============================================
// Auth types
// ============================================
export interface User {
  id: number;
  email: string;
  username: string;
  first_name: string;
  last_name: string;
  profile: {
    telegram_chat_id: string;
    phone_number: string;
  };
}

export interface AuthTokens {
  access: string;
  refresh: string;
}

// ============================================
// Stock types
// ============================================
export interface Stock {
  id: number;
  ticker: string;
  name: string | null;
  exchange: string;
  is_active: boolean;
  added_at: string;
  current_price: number | null;
  day_change: number | null;
  day_change_pct: number | null;
  rsi: number | null;
}

export interface StockDetail {
  stock: Stock;
  historical_prices: HistoricalPrice[];
  indicators: Indicators;
}

export interface HistoricalPrice {
  date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  rsi: number | null;
  macd: number | null;
}

export interface Indicators {
  rsi: number | null;
  macd: number | null;
  macd_signal: number | null;
  macd_histogram: number | null;
  sma_20: number | null;
  sma_50: number | null;
  bb_upper: number | null;
  bb_lower: number | null;
}

// ============================================
// Alert types
// ============================================
export interface AlertConfig {
  id: number;
  stock_id: number;
  ticker: string;
  rsi_overbought: number;
  rsi_oversold: number;
  macd_enabled: boolean;
  price_drop_pct: number;
  price_rise_pct: number;
  is_active: boolean;
}

export interface Alert {
  id: number;
  stock_id: number;
  ticker: string;
  alert_type: string;
  message: string;
  indicator_value: number | null;
  price_at_alert: number | null;
  sent: boolean;
  created_at: string;
}

// ============================================
// Prediction types
// ============================================
export interface Prediction {
  id: number;
  stock_id: number;
  ticker: string;
  name: string | null;
  signal: "BUY" | "SELL" | "HOLD";
  confidence: number;
  predicted_price: number | null;
  current_price: number | null;
  model_name: string;
  created_at: string;
}

// ============================================
// Report types
// ============================================
export interface DailyReport {
  id: number;
  report_date: string;
  report_data: ReportData;
  sent_to_telegram: boolean;
  sent_at: string | null;
  created_at: string;
}

export interface ReportData {
  date: string;
  stocks: ReportStock[];
  alerts_count: number;
  predictions: { buy: number; sell: number; hold: number };
}

export interface ReportStock {
  ticker: string;
  name: string;
  close: number;
  change_pct: number;
  rsi: number | null;
  rsi_status: string;
  macd_signal: string;
  volume: number;
}

// ============================================
// Dashboard types
// ============================================
export interface DashboardSummary {
  total_stocks: number;
  active_alerts_today: number;
  predictions_summary: { buy: number; sell: number; hold: number };
  top_gainers: { ticker: string; name: string; price: number; change_pct: number }[];
  top_losers: { ticker: string; name: string; price: number; change_pct: number }[];
  recent_alerts: { ticker: string; alert_type: string; message: string; created_at: string }[];
}

// ============================================
// Holding types
// ============================================
export interface Holding {
  id: number;
  stock_id: number;
  ticker: string;
  name: string | null;
  quantity: number;
  avg_buy_price: number;
  buy_date: string | null;
  notes: string | null;
  current_price: number | null;
  invested_value: number;
  current_value: number;
  pnl: number;
  pnl_pct: number;
  created_at: string;
}
