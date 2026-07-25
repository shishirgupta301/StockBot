"use client";
import { useEffect, useRef, useCallback, useState } from "react";
import { stockApi } from "@/lib/api";

interface LivePrice {
  price: number;
  change: number;
  change_pct: number;
}

export function useLivePrices(
  enabled = true,
  intervalMs = 15000
): { live: Record<string, LivePrice> | null; loading: boolean; error: string | null } {
  const [live, setLive] = useState<Record<string, LivePrice> | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const mountedRef = useRef(true);
  const timerRef = useRef<ReturnType<typeof setTimeout>>();

  const fetchPrices = useCallback(async () => {
    if (!mountedRef.current) return;
    try {
      setLoading(true);
      const data = await stockApi.livePrices();
      if (mountedRef.current) {
        setLive(data);
        setError(null);
      }
    } catch (err: any) {
      if (mountedRef.current) {
        setError(err.message);
      }
    } finally {
      if (mountedRef.current) setLoading(false);
    }
  }, []);

  useEffect(() => {
    mountedRef.current = true;
    if (!enabled) return;

    fetchPrices();

    const tick = () => {
      fetchPrices();
      timerRef.current = setTimeout(tick, intervalMs);
    };
    timerRef.current = setTimeout(tick, intervalMs);

    return () => {
      mountedRef.current = false;
      if (timerRef.current) clearTimeout(timerRef.current);
    };
  }, [enabled, intervalMs, fetchPrices]);

  return { live, loading, error };
}
