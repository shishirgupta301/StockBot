// Step 10: Root layout — wraps all pages with global styles
import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "StockBot — Indian Stock Market Alert Bot",
  description: "Real-time stock alerts, technical indicators, and ML predictions for NSE/BSE stocks",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-gray-950 text-gray-100">
        {children}
      </body>
    </html>
  );
}
