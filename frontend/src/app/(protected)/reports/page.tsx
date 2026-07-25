// Step 12: Reports page — daily report archive
"use client";
import { useEffect, useState } from "react";
import { reportApi } from "@/lib/api";
import type { DailyReport } from "@/types";

export default function ReportsPage() {
  const [reports, setReports] = useState<DailyReport[]>([]);
  const [loading, setLoading] = useState(true);
  const [expanded, setExpanded] = useState<number | null>(null);

  useEffect(() => {
    reportApi.list().then(setReports).catch(console.error).finally(() => setLoading(false));
  }, []);

  if (loading) return <p className="text-gray-400">Loading reports...</p>;

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Daily Reports</h1>

      {reports.length === 0 ? (
        <div className="bg-gray-900 rounded-lg p-8 border border-gray-800 text-center">
          <p className="text-gray-400">No reports generated yet. Reports are created daily at market close (3:30 PM IST).</p>
        </div>
      ) : (
        <div className="space-y-4">
          {reports.map((r) => {
            const isOpen = expanded === r.id;
            const data = r.report_data;
            return (
              <div key={r.id} className="bg-gray-900 rounded-lg border border-gray-800">
                <button
                  onClick={() => setExpanded(isOpen ? null : r.id)}
                  className="w-full flex items-center justify-between p-5 text-left"
                >
                  <div>
                    <h3 className="font-semibold">{new Date(r.report_date).toLocaleDateString("en-IN", { weekday: "long", year: "numeric", month: "long", day: "numeric" })}</h3>
                    <p className="text-sm text-gray-400 mt-1">
                      {data.stocks?.length || 0} stocks | {data.alerts_count || 0} alerts
                    </p>
                  </div>
                  <div className="flex items-center gap-3">
                    {r.sent_to_telegram && (
                      <span className="text-xs bg-green-900/50 text-green-400 px-2 py-0.5 rounded">Sent</span>
                    )}
                    <span className="text-gray-500">{isOpen ? "▲" : "▼"}</span>
                  </div>
                </button>

                {isOpen && (
                  <div className="px-5 pb-5 border-t border-gray-800 pt-4">
                    {/* Predictions summary */}
                    <div className="flex gap-4 mb-4">
                      <span className="text-green-400 text-sm">BUY: {data.predictions?.buy || 0}</span>
                      <span className="text-red-400 text-sm">SELL: {data.predictions?.sell || 0}</span>
                      <span className="text-amber-400 text-sm">HOLD: {data.predictions?.hold || 0}</span>
                    </div>

                    {/* Stock table */}
                    <table className="w-full text-sm">
                      <thead>
                        <tr className="text-gray-400 border-b border-gray-800">
                          <th className="p-2 text-left">Ticker</th>
                          <th className="p-2 text-right">Close</th>
                          <th className="p-2 text-right">Change</th>
                          <th className="p-2 text-right">RSI</th>
                          <th className="p-2 text-right">MACD</th>
                        </tr>
                      </thead>
                      <tbody>
                        {data.stocks?.map((s: any) => (
                          <tr key={s.ticker} className="border-b border-gray-800 last:border-0">
                            <td className="p-2 font-mono">{s.ticker}</td>
                            <td className="p-2 text-right">INR {s.close?.toLocaleString()}</td>
                            <td className={`p-2 text-right font-medium ${s.change_pct >= 0 ? "text-green-400" : "text-red-400"}`}>
                              {s.change_pct >= 0 ? "+" : ""}{s.change_pct}%
                            </td>
                            <td className="p-2 text-right">{s.rsi?.toFixed(1) || "—"}</td>
                            <td className="p-2 text-right">{s.macd_signal}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
