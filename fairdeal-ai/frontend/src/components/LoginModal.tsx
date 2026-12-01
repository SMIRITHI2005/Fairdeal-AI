import React, { useState } from "react";
import { ShieldCheck, X } from "lucide-react";
import { useAuth } from "../hooks/useAuth";

export function LoginModal() {
  const { loginModalOpen, closeLoginModal, signIn } = useAuth();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  if (!loginModalOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await signIn(username, password);
      setPassword("");
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Sign-in failed. Verify credentials.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-aubergine/60 backdrop-blur-sm p-4">
      <div className="w-full max-w-md rounded-xl bg-white border border-aubergine/15 shadow-xl overflow-hidden">
        <div className="bg-aubergine px-6 py-4 flex items-center justify-between text-white">
          <div className="flex items-center gap-2.5">
            <ShieldCheck className="w-5 h-5 text-champagne" />
            <h2 className="text-base font-semibold tracking-tight">Manager Authentication</h2>
          </div>
          <button
            onClick={closeLoginModal}
            className="text-white/70 hover:text-white transition-colors"
            aria-label="Close modal"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          <p className="text-xs text-lavender leading-relaxed">
            Sign in with your configured local dealership manager account to update investigation
            statuses, record audit notes, or run controlled CSV imports.
          </p>

          {error && (
            <div className="rounded-lg border border-terracotta/40 bg-terracotta/10 px-3 py-2 text-xs text-[#9C3D28]">
              {error}
            </div>
          )}

          <div>
            <label className="block text-xs font-medium text-aubergine mb-1">Username</label>
            <input
              type="text"
              required
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="Enter manager username"
              className="w-full rounded-lg border border-aubergine/20 px-3 py-2 text-sm text-aubergine focus:outline-none focus:border-aubergine"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-aubergine mb-1">Password</label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter manager password"
              className="w-full rounded-lg border border-aubergine/20 px-3 py-2 text-sm text-aubergine focus:outline-none focus:border-aubergine"
            />
          </div>

          <div className="pt-2 flex justify-end gap-2">
            <button
              type="button"
              onClick={closeLoginModal}
              className="px-4 py-2 rounded-lg text-xs font-medium text-lavender hover:bg-porcelain"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={loading}
              className="px-4 py-2 rounded-lg text-xs font-semibold bg-aubergine text-champagne hover:bg-aubergine/90 disabled:opacity-60"
            >
              {loading ? "Signing in..." : "Sign In"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
