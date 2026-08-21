import { useState } from "react";
import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useAuth } from "@/context/AuthContext";

export const Route = createFileRoute("/login")({
  component: LoginRoute,
});

function LoginRoute() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      await login(email, password);
      navigate({ to: "/" });
    } catch (err: any) {
      setError(err.message ?? "Could not sign in");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-paper">
      <form onSubmit={submit} className="w-80 rounded-lg border border-border bg-white p-8">
        <div className="mb-6 flex items-center gap-2.5">
          <div className="grid h-7 w-7 place-items-center rounded bg-brand text-[13px] font-bold text-white">
            R
          </div>
          <span className="font-semibold">RDIP</span>
        </div>
        <label className="mb-3.5 block">
          <span className="mb-1.5 block text-[15px] text-ink-muted">Email</span>
          <input
            type="email"
            required
            className="h-9 w-full rounded border border-[#EBEBEB] px-2 text-sm"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </label>
        <label className="mb-5 block">
          <span className="mb-1.5 block text-[15px] text-ink-muted">Password</span>
          <input
            type="password"
            required
            className="h-9 w-full rounded border border-[#EBEBEB] px-2 text-sm"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </label>
        {error && <p className="mb-3.5 text-[15px] text-[#E5595E]">{error}</p>}
        <button
          type="submit"
          disabled={busy}
          className="h-9 w-full rounded bg-brand text-sm font-medium text-white hover:bg-brand-dark disabled:opacity-50"
        >
          {busy ? "Signing in…" : "Sign in"}
        </button>
      </form>
    </div>
  );
}
