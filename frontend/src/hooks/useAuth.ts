// Step 10: useAuth hook — provides auth state and actions to components
"use client";
import { useState, useEffect, useCallback } from "react";
import { getProfile, logout as authLogout } from "@/lib/auth";
import type { User } from "@/types";

export function useAuth() {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getProfile()
      .then((data) => setUser(data))
      .catch(() => setUser(null))
      .finally(() => setLoading(false));
  }, []);

  const refreshUser = useCallback(async () => {
    const data = await getProfile();
    setUser(data);
  }, []);

  return { user, loading, refreshUser, logout: authLogout };
}
