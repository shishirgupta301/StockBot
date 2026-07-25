export function parseTicker(ticker: string): { base: string; exchange: string } {
  if (ticker.endsWith(".NS")) return { base: ticker.replace(".NS", ""), exchange: "NSE" };
  if (ticker.endsWith(".BO")) return { base: ticker.replace(".BO", ""), exchange: "BSE" };
  return { base: ticker, exchange: "" };
}

export function ExchangeBadge({ ticker }: { ticker: string }) {
  const { exchange } = parseTicker(ticker);
  if (!exchange) return null;
  return (
    <span
      className={`text-[10px] px-1.5 py-0.5 rounded font-medium ${
        exchange === "BSE"
          ? "bg-purple-900/50 text-purple-400 border border-purple-700"
          : "bg-blue-900/50 text-blue-400 border border-blue-700"
      }`}
    >
      {exchange}
    </span>
  );
}
