// Step 11: Dashboard page — market overview, predictions summary, recent alerts
"use client";
import { useEffect, useState } from "react";
import { dashboardApi } from "@/lib/api";
import { useLivePrices } from "@/hooks/useLivePrices";
import { parseTicker, ExchangeBadge } from "@/lib/utils";
import type { DashboardSummary } from "@/types";

export default function DashboardPage() {
  const [data, setData] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);

  const { live } = useLivePrices(!!data, 15000);

  useEffect(() => {
    dashboardApi.summary()
      .then(setData)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="text-gray-400">Loading dashboard...</div>;
  if (!data) return <div className="text-red-400">Failed to load dashboard</div>;

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Dashboard</h1>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card title="Total Stocks" value={data.total_stocks.toString()} color="blue" />
        <Card title="Alerts Today" value={data.active_alerts_today.toString()} color="amber" />
        <Card title="BUY Signals" value={data.predictions_summary.buy.toString()} color="green" />
        <Card title="SELL Signals" value={data.predictions_summary.sell.toString()} color="red" />
      </div>

      {/* Top Gainers & Losers */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-gray-900 rounded-lg p-5 border border-gray-800">
          <h3 className="text-lg font-semibold mb-3 text-green-400">Top Gainers</h3>
          {data.top_gainers.length === 0 && <p className="text-gray-500 text-sm">No data yet</p>}
          {data.top_gainers.map((s) => {
            const lp = live?.[s.ticker];
            const price = lp?.price ?? s.price;
            const pct = lp?.change_pct ?? s.change_pct;
            return (
            <div key={s.ticker} className="flex justify-between py-2 border-b border-gray-800 last:border-0">
              <span className="font-medium flex items-center gap-1.5">
                {s.name || parseTicker(s.ticker).base}
                <ExchangeBadge ticker={s.ticker} />
              </span>
              <span className="text-green-400">
                {pct != null ? `+${pct.toFixed(2)}%` : "—"}
                {price != null && <span className="text-gray-500 ml-2 text-xs">₹{price.toLocaleString(undefined, { minimumFractionDigits: 2 })}</span>}
              </span>
            </div>
            );
          })}
        </div>
        <div className="bg-gray-900 rounded-lg p-5 border border-gray-800">
          <h3 className="text-lg font-semibold mb-3 text-red-400">Top Losers</h3>
          {data.top_losers.length === 0 && <p className="text-gray-500 text-sm">No data yet</p>}
          {data.top_losers.map((s) => {
            const lp = live?.[s.ticker];
            const price = lp?.price ?? s.price;
            const pct = lp?.change_pct ?? s.change_pct;
            return (
            <div key={s.ticker} className="flex justify-between py-2 border-b border-gray-800 last:border-0">
              <span className="font-medium flex items-center gap-1.5">
                {s.name || parseTicker(s.ticker).base}
                <ExchangeBadge ticker={s.ticker} />
              </span>
              <span className="text-red-400">
                {pct != null ? `${pct.toFixed(2)}%` : "—"}
                {price != null && <span className="text-gray-500 ml-2 text-xs">₹{price.toLocaleString(undefined, { minimumFractionDigits: 2 })}</span>}
              </span>
            </div>
            );
          })}
        </div>
      </div>

      {/* Recent Alerts */}
      <div className="bg-gray-900 rounded-lg p-5 border border-gray-800">
        <h3 className="text-lg font-semibold mb-3">Recent Alerts</h3>
        {data.recent_alerts.length === 0 && <p className="text-gray-500 text-sm">No alerts yet</p>}
        {data.recent_alerts.map((a, i) => (
          <div key={i} className="flex items-center gap-4 py-2 border-b border-gray-800 last:border-0">
            <span className="text-blue-400 text-sm w-24 flex items-center gap-1.5">
              {parseTicker(a.ticker).base}
              <ExchangeBadge ticker={a.ticker} />
            </span>
            <span className="text-xs bg-gray-800 px-2 py-0.5 rounded">{a.alert_type}</span>
            <span className="text-gray-300 text-sm flex-1">{a.message}</span>
            <span className="text-gray-500 text-xs">{new Date(a.created_at).toLocaleString()}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

function Card({ title, value, color }: { title: string; value: string; color: string }) {
  const colors: Record<string, string> = {
    blue: "border-blue-600/30 bg-blue-900/10",
    green: "border-green-600/30 bg-green-900/10",
    red: "border-red-600/30 bg-red-900/10",
    amber: "border-amber-600/30 bg-amber-900/10",
  };
  return (
    <div className={`rounded-lg p-5 border ${colors[color] || colors.blue}`}>
      <p className="text-sm text-gray-400">{title}</p>
      <p className="text-3xl font-bold mt-1">{value}</p>
    </div>
  );
}
