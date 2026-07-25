"use client";
import { useEffect, useState, useRef, useCallback } from "react";
import { stockApi, searchApi, type StockSearchResult } from "@/lib/api";
import { useLivePrices } from "@/hooks/useLivePrices";
import type { Stock } from "@/types";

export default function WatchlistPage() {
  const [stocks, setStocks] = useState<Stock[]>([]);
  const [loading, setLoading] = useState(true);
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<StockSearchResult[]>([]);
  const [showDropdown, setShowDropdown] = useState(false);
  const [selected, setSelected] = useState<StockSearchResult | null>(null);
  const [adding, setAdding] = useState(false);
  const [searching, setSearching] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [dropdownPos, setDropdownPos] = useState({ top: 0, left: 0, width: 0 });
  const dropdownRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const debounceRef = useRef<ReturnType<typeof setTimeout>>();

  // Live price polling every 15 seconds
  const { live } = useLivePrices(stocks.length > 0, 15000);

  const loadStocks = () => {
    stockApi.list().then(setStocks).catch(console.error).finally(() => setLoading(false));
  };

  const handleRefresh = async () => {
    setRefreshing(true);
    try {
      const result = await stockApi.refresh();
      loadStocks();
      alert(result.message || "Refreshed");
    } catch (err: any) {
      alert(err.message);
    } finally {
      setRefreshing(false);
    }
  };

  useEffect(() => { loadStocks(); }, []);

  // Close dropdown on outside click
  useEffect(() => {
    const handler = (e: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target as Node)) {
        setShowDropdown(false);
      }
    };
    document.addEventListener("mousedown", handler);
    return () => document.removeEventListener("mousedown", handler);
  }, []);

  const updateDropdownPos = useCallback(() => {
    if (inputRef.current) {
      const rect = inputRef.current.getBoundingClientRect();
      setDropdownPos({ top: rect.bottom + 4, left: rect.left, width: rect.width });
    }
  }, []);

  const handleSearch = useCallback((value: string) => {
    setQuery(value);
    setSelected(null);

    if (debounceRef.current) clearTimeout(debounceRef.current);

    if (value.trim().length < 2) {
      setResults([]);
      setShowDropdown(false);
      return;
    }

    debounceRef.current = setTimeout(() => {
      setSearching(true);
      updateDropdownPos();
      searchApi
        .stocks(value.trim())
        .then((data) => {
          setResults(data);
          setShowDropdown(data.length > 0);
        })
        .catch((err) => {
          console.error("Stock search failed:", err);
          setResults([]);
          setShowDropdown(false);
        })
        .finally(() => setSearching(false));
    }, 300);
  }, [updateDropdownPos]);

  const handleSelect = (item: StockSearchResult) => {
    setSelected(item);
    setQuery(`${item.symbol} — ${item.name}`);
    setShowDropdown(false);
  };

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selected) return;
    setAdding(true);
    try {
      await stockApi.add(selected.symbol, selected.name);
      setQuery("");
      setSelected(null);
      setResults([]);
      loadStocks();
    } catch (err: any) {
      alert(err.message);
    } finally {
      setAdding(false);
    }
  };

  const handleRemove = async (ticker: string) => {
    if (!confirm(`Remove ${ticker} from watchlist?`)) return;
    try {
      await stockApi.remove(ticker);
      loadStocks();
    } catch (err: any) {
      alert(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Watchlist</h1>
        <button
          onClick={handleRefresh}
          disabled={refreshing}
          className="px-4 py-2 bg-gray-700 hover:bg-gray-600 disabled:opacity-50 rounded-lg text-sm transition-colors"
        >
          {refreshing ? "Refreshing..." : "Refresh Prices"}
        </button>
      </div>

      {/* Add Stock Form with Autocomplete */}
      <form onSubmit={handleAdd} className="flex gap-3">
        <div className="flex-1" ref={dropdownRef}>
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => handleSearch(e.target.value)}
            onFocus={() => {
              updateDropdownPos();
              if (results.length > 0 && query.trim().length >= 2) setShowDropdown(true);
            }}
            placeholder="Search NSE/BSE stocks (e.g., Reliance, TCS, Infosys...)"
            className="w-full px-4 py-2.5 bg-gray-800 border border-gray-700 rounded-lg focus:outline-none focus:border-blue-500 text-white"
            autoComplete="off"
          />
        </div>
        <button
          type="submit"
          disabled={adding || !selected}
          className="px-6 py-2.5 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed rounded-lg font-medium transition-colors whitespace-nowrap"
        >
          {adding ? "Adding..." : "Add Stock"}
        </button>
      </form>

      {/* Dropdown rendered as fixed portal to avoid overflow clipping */}
      {showDropdown && results.length > 0 && (
        <div
          ref={dropdownRef}
          className="fixed z-[9999] bg-gray-800 border border-gray-700 rounded-lg shadow-xl max-h-72 overflow-y-auto"
          style={{ top: dropdownPos.top, left: dropdownPos.left, width: dropdownPos.width }}
        >
          {results.map((item) => (
            <button
              key={item.symbol}
              type="button"
              onClick={() => handleSelect(item)}
              className="w-full text-left px-4 py-3 hover:bg-gray-700 flex items-center justify-between border-b border-gray-700/50 last:border-0"
            >
              <div>
                <span className="font-mono font-medium text-white">{item.symbol}</span>
                <span className="ml-2 text-gray-400">{item.name}</span>
              </div>
              <span className="text-xs px-2 py-0.5 rounded bg-gray-700 text-gray-300">
                {item.exchange}
              </span>
            </button>
          ))}
        </div>
      )}
      {searching && (
        <div className="text-gray-500 text-sm mt-1">Searching...</div>
      )}

      {/* Stock List */}
      {loading ? (
        <p className="text-gray-400">Loading...</p>
      ) : stocks.length === 0 ? (
        <p className="text-gray-500">No stocks in watchlist. Search and add one above.</p>
      ) : (
        <div className="bg-gray-900 rounded-lg border border-gray-800 overflow-hidden">
          <table className="w-full">
            <thead>
              <tr className="text-left text-sm text-gray-400 border-b border-gray-800">
                <th className="p-4">Stock</th>
                <th className="p-4">Exchange</th>
                <th className="p-4 text-right">Price (INR)</th>
                <th className="p-4 text-right">Day Change</th>
                <th className="p-4 text-right">RSI</th>
                <th className="p-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              {stocks.map((s) => {
                const lp = live?.[s.ticker];
                const displayPrice = lp?.price ?? s.current_price;
                const displayChangePct = lp?.change_pct ?? s.day_change_pct;
                return (
                <tr key={s.ticker} className="border-b border-gray-800 last:border-0 hover:bg-gray-800/50">
                  <td className="p-4">
                    <div className="flex items-center gap-3">
                      <span className="font-mono font-bold text-white">{s.ticker.replace(/\.(NS|BO)$/, "")}</span>
                      <span className="text-gray-400 text-sm">{s.name || ""}</span>
                    </div>
                  </td>
                  <td className="p-4">
                    <span className={`text-xs px-2 py-0.5 rounded ${s.exchange === "BSE" ? "bg-purple-900/50 text-purple-400 border border-purple-700" : "bg-blue-900/50 text-blue-400 border border-blue-700"}`}>
                      {s.exchange}
                    </span>
                  </td>
                  <td className="p-4 text-right font-mono">
                    {displayPrice != null ? (
                      <span className="text-white">₹{displayPrice.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</span>
                    ) : "—"}
                  </td>
                  <td className={`p-4 text-right font-medium ${(displayChangePct || 0) >= 0 ? "text-green-400" : "text-red-400"}`}>
                    {displayChangePct != null ? `${displayChangePct >= 0 ? "+" : ""}${displayChangePct.toFixed(2)}%` : "—"}
                  </td>
                  <td className="p-4 text-right">
                    {s.rsi != null ? (
                      <span className={s.rsi > 70 ? "text-red-400" : s.rsi < 30 ? "text-green-400" : "text-gray-300"}>
                        {s.rsi.toFixed(1)}
                      </span>
                    ) : "—"}
                  </td>
                  <td className="p-4 text-right">
                    <button
                      onClick={() => handleRemove(s.ticker)}
                      className="text-red-400 hover:text-red-300 text-sm"
                    >
                      Remove
                    </button>
                  </td>
                </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
