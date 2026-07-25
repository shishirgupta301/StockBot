"use client";
import { useEffect } from "react";
import { startAuthWatchdog } from "@/lib/auth";

export default function AuthWatchdog() {
  useEffect(() => {
    const cleanup = startAuthWatchdog();
    return cleanup;
  }, []);
  return null;
}
