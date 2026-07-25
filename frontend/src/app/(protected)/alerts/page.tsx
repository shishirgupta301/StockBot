// Step 12: Alerts page — alert config + history
"use client";
import { useEffect, useState } from "react";
import { alertApi } from "@/lib/api";
import type { Alert, AlertConfig } from "@/types";

export default function AlertsPage() {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [configs, setConfigs] = useState<AlertConfig[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([alertApi.list(), alertApi.configList()])
      .then(([a, c]) => { setAlerts(a); setConfigs(c); })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  const handleConfigUpdate = async (ticker: string, field: string, value: any) => {
    try {
      await alertApi.updateConfig(ticker, { [field]: value });
      const updated = await alertApi.configList();
      setConfigs(updated);
    } catch (err: any) {
      alert(err.message);
    }
  };

  const handleTestAlert = async () => {
    try {
      const result = await alertApi.testTelegram();
      alert(result.message);
    } catch (err: any) {
      alert(err.message);
    }
  };

  if (loading) return <p className="text-gray-400">Loading...</p>;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Alerts</h1>
        <button onClick={handleTestAlert} className="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded-lg text-sm">
          Test Telegram
        </button>
      </div>

      {/* Alert Config */}
      <div className="bg-gray-900 rounded-lg p-5 border border-gray-800">
        <h2 className="text-lg font-semibold mb-4">Alert Thresholds</h2>
        {configs.length === 0 ? (
          <p className="text-gray-500 text-sm">No stocks configured. Add stocks to your watchlist first.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-gray-400 border-b border-gray-800">
                  <th className="p-3 text-left">Stock</th>
                  <th className="p-3 text-center">RSI Overbought</th>
                  <th className="p-3 text-center">RSI Oversold</th>
                  <th className="p-3 text-center">MACD</th>
                  <th className="p-3 text-center">Price Drop %</th>
                  <th className="p-3 text-center">Price Rise %</th>
                </tr>
              </thead>
              <tbody>
                {configs.map((c) => (
                  <tr key={c.id} className="border-b border-gray-800">
                    <td className="p-3 font-mono font-medium">{c.ticker}</td>
                    <td className="p-3 text-center">
                      <input type="number" value={c.rsi_overbought} onChange={(e) => handleConfigUpdate(c.ticker, "rsi_overbought", Number(e.target.value))} className="w-16 bg-gray-800 border border-gray-700 rounded px-2 py-1 text-center" />
                    </td>
                    <td className="p-3 text-center">
                      <input type="number" value={c.rsi_oversold} onChange={(e) => handleConfigUpdate(c.ticker, "rsi_oversold", Number(e.target.value))} className="w-16 bg-gray-800 border border-gray-700 rounded px-2 py-1 text-center" />
                    </td>
                    <td className="p-3 text-center">
                      <button onClick={() => handleConfigUpdate(c.ticker, "macd_enabled", !c.macd_enabled)} className={`px-3 py-1 rounded text-xs ${c.macd_enabled ? "bg-green-900 text-green-400" : "bg-gray-800 text-gray-500"}`}>
                        {c.macd_enabled ? "ON" : "OFF"}
                      </button>
                    </td>
                    <td className="p-3 text-center">
                      <input type="number" value={c.price_drop_pct} step="0.5" onChange={(e) => handleConfigUpdate(c.ticker, "price_drop_pct", Number(e.target.value))} className="w-16 bg-gray-800 border border-gray-700 rounded px-2 py-1 text-center" />
                    </td>
                    <td className="p-3 text-center">
                      <input type="number" value={c.price_rise_pct} step="0.5" onChange={(e) => handleConfigUpdate(c.ticker, "price_rise_pct", Number(e.target.value))} className="w-16 bg-gray-800 border border-gray-700 rounded px-2 py-1 text-center" />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Alert History */}
      <div className="bg-gray-900 rounded-lg p-5 border border-gray-800">
        <h2 className="text-lg font-semibold mb-4">Alert History</h2>
        {alerts.length === 0 ? (
          <p className="text-gray-500 text-sm">No alerts triggered yet.</p>
        ) : (
          <div className="space-y-2">
            {alerts.map((a) => (
              <div key={a.id} className="flex items-center gap-4 py-3 border-b border-gray-800 last:border-0">
                <span className="text-blue-400 font-mono text-sm w-28">{a.ticker}</span>
                <span className={`text-xs px-2 py-0.5 rounded ${a.sent ? "bg-green-900/50 text-green-400" : "bg-gray-800 text-gray-400"}`}>
                  {a.alert_type.replace("_", " ").toUpperCase()}
                </span>
                <span className="text-gray-300 text-sm flex-1">{a.message}</span>
                <span className="text-gray-500 text-xs whitespace-nowrap">{new Date(a.created_at).toLocaleString()}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
