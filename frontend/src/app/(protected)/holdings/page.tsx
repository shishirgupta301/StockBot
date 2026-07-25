"use client";
import { useEffect, useState } from "react";
import { holdingApi, stockApi } from "@/lib/api";
import { parseTicker, ExchangeBadge } from "@/lib/utils";
import type { Stock, Holding } from "@/types";

export default function HoldingsPage() {
  const [holdings, setHoldings] = useState<Holding[]>([]);
  const [stocks, setStocks] = useState<Stock[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [formTicker, setFormTicker] = useState("");
  const [formQty, setFormQty] = useState("");
  const [formPrice, setFormPrice] = useState("");
  const [formDate, setFormDate] = useState("");
  const [formNotes, setFormNotes] = useState("");
  const [saving, setSaving] = useState(false);

  const load = () => {
    Promise.all([holdingApi.list(), stockApi.list()])
      .then(([h, s]) => { setHoldings(h); setStocks(s); })
      .catch(console.error)
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(); }, []);

  const totalInvested = holdings.reduce((sum, h) => sum + h.invested_value, 0);
  const totalCurrent = holdings.reduce((sum, h) => sum + h.current_value, 0);
  const totalPnl = totalCurrent - totalInvested;

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!formTicker || !formQty || !formPrice) return;
    setSaving(true);
    try {
      await holdingApi.add({
        ticker: formTicker.toUpperCase(),
        quantity: parseInt(formQty),
        avg_buy_price: parseFloat(formPrice),
        buy_date: formDate || undefined,
        notes: formNotes || undefined,
      });
      resetForm();
      load();
    } catch (err: any) {
      alert(err.message);
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id: number) => {
    if (!confirm("Delete this holding?")) return;
    try {
      await holdingApi.remove(id);
      load();
    } catch (err: any) {
      alert(err.message);
    }
  };

  const resetForm = () => {
    setFormTicker("");
    setFormQty("");
    setFormPrice("");
    setFormDate("");
    setFormNotes("");
    setShowForm(false);
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Holdings</h1>
        <button
          onClick={() => setShowForm(!showForm)}
          className="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded-lg text-sm font-medium transition-colors"
        >
          {showForm ? "Cancel" : "Add Holding"}
        </button>
      </div>

      {/* Portfolio Summary */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="rounded-lg p-5 border border-blue-600/30 bg-blue-900/10">
          <p className="text-sm text-gray-400">Total Invested</p>
          <p className="text-3xl font-bold mt-1">&#8377;{totalInvested.toLocaleString("en-IN", { minimumFractionDigits: 2 })}</p>
        </div>
        <div className="rounded-lg p-5 border border-gray-600/30 bg-gray-900/10">
          <p className="text-sm text-gray-400">Current Value</p>
          <p className="text-3xl font-bold mt-1">&#8377;{totalCurrent.toLocaleString("en-IN", { minimumFractionDigits: 2 })}</p>
        </div>
        <div className={`rounded-lg p-5 border ${totalPnl >= 0 ? "border-green-600/30 bg-green-900/10" : "border-red-600/30 bg-red-900/10"}`}>
          <p className="text-sm text-gray-400">Total P&L</p>
          <p className={`text-3xl font-bold mt-1 ${totalPnl >= 0 ? "text-green-400" : "text-red-400"}`}>
            {totalPnl >= 0 ? "+" : ""}&#8377;{totalPnl.toLocaleString("en-IN", { minimumFractionDigits: 2 })}
          </p>
        </div>
      </div>

      {/* Add Holding Form */}
      {showForm && (
        <form onSubmit={handleAdd} className="bg-gray-900 rounded-lg border border-gray-800 p-5 space-y-4">
          <h3 className="font-semibold">Add New Holding</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm text-gray-400 mb-1">Stock Ticker</label>
              <select
                value={formTicker}
                onChange={(e) => setFormTicker(e.target.value)}
                className="w-full px-3 py-2 bg-gray-800 border border-gray-700 rounded-lg text-white focus:outline-none focus:border-blue-500"
                required
              >
                <option value="">Select stock...</option>
                {stocks.filter((s) => s.is_active).map((s) => (
                  <option key={s.ticker} value={s.ticker}>
                    {s.name || parseTicker(s.ticker).base} ({parseTicker(s.ticker).exchange || s.ticker})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm text-gray-400 mb-1">Quantity (shares)</label>
              <input
                type="number"
                value={formQty}
                onChange={(e) => setFormQty(e.target.value)}
                placeholder="e.g., 10"
                min="1"
                className="w-full px-3 py-2 bg-gray-800 border border-gray-700 rounded-lg text-white focus:outline-none focus:border-blue-500"
                required
              />
            </div>
            <div>
              <label className="block text-sm text-gray-400 mb-1">Avg Buy Price (INR)</label>
              <input
                type="number"
                value={formPrice}
                onChange={(e) => setFormPrice(e.target.value)}
                placeholder="e.g., 2500.00"
                min="0.01"
                step="0.01"
                className="w-full px-3 py-2 bg-gray-800 border border-gray-700 rounded-lg text-white focus:outline-none focus:border-blue-500"
                required
              />
            </div>
            <div>
              <label className="block text-sm text-gray-400 mb-1">Buy Date (optional)</label>
              <input
                type="date"
                value={formDate}
                onChange={(e) => setFormDate(e.target.value)}
                className="w-full px-3 py-2 bg-gray-800 border border-gray-700 rounded-lg text-white focus:outline-none focus:border-blue-500"
              />
            </div>
            <div>
              <label className="block text-sm text-gray-400 mb-1">Notes (optional)</label>
              <input
                type="text"
                value={formNotes}
                onChange={(e) => setFormNotes(e.target.value)}
                placeholder="e.g., Long term investment"
                className="w-full px-3 py-2 bg-gray-800 border border-gray-700 rounded-lg text-white focus:outline-none focus:border-blue-500"
              />
            </div>
            <button
              type="submit"
              disabled={saving || !formTicker || !formQty || !formPrice}
              className="px-6 py-2 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 rounded-lg font-medium transition-colors"
            >
              {saving ? "Adding..." : "Add Holding"}
            </button>
          </div>
        </form>
      )}

      {/* Holdings Table */}
      {loading ? (
        <p className="text-gray-400">Loading...</p>
      ) : holdings.length === 0 ? (
        <p className="text-gray-500">No holdings yet. Add your first stock position above.</p>
      ) : (
        <div className="bg-gray-900 rounded-lg border border-gray-800 overflow-hidden">
          <table className="w-full">
            <thead>
              <tr className="text-left text-sm text-gray-400 border-b border-gray-800">
                <th className="p-4">Stock</th>
                <th className="p-4 text-right">Qty</th>
                <th className="p-4 text-right">Avg Buy</th>
                <th className="p-4 text-right">Current</th>
                <th className="p-4 text-right">Invested</th>
                <th className="p-4 text-right">Current Val</th>
                <th className="p-4 text-right">P&L</th>
                <th className="p-4 text-right">P&L %</th>
                <th className="p-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              {holdings.map((h) => (
                <tr key={h.id} className="border-b border-gray-800 last:border-0 hover:bg-gray-800/50">
                  <td className="p-4">
                    <div className="font-medium flex items-center gap-1.5">
                      {h.name || parseTicker(h.ticker).base}
                      <ExchangeBadge ticker={h.ticker} />
                    </div>
                    <div className="text-xs text-gray-500">{h.ticker}</div>
                  </td>
                  <td className="p-4 text-right">{h.quantity}</td>
                  <td className="p-4 text-right">&#8377;{h.avg_buy_price.toLocaleString("en-IN")}</td>
                  <td className="p-4 text-right">{h.current_price ? `\u20B9${h.current_price.toLocaleString("en-IN")}` : "\u2014"}</td>
                  <td className="p-4 text-right">&#8377;{h.invested_value.toLocaleString("en-IN", { minimumFractionDigits: 2 })}</td>
                  <td className="p-4 text-right">&#8377;{h.current_value.toLocaleString("en-IN", { minimumFractionDigits: 2 })}</td>
                  <td className={`p-4 text-right font-medium ${h.pnl >= 0 ? "text-green-400" : "text-red-400"}`}>
                    {h.pnl >= 0 ? "+" : ""}&#8377;{h.pnl.toLocaleString("en-IN", { minimumFractionDigits: 2 })}
                  </td>
                  <td className={`p-4 text-right font-medium ${h.pnl_pct >= 0 ? "text-green-400" : "text-red-400"}`}>
                    {h.pnl_pct >= 0 ? "+" : ""}{h.pnl_pct.toFixed(2)}%
                  </td>
                  <td className="p-4 text-right">
                    <button
                      onClick={() => handleDelete(h.id)}
                      className="text-red-400 hover:text-red-300 text-sm"
                    >
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
