// Step 12: Stock detail page — price chart, indicators, prediction history
"use client";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { stockApi, predictionApi } from "@/lib/api";
import type { StockDetail, Prediction } from "@/types";

export default function StockDetailPage() {
  const params = useParams();
  const ticker = params.ticker as string;
  const [detail, setDetail] = useState<StockDetail | null>(null);
  const [predictions, setPredictions] = useState<Prediction[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!ticker) return;
    Promise.all([
      stockApi.detail(ticker),
      predictionApi.byTicker(ticker).catch(() => []),
    ])
      .then(([d, p]) => { setDetail(d); setPredictions(p); })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [ticker]);

  if (loading) return <p className="text-gray-400">Loading stock data...</p>;
  if (!detail) return <p className="text-red-400">Stock not found</p>;

  const { stock, historical_prices, indicators } = detail;

  return (
    <div className="space-y-6">
      {/* Stock Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold font-mono">{stock.ticker}</h1>
          <p className="text-gray-400">{stock.name} — {stock.exchange}</p>
        </div>
        <div className="text-right">
          <p className="text-3xl font-bold">INR {stock.current_price?.toLocaleString() || "—"}</p>
          {stock.day_change_pct != null && (
            <p className={`text-sm font-medium ${stock.day_change_pct >= 0 ? "text-green-400" : "text-red-400"}`}>
              {stock.day_change_pct >= 0 ? "+" : ""}{stock.day_change_pct}%
            </p>
          )}
        </div>
      </div>

      {/* Price Chart (simple line using Recharts) */}
      {historical_prices.length > 0 && (
        <div className="bg-gray-900 rounded-lg p-5 border border-gray-800">
          <h2 className="text-lg font-semibold mb-4">Price History (60 days)</h2>
          <PriceChart data={historical_prices} />
        </div>
      )}

      {/* Technical Indicators */}
      <div className="bg-gray-900 rounded-lg p-5 border border-gray-800">
        <h2 className="text-lg font-semibold mb-4">Technical Indicators</h2>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <IndicatorCard label="RSI (14)" value={indicators.rsi} format={(v) => v.toFixed(1)} />
          <IndicatorCard label="MACD" value={indicators.macd} format={(v) => v.toFixed(2)} />
          <IndicatorCard label="MACD Signal" value={indicators.macd_signal} format={(v) => v.toFixed(2)} />
          <IndicatorCard label="SMA 20" value={indicators.sma_20} format={(v) => `INR ${v.toFixed(2)}`} />
          <IndicatorCard label="SMA 50" value={indicators.sma_50} format={(v) => `INR ${v.toFixed(2)}`} />
          <IndicatorCard label="BB Upper" value={indicators.bb_upper} format={(v) => `INR ${v.toFixed(2)}`} />
          <IndicatorCard label="BB Lower" value={indicators.bb_lower} format={(v) => `INR ${v.toFixed(2)}`} />
        </div>
      </div>

      {/* Prediction History */}
      {predictions.length > 0 && (
        <div className="bg-gray-900 rounded-lg p-5 border border-gray-800">
          <h2 className="text-lg font-semibold mb-4">Prediction History</h2>
          <div className="space-y-2">
            {predictions.map((p) => (
              <div key={p.id} className="flex items-center gap-4 py-2 border-b border-gray-800 last:border-0">
                <span className={`text-xs font-bold px-2 py-0.5 rounded ${
                  p.signal === "BUY" ? "bg-green-900 text-green-400" :
                  p.signal === "SELL" ? "bg-red-900 text-red-400" :
                  "bg-amber-900 text-amber-400"
                }`}>{p.signal}</span>
                <span className="text-sm text-gray-300">{p.confidence.toFixed(1)}% confidence</span>
                <span className="text-sm text-gray-400">INR {p.current_price?.toLocaleString()}</span>
                <span className="text-xs text-gray-500 ml-auto">{new Date(p.created_at).toLocaleDateString()}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

// Simple text indicator card
function IndicatorCard({ label, value, format }: { label: string; value: number | null; format: (v: number) => string }) {
  return (
    <div className="bg-gray-800 rounded-lg p-3">
      <p className="text-xs text-gray-400 mb-1">{label}</p>
      <p className="font-mono font-medium">{value != null ? format(value) : "—"}</p>
    </div>
  );
}

// Simple SVG-based price chart (no Recharts dependency needed)
function PriceChart({ data }: { data: any[] }) {
  if (!data.length) return null;

  const closes = data.map((d) => d.close);
  const min = Math.min(...closes);
  const max = Math.max(...closes);
  const range = max - min || 1;

  const width = 800;
  const height = 250;
  const padding = 10;

  const points = closes.map((c, i) => {
    const x = padding + (i / (closes.length - 1)) * (width - 2 * padding);
    const y = height - padding - ((c - min) / range) * (height - 2 * padding);
    return `${x},${y}`;
  }).join(" ");

  return (
    <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-64">
      {/* Grid lines */}
      {[0, 0.25, 0.5, 0.75, 1].map((pct) => (
        <line
          key={pct}
          x1={padding}
          y1={height - padding - pct * (height - 2 * padding)}
          x2={width - padding}
          y2={height - padding - pct * (height - 2 * padding)}
          stroke="#374151"
          strokeWidth="0.5"
        />
      ))}
      {/* Price line */}
      <polyline
        points={points}
        fill="none"
        stroke="#3b82f6"
        strokeWidth="2"
        strokeLinejoin="round"
      />
      {/* Area fill */}
      <polygon
        points={`${padding},${height - padding} ${points} ${width - padding},${height - padding}`}
        fill="url(#gradient)"
        opacity="0.3"
      />
      <defs>
        <linearGradient id="gradient" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#3b82f6" />
          <stop offset="100%" stopColor="#3b82f6" stopOpacity="0" />
        </linearGradient>
      </defs>
      {/* Labels */}
      <text x={padding} y={height - 2} fill="#6b7280" fontSize="10">{data[0]?.date?.slice(0, 10)}</text>
      <text x={width - padding} y={height - 2} fill="#6b7280" fontSize="10" textAnchor="end">{data[data.length - 1]?.date?.slice(0, 10)}</text>
      <text x={padding} y={padding + 10} fill="#6b7280" fontSize="10">{max.toFixed(0)}</text>
      <text x={padding} y={height - padding - 5} fill="#6b7280" fontSize="10">{min.toFixed(0)}</text>
    </svg>
  );
}
