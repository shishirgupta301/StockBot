import Link from "next/link";

const features = [
  {
    icon: "📊",
    title: "Market Scanner",
    desc: "Scan 2000+ NSE/BSE stocks for BUY/SELL signals using RSI, MACD, and trend analysis. Filter by LargeCap, MidCap, SmallCap.",
  },
  {
    icon: "🤖",
    title: "ML Predictions",
    desc: "Ensemble model (Random Forest + XGBoost) predicts next-day price direction with confidence scores.",
  },
  {
    icon: "🔔",
    title: "Smart Alerts",
    desc: "Get notified on Telegram when RSI, MACD, or price thresholds trigger. Never miss an entry or exit.",
  },
  {
    icon: "📈",
    title: "Technical Indicators",
    desc: "RSI, MACD, Bollinger Bands, SMA, ATR, OBV — computed in real-time for every stock in your watchlist.",
  },
  {
    icon: "💼",
    title: "Portfolio Tracker",
    desc: "Track your holdings, average buy price, and real-time P&L. See your total investment performance at a glance.",
  },
  {
    icon: "📋",
    title: "Daily Reports",
    desc: "Automated daily market summary with top movers, signal changes, and portfolio status delivered to Telegram.",
  },
];

export default function HomePage() {
  return (
    <div className="min-h-screen">
      {/* Nav */}
      <nav className="flex items-center justify-between px-8 py-5 border-b border-gray-800/50">
        <div className="flex items-center gap-2">
          <span className="text-xl font-bold text-white">StockBot</span>
          <span className="text-xs bg-blue-600/20 text-blue-400 border border-blue-700/50 px-2 py-0.5 rounded-full font-medium">
            NSE / BSE
          </span>
        </div>
        <div className="flex items-center gap-3">
          <Link
            href="/auth/login"
            className="px-4 py-2 text-sm text-gray-300 hover:text-white transition-colors"
          >
            Sign In
          </Link>
          <Link
            href="/auth/register"
            className="px-5 py-2 text-sm bg-blue-600 hover:bg-blue-700 rounded-lg font-medium transition-colors"
          >
            Get Started
          </Link>
        </div>
      </nav>

      {/* Hero */}
      <section className="px-8 pt-24 pb-20 max-w-5xl mx-auto text-center">
        <div className="inline-block px-3 py-1 bg-blue-900/30 border border-blue-700/40 rounded-full text-blue-400 text-xs font-medium mb-6">
          Real-time Indian stock market intelligence
        </div>
        <h1 className="text-5xl md:text-6xl font-bold leading-tight mb-6">
          Smarter trading with
          <br />
          <span className="text-transparent bg-clip-text bg-gradient-to-r from-blue-400 to-emerald-400">
            ML-powered signals
          </span>
        </h1>
        <p className="text-gray-400 text-lg max-w-2xl mx-auto mb-10 leading-relaxed">
          Scan 2000+ NSE/BSE stocks for technical signals. Get ML predictions,
          smart Telegram alerts, and track your portfolio — all in one place.
        </p>
        <div className="flex items-center justify-center gap-4">
          <Link
            href="/auth/register"
            className="px-8 py-3 bg-blue-600 hover:bg-blue-700 rounded-lg font-medium text-base transition-colors"
          >
            Start Free
          </Link>
          <Link
            href="/auth/login"
            className="px-8 py-3 border border-gray-700 hover:border-gray-500 rounded-lg font-medium text-gray-300 hover:text-white text-base transition-colors"
          >
            Sign In
          </Link>
        </div>
      </section>

      {/* Stats bar */}
      <section className="border-y border-gray-800/50 bg-gray-900/30">
        <div className="max-w-5xl mx-auto px-8 py-8 grid grid-cols-2 md:grid-cols-4 gap-8 text-center">
          {[
            { val: "2000+", label: "NSE Stocks" },
            { val: "2", label: "ML Models" },
            { val: "7+", label: "Indicators" },
            { val: "24/7", label: "Monitoring" },
          ].map((s) => (
            <div key={s.label}>
              <p className="text-2xl font-bold text-white">{s.val}</p>
              <p className="text-sm text-gray-500 mt-1">{s.label}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Features */}
      <section className="px-8 py-20 max-w-5xl mx-auto">
        <h2 className="text-3xl font-bold text-center mb-12">Everything you need</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {features.map((f) => (
            <div
              key={f.title}
              className="bg-gray-900 border border-gray-800 rounded-xl p-6 hover:border-gray-700 transition-colors"
            >
              <div className="text-3xl mb-4">{f.icon}</div>
              <h3 className="font-semibold text-lg mb-2">{f.title}</h3>
              <p className="text-gray-400 text-sm leading-relaxed">{f.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* How it works */}
      <section className="px-8 py-20 border-t border-gray-800/50 bg-gray-900/20">
        <div className="max-w-5xl mx-auto">
          <h2 className="text-3xl font-bold text-center mb-12">How it works</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {[
              {
                step: "1",
                title: "Add stocks",
                desc: "Search and add NSE/BSE stocks to your watchlist. Or scan the full market.",
              },
              {
                step: "2",
                title: "Train models",
                desc: "ML models learn from 3 months of price history. RSI, MACD, SMA features.",
              },
              {
                step: "3",
                title: "Get signals",
                desc: "BUY/SELL/HOLD predictions with confidence scores. Telegram alerts in real-time.",
              },
            ].map((s) => (
              <div key={s.step} className="text-center">
                <div className="w-10 h-10 rounded-full bg-blue-600 flex items-center justify-center text-white font-bold mx-auto mb-4">
                  {s.step}
                </div>
                <h3 className="font-semibold mb-2">{s.title}</h3>
                <p className="text-gray-400 text-sm">{s.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="px-8 py-20 max-w-3xl mx-auto text-center">
        <h2 className="text-3xl font-bold mb-4">Ready to trade smarter?</h2>
        <p className="text-gray-400 mb-8">
          Free to use. No credit card required. Deploy with Docker in minutes.
        </p>
        <Link
          href="/auth/register"
          className="inline-block px-10 py-3 bg-blue-600 hover:bg-blue-700 rounded-lg font-medium text-base transition-colors"
        >
          Get Started Free
        </Link>
      </section>

      {/* Footer */}
      <footer className="border-t border-gray-800/50 px-8 py-6">
        <div className="max-w-5xl mx-auto flex items-center justify-between text-sm text-gray-500">
          <span>StockBot &copy; 2026</span>
          <span>Built with Django + FastAPI + Next.js</span>
        </div>
      </footer>
    </div>
  );
}
