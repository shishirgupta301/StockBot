// Step 12: Predictions page — ML signals grid with BUY/SELL/HOLD badges
"use client";
import { useEffect, useState } from "react";
import { predictionApi, stockApi } from "@/lib/api";
import { useLivePrices } from "@/hooks/useLivePrices";
import { parseTicker, ExchangeBadge } from "@/lib/utils";
import type { Prediction, Stock } from "@/types";

export default function PredictionsPage() {
  const [predictions, setPredictions] = useState<Prediction[]>([]);
  const [stocks, setStocks] = useState<Stock[]>([]);
  const [loading, setLoading] = useState(true);
  const [training, setTraining] = useState<string | null>(null);
  const [trainingAll, setTrainingAll] = useState(false);

  const { live } = useLivePrices(stocks.length > 0, 15000);

  const load = async () => {
    try {
      const [preds, stks] = await Promise.all([
        predictionApi.list(),
        stockApi.list(),
      ]);
      setPredictions(preds);
      setStocks(stks);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const predictedTickers = new Set(predictions.map((p) => p.ticker));
  const untrainedStocks = stocks.filter((s) => !predictedTickers.has(s.ticker));

  const handleTrain = async (ticker: string) => {
    setTraining(ticker);
    try {
      await predictionApi.train(ticker, true);
      await load();
    } catch (err: any) {
      alert(err.message);
    } finally {
      setTraining(null);
    }
  };

  const handleTrainAll = async () => {
    setTrainingAll(true);
    try {
      const result = await predictionApi.trainAll();
      alert(result.message);
      await load();
    } catch (err: any) {
      alert(err.message);
    } finally {
      setTrainingAll(false);
    }
  };

  const signalColor = (signal: string) => {
    if (signal === "BUY") return "bg-green-900/50 text-green-400 border-green-700";
    if (signal === "SELL") return "bg-red-900/50 text-red-400 border-red-700";
    return "bg-amber-900/50 text-amber-400 border-amber-700";
  };

  if (loading) return <div className="text-gray-400">Loading predictions...</div>;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">ML Predictions</h1>
          <p className="text-gray-400 text-sm mt-1">
            Ensemble model (Random Forest + XGBoost) predictions for next-day price direction.
          </p>
        </div>
        <button
          onClick={handleTrainAll}
          disabled={trainingAll || stocks.length === 0}
          className="px-5 py-2.5 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 rounded-lg font-medium text-sm transition-colors whitespace-nowrap"
        >
          {trainingAll ? "Training All..." : "Train All Models"}
        </button>
      </div>

      {/* Predictions */}
      {predictions.length === 0 && untrainedStocks.length === 0 ? (
        <div className="bg-gray-900 rounded-lg p-8 border border-gray-800 text-center">
          <p className="text-gray-400">No stocks in watchlist. Add stocks first.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {predictions.map((p) => {
            const lp = live?.[p.ticker];
            const price = lp?.price ?? p.current_price;
            return (
            <div key={p.id} className="bg-gray-900 rounded-lg p-5 border border-gray-800">
              <div className="flex items-center justify-between mb-3">
                <h3 className="font-bold flex items-center gap-1.5">
                  {p.name || parseTicker(p.ticker).base}
                  <ExchangeBadge ticker={p.ticker} />
                </h3>
                <span className={`px-3 py-1 rounded-full text-sm font-bold border ${signalColor(p.signal)}`}>
                  {p.signal}
                </span>
              </div>

              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-gray-400">Confidence</span>
                  <span className="font-medium">{p.confidence.toFixed(1)}%</span>
                </div>
                <div className="w-full bg-gray-800 rounded-full h-2">
                  <div
                    className={`h-2 rounded-full ${p.signal === "BUY" ? "bg-green-500" : p.signal === "SELL" ? "bg-red-500" : "bg-amber-500"}`}
                    style={{ width: `${p.confidence}%` }}
                  />
                </div>
                <div className="flex justify-between text-gray-400">
                  <span>Current Price</span>
                  <span>INR {price?.toLocaleString() || "—"}</span>
                </div>
                <div className="flex justify-between text-gray-400">
                  <span>Model</span>
                  <span>{p.model_name}</span>
                </div>
                <div className="flex justify-between text-gray-400">
                  <span>Date</span>
                  <span>{new Date(p.created_at).toLocaleDateString()}</span>
                </div>
              </div>

              <button
                onClick={() => handleTrain(p.ticker)}
                disabled={training === p.ticker}
                className="w-full mt-4 py-2 bg-gray-800 hover:bg-gray-700 disabled:opacity-50 rounded text-sm text-gray-300 transition-colors"
              >
                {training === p.ticker ? "Training..." : "Retrain Model"}
              </button>
            </div>
            );
          })}

          {/* Untrained stocks */}
          {untrainedStocks.map((s) => (
            <div key={s.ticker} className="bg-gray-900 rounded-lg p-5 border border-dashed border-gray-700">
              <div className="flex items-center justify-between mb-3">
                <h3 className="font-bold text-gray-300 flex items-center gap-1.5">
                {s.name || parseTicker(s.ticker).base}
                <ExchangeBadge ticker={s.ticker} />
              </h3>
                <span className="px-3 py-1 rounded-full text-sm font-bold border border-gray-600 text-gray-400 bg-gray-800">
                  NO MODEL
                </span>
              </div>
              <p className="text-gray-500 text-sm mb-4">{s.name || "No model trained yet"}</p>
              <button
                onClick={() => handleTrain(s.ticker)}
                disabled={training === s.ticker}
                className="w-full py-2 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 rounded text-sm font-medium transition-colors"
              >
                {training === s.ticker ? "Training..." : "Train Model"}
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
