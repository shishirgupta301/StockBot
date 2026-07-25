// Step 10: API client — fetch wrapper for FastAPI endpoints with JWT auth
import { getAccessToken, refreshToken } from "./auth";

const FASTAPI_URL = "";

async function apiFetch(
  path: string,
  options: RequestInit = {}
): Promise<any> {
  const token = getAccessToken();
  const method = (options.method || "GET").toUpperCase();
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string>),
  };
  // Only set Content-Type for requests with a body
  if (method !== "GET" && method !== "HEAD") {
    headers["Content-Type"] = "application/json";
  }
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  let res = await fetch(`${FASTAPI_URL}${path}`, { ...options, headers });

  // If 401, try refreshing the token
  if (res.status === 401) {
    const newToken = await refreshToken();
    if (newToken) {
      headers["Authorization"] = `Bearer ${newToken}`;
      res = await fetch(`${FASTAPI_URL}${path}`, { ...options, headers });
    } else {
      // Refresh failed — redirect to login
      window.location.href = "/auth/login";
      throw new Error("Session expired");
    }
  }

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(err.detail || `API error: ${res.status}`);
  }

  return res.json();
}

// ============================================
// Stock API calls
// ============================================
export const stockApi = {
  list: () => apiFetch("/api/stocks"),
  add: (ticker: string, name?: string) =>
    apiFetch("/api/stocks", {
      method: "POST",
      body: JSON.stringify({ ticker, name, exchange: "NSE" }),
    }),
  remove: (ticker: string) =>
    apiFetch(`/api/stocks/${ticker}`, { method: "DELETE" }),
  detail: (ticker: string) => apiFetch(`/api/stocks/${ticker}`),
  indicators: (ticker: string) => apiFetch(`/api/stocks/${ticker}/indicators`),
  livePrices: (): Promise<Record<string, { price: number; change: number; change_pct: number }>> =>
    apiFetch("/api/stocks/prices"),
  refresh: () =>
    apiFetch("/api/stocks/refresh", { method: "POST" }),
};

// ============================================
// Alert API calls
// ============================================
export const alertApi = {
  list: (ticker?: string) =>
    apiFetch(`/api/alerts${ticker ? `?ticker=${ticker}` : ""}`),
  configList: () => apiFetch("/api/alerts/config"),
  updateConfig: (ticker: string, data: any) =>
    apiFetch(`/api/alerts/config/${ticker}`, {
      method: "PUT",
      body: JSON.stringify(data),
    }),
  testTelegram: () =>
    apiFetch("/api/alerts/test", { method: "POST" }),
};

// ============================================
// Prediction API calls
// ============================================
export const predictionApi = {
  list: () => apiFetch("/api/predictions"),
  byTicker: (ticker: string) => apiFetch(`/api/predictions/${ticker}`),
  train: (ticker: string, force = false) =>
    apiFetch("/api/predictions/train", {
      method: "POST",
      body: JSON.stringify({ ticker, force_retrain: force }),
    }),
  trainAll: () =>
    apiFetch("/api/predictions/train-all", { method: "POST" }),
};

// ============================================
// Report API calls
// ============================================
export const reportApi = {
  list: () => apiFetch("/api/reports"),
  byDate: (date: string) => apiFetch(`/api/reports/${date}`),
};

// ============================================
// Dashboard API calls
// ============================================
export const dashboardApi = {
  summary: () => apiFetch("/api/dashboard"),
};

// ============================================
// Search API calls
// ============================================
export interface StockSearchResult {
  symbol: string;
  name: string;
  exchange: string;
}

export const searchApi = {
  stocks: (q: string): Promise<StockSearchResult[]> =>
    apiFetch(`/api/search?q=${encodeURIComponent(q)}`),
};

// ============================================
// Holding API calls
// ============================================
export const holdingApi = {
  list: () => apiFetch("/api/holdings"),
  add: (data: { ticker: string; quantity: number; avg_buy_price: number; buy_date?: string; notes?: string }) =>
    apiFetch("/api/holdings", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  update: (id: number, data: { quantity?: number; avg_buy_price?: number; notes?: string }) =>
    apiFetch(`/api/holdings/${id}`, {
      method: "PUT",
      body: JSON.stringify(data),
    }),
  remove: (id: number) =>
    apiFetch(`/api/holdings/${id}`, { method: "DELETE" }),
};

// ============================================
// Market Scanner API calls
// ============================================
export interface ScannerStock {
  ticker: string;
  name: string;
  exchange: string;
  market_cap: "LARGECAP" | "MIDCAP" | "SMALLCAP" | "";
  price: number;
  change_pct: number;
  rsi: number | null;
  macd: number | null;
  macd_signal: number | null;
  sma_20: number | null;
  sma_50: number | null;
  volume: number;
  signal: "BUY" | "SELL" | "HOLD";
  confidence: number;
  reasons: string[];
}

export interface ScanResult {
  total_scanned: number;
  summary: { buy: number; hold: number; sell: number };
  stocks: ScannerStock[];
}

export const scannerApi = {
  scan: (force = false, cap = "ALL", source = "curated"): Promise<ScanResult> =>
    apiFetch(`/api/scanner?force=${force}&cap=${cap}&source=${source}`),
  scanSingle: (ticker: string): Promise<ScannerStock> =>
    apiFetch(`/api/scanner/${ticker}`),
  start: (cap = "ALL", source = "nse-all"): Promise<{ scan_id: string; total: number }> =>
    apiFetch(`/api/scanner/start?cap=${cap}&source=${source}`, { method: "POST" }),
  status: (scanId: string): Promise<{ status: string; scanned: number; total: number; batch: number; total_batches: number }> =>
    apiFetch(`/api/scanner/status/${scanId}`),
  result: (scanId: string): Promise<ScanResult> =>
    apiFetch(`/api/scanner/result/${scanId}`),
};
