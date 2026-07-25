"use client";
import { useEffect, useState, useRef, useCallback } from "react";
import { scannerApi, stockApi, type ScannerStock, type ScanResult } from "@/lib/api";

type CapFilter = "ALL" | "LARGECAP" | "MIDCAP" | "SMALLCAP";
type SignalFilter = "ALL" | "BUY" | "SELL" | "HOLD";
type Source = "curated" | "nse-all";

export default function ScannerPage() {
  const [result, setResult] = useState<ScanResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [capFilter, setCapFilter] = useState<CapFilter>("ALL");
  const [signalFilter, setSignalFilter] = useState<SignalFilter>("ALL");
  const [source, setSource] = useState<Source>("curated");
  const [adding, setAdding] = useState<string | null>(null);

  // Progress polling state
  const [progress, setProgress] = useState<{ scanned: number; total: number; batch: number; totalBatches: number } | null>(null);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const stopPolling = useCallback(() => {
    if (pollRef.current) {
      clearInterval(pollRef.current);
      pollRef.current = null;
    }
  }, []);

  useEffect(() => { return stopPolling; }, [stopPolling]);

  // Non-streaming scan (curated)
  const runScanSync = (force = false, cap = capFilter) => {
    stopPolling();
    setLoading(true);
    setProgress(null);
    scannerApi
      .scan(force, cap, source)
      .then(setResult)
      .catch(console.error)
      .finally(() => setLoading(false));
  };

  // Background scan with polling (full NSE)
  const runScanAsync = (cap = capFilter) => {
    stopPolling();
    setLoading(true);
    setProgress({ scanned: 0, total: 0, batch: 0, totalBatches: 0 });

    scannerApi
      .start(cap, source)
      .then(({ scan_id, total }) => {
        const totalBatches = Math.ceil(total / 50);
        setProgress({ scanned: 0, total, batch: 0, totalBatches });

        // Poll every 3 seconds
        pollRef.current = setInterval(async () => {
          try {
            const s = await scannerApi.status(scan_id);
            setProgress({
              scanned: s.scanned,
              total: s.total,
              batch: s.batch,
              totalBatches: s.total_batches,
            });

            if (s.status === "complete") {
              stopPolling();
              const data = await scannerApi.result(scan_id);
              setResult(data);
              setLoading(false);
              setProgress(null);
            }
          } catch (err) {
            stopPolling();
            setLoading(false);
            setProgress(null);
          }
        }, 3000);
      })
      .catch((err) => {
        console.error(err);
        setLoading(false);
        setProgress(null);
      });
  };

  const runScan = (force = false, cap = capFilter) => {
    if (source === "nse-all") {
      runScanAsync(cap);
    } else {
      runScanSync(force, cap);
    }
  };

  useEffect(() => { runScan(); }, []);

  const handleCapChange = (cap: CapFilter) => {
    setCapFilter(cap);
    runScan(true, cap);
  };

  const handleSourceChange = (newSource: Source) => {
    stopPolling();
    setLoading(false);
    setProgress(null);
    setSource(newSource);
    setResult(null);
  };

  const handleAddToWatchlist = async (ticker: string) => {
    setAdding(ticker);
    try {
      await stockApi.add(ticker);
      alert(`${ticker} added to watchlist`);
    } catch (err: any) {
      alert(err.message);
    } finally {
      setAdding(null);
    }
  };

  const filtered = result?.stocks.filter(
    (s) => signalFilter === "ALL" || s.signal === signalFilter
  ) || [];

  const signalColor = (signal: string) => {
    if (signal === "BUY") return "bg-green-900/50 text-green-400 border-green-700";
    if (signal === "SELL") return "bg-red-900/50 text-red-400 border-red-700";
    return "bg-amber-900/50 text-amber-400 border-amber-700";
  };

  const signalBg = (signal: string) => {
    if (signal === "BUY") return "hover:bg-green-900/20";
    if (signal === "SELL") return "hover:bg-red-900/20";
    return "hover:bg-gray-800/50";
  };

  const capBadge = (cap: string) => {
    if (cap === "LARGECAP") return "bg-blue-900/50 text-blue-400 border-blue-700";
    if (cap === "MIDCAP") return "bg-purple-900/50 text-purple-400 border-purple-700";
    return "bg-amber-900/50 text-amber-400 border-amber-700";
  };

  const capLabel: Record<string, string> = { LARGECAP: "Large", MIDCAP: "Mid", SMALLCAP: "Small" };

  const capTabs: { label: string; value: CapFilter }[] = [
    { label: "All Stocks", value: "ALL" },
    { label: "LargeCap", value: "LARGECAP" },
    { label: "MidCap", value: "MIDCAP" },
    { label: "SmallCap", value: "SMALLCAP" },
  ];

  const progressPct = progress && progress.total > 0
    ? Math.round((progress.scanned / progress.total) * 100)
    : 0;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Market Scanner</h1>
          <p className="text-gray-400 text-sm mt-1">
            {source === "nse-all"
              ? "Full NSE market scan (~2000+ stocks). Runs in background."
              : `Curated list of ${result?.total_scanned || "70+"} top stocks.`
            }
          </p>
        </div>
        <button
          onClick={() => runScan(true)}
          disabled={loading}
          className="px-5 py-2.5 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 rounded-lg font-medium text-sm transition-colors"
        >
          {loading ? "Scanning..." : "Scan Market"}
        </button>
      </div>

      {/* Source Toggle */}
      <div className="flex items-center gap-4">
        <span className="text-sm text-gray-400">Scan source:</span>
        <div className="flex rounded-lg overflow-hidden border border-gray-700">
          <button
            onClick={() => handleSourceChange("curated")}
            className={`px-4 py-1.5 text-sm font-medium transition-colors ${
              source === "curated" ? "bg-blue-600 text-white" : "bg-gray-800 text-gray-400 hover:bg-gray-700"
            }`}
          >
            Curated (~70)
          </button>
          <button
            onClick={() => handleSourceChange("nse-all")}
            className={`px-4 py-1.5 text-sm font-medium transition-colors ${
              source === "nse-all" ? "bg-blue-600 text-white" : "bg-gray-800 text-gray-400 hover:bg-gray-700"
            }`}
          >
            Full NSE List
          </button>
        </div>
      </div>

      {/* Market Cap Tabs */}
      <div className="flex gap-2">
        {capTabs.map((tab) => (
          <button
            key={tab.value}
            onClick={() => handleCapChange(tab.value)}
            disabled={loading}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors disabled:opacity-50 ${
              capFilter === tab.value
                ? "bg-blue-600 text-white"
                : "bg-gray-800 text-gray-400 hover:bg-gray-700 hover:text-white"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Progress Bar (polling scans) */}
      {progress && (
        <div className="bg-gray-900 rounded-lg border border-gray-800 p-5 space-y-3">
          <div className="flex items-center justify-between text-sm">
            <span className="text-gray-400">
              Scanning batch {progress.batch}/{progress.totalBatches}
            </span>
            <span className="text-white font-medium">
              {progress.scanned.toLocaleString()} / {progress.total.toLocaleString()} stocks ({progressPct}%)
            </span>
          </div>
          <div className="w-full bg-gray-800 rounded-full h-3">
            <div
              className="h-3 rounded-full bg-blue-500 transition-all duration-300"
              style={{ width: `${progressPct}%` }}
            />
          </div>
          <p className="text-xs text-gray-500">
            Full NSE scan takes 5-10 minutes. Progress updates every 3 seconds.
          </p>
        </div>
      )}

      {/* Signal Summary Cards */}
      {result && (
        <div className="grid grid-cols-3 gap-4">
          <button
            onClick={() => setSignalFilter("BUY")}
            className={`rounded-lg p-4 border text-left transition-colors ${signalFilter === "BUY" ? "border-green-500 bg-green-900/20" : "border-gray-800 bg-gray-900 hover:bg-gray-800"}`}
          >
            <p className="text-sm text-green-400 font-medium">BUY Signals</p>
            <p className="text-3xl font-bold text-green-400 mt-1">{result.summary.buy}</p>
          </button>
          <button
            onClick={() => setSignalFilter("HOLD")}
            className={`rounded-lg p-4 border text-left transition-colors ${signalFilter === "HOLD" ? "border-amber-500 bg-amber-900/20" : "border-gray-800 bg-gray-900 hover:bg-gray-800"}`}
          >
            <p className="text-sm text-amber-400 font-medium">HOLD</p>
            <p className="text-3xl font-bold text-amber-400 mt-1">{result.summary.hold}</p>
          </button>
          <button
            onClick={() => setSignalFilter("SELL")}
            className={`rounded-lg p-4 border text-left transition-colors ${signalFilter === "SELL" ? "border-red-500 bg-red-900/20" : "border-gray-800 bg-gray-900 hover:bg-gray-800"}`}
          >
            <p className="text-sm text-red-400 font-medium">SELL Signals</p>
            <p className="text-3xl font-bold text-red-400 mt-1">{result.summary.sell}</p>
          </button>
        </div>
      )}

      {signalFilter !== "ALL" && (
        <button onClick={() => setSignalFilter("ALL")} className="text-sm text-blue-400 hover:text-blue-300">
          Show all signals
        </button>
      )}

      {/* Loading (non-streaming) */}
      {loading && !progress && (
        <div className="text-center py-12">
          <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-blue-400 mb-3"></div>
          <p className="text-gray-400">Scanning stocks... This may take a minute.</p>
        </div>
      )}

      {/* Results Table */}
      {!loading && filtered.length > 0 && (
        <div className="bg-gray-900 rounded-lg border border-gray-800 overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="text-left text-sm text-gray-400 border-b border-gray-800">
                <th className="p-4">Stock</th>
                <th className="p-4">Cap</th>
                <th className="p-4 text-right">Price (INR)</th>
                <th className="p-4 text-right">Change</th>
                <th className="p-4 text-right">RSI</th>
                <th className="p-4 text-center">Signal</th>
                <th className="p-4 text-right">Confidence</th>
                <th className="p-4">Reasons</th>
                <th className="p-4 text-right">Action</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((s) => (
                <tr key={s.ticker} className={`border-b border-gray-800 last:border-0 ${signalBg(s.signal)}`}>
                  <td className="p-4">
                    <div>
                      <span className="font-bold text-white">{s.ticker.replace(/\.(NS|BO)$/, "")}</span>
                      <span className={`ml-1.5 text-[10px] px-1.5 py-0.5 rounded font-medium inline-block align-middle ${s.exchange === "BSE" ? "bg-purple-900/50 text-purple-400 border border-purple-700" : "bg-blue-900/50 text-blue-400 border border-blue-700"}`}>
                        {s.exchange}
                      </span>
                      <span className="block text-gray-500 text-xs mt-0.5">{s.name}</span>
                    </div>
                  </td>
                  <td className="p-4">
                    {s.market_cap && (
                      <span className={`text-[10px] px-1.5 py-0.5 rounded font-medium border ${capBadge(s.market_cap)}`}>
                        {capLabel[s.market_cap] || s.market_cap}
                      </span>
                    )}
                  </td>
                  <td className="p-4 text-right font-mono text-white">
                    ₹{s.price.toLocaleString(undefined, { minimumFractionDigits: 2 })}
                  </td>
                  <td className={`p-4 text-right font-medium ${s.change_pct >= 0 ? "text-green-400" : "text-red-400"}`}>
                    {s.change_pct >= 0 ? "+" : ""}{s.change_pct.toFixed(2)}%
                  </td>
                  <td className="p-4 text-right">
                    {s.rsi != null ? (
                      <span className={s.rsi > 70 ? "text-red-400" : s.rsi < 30 ? "text-green-400" : "text-gray-300"}>
                        {s.rsi.toFixed(1)}
                      </span>
                    ) : "—"}
                  </td>
                  <td className="p-4 text-center">
                    <span className={`px-3 py-1 rounded-full text-xs font-bold border ${signalColor(s.signal)}`}>
                      {s.signal}
                    </span>
                  </td>
                  <td className="p-4 text-right text-sm">
                    {s.confidence.toFixed(0)}%
                  </td>
                  <td className="p-4 text-xs text-gray-400 max-w-[200px]">
                    {s.reasons.length > 0 ? s.reasons.join(", ") : "—"}
                  </td>
                  <td className="p-4 text-right">
                    <button
                      onClick={() => handleAddToWatchlist(s.ticker)}
                      disabled={adding === s.ticker}
                      className="px-3 py-1.5 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 rounded text-xs font-medium transition-colors"
                    >
                      {adding === s.ticker ? "..." : "+ Add"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {!loading && result && filtered.length === 0 && (
        <div className="text-center py-12 text-gray-500">
          No {signalFilter !== "ALL" ? signalFilter : ""} signals found in this scan.
        </div>
      )}
    </div>
  );
}
