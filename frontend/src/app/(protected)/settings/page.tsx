// Step 11: Settings page — Telegram config + user preferences
"use client";
import { useState, useEffect } from "react";
import { useAuth } from "@/hooks/useAuth";
import { alertApi } from "@/lib/api";

export default function SettingsPage() {
  const { user, refreshUser } = useAuth();
  const [telegramChatId, setTelegramChatId] = useState("");
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");

  useEffect(() => {
    if (user?.profile) {
      setTelegramChatId(user.profile.telegram_chat_id || "");
    }
  }, [user]);

  const handleSave = async () => {
    setSaving(true);
    setMessage("");
    try {
      const token = localStorage.getItem("access_token");
      const res = await fetch(`/api/auth/profile/`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ telegram_chat_id: telegramChatId }),
      });
      if (res.ok) {
        setMessage("Settings saved successfully");
        refreshUser();
      } else {
        setMessage("Failed to save settings");
      }
    } catch {
      setMessage("Failed to save settings");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="max-w-2xl space-y-6">
      <h1 className="text-2xl font-bold">Settings</h1>

      {/* Telegram Configuration */}
      <div className="bg-gray-900 rounded-lg p-6 border border-gray-800 space-y-4">
        <h2 className="text-lg font-semibold">Telegram Alerts</h2>
        <p className="text-gray-400 text-sm">
          Configure your Telegram chat ID to receive stock alerts. Message the bot @userinfobot on Telegram to find your chat ID.
        </p>

        <div>
          <label className="block text-sm text-gray-400 mb-1">Telegram Chat ID</label>
          <input
            type="text"
            value={telegramChatId}
            onChange={(e) => setTelegramChatId(e.target.value)}
            placeholder="e.g., 123456789"
            className="w-full px-4 py-2.5 bg-gray-800 border border-gray-700 rounded-lg focus:outline-none focus:border-blue-500 text-white"
          />
        </div>

        <div className="flex items-center gap-4">
          <button
            onClick={handleSave}
            disabled={saving}
            className="px-6 py-2.5 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 rounded-lg font-medium transition-colors"
          >
            {saving ? "Saving..." : "Save Settings"}
          </button>
          <button
            onClick={() => alertApi.testTelegram().then((r) => alert(r.message)).catch((e) => alert(e.message))}
            className="px-6 py-2.5 bg-gray-800 hover:bg-gray-700 rounded-lg font-medium transition-colors"
          >
            Send Test Alert
          </button>
        </div>

        {message && (
          <p className={`text-sm ${message.includes("success") ? "text-green-400" : "text-red-400"}`}>
            {message}
          </p>
        )}
      </div>

      {/* Account Info */}
      <div className="bg-gray-900 rounded-lg p-6 border border-gray-800 space-y-4">
        <h2 className="text-lg font-semibold">Account</h2>
        <div className="space-y-2 text-sm">
          <div className="flex justify-between">
            <span className="text-gray-400">Email</span>
            <span>{user?.email}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-gray-400">Username</span>
            <span>{user?.username}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-gray-400">Name</span>
            <span>{user?.first_name} {user?.last_name}</span>
          </div>
        </div>
      </div>
    </div>
  );
}
