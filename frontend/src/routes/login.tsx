import { useState } from "react";
import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useAuth } from "@/context/AuthContext";

export const Route = createFileRoute("/login")({
  component: LoginRoute,
});

// Matches backend/app/seed_demo.py — every seeded account uses this
// password. Demo-only convenience: lets you try any role without having
// to go dig up credentials from the README.
const DEMO_PASSWORD = "changeme123";
const GUEST_USERS = [
  { label: "Technical / Admin", email: "admin@rswitch.rw" },
  { label: "Board", email: "board@rswitch.rw" },
  { label: "Compliance", email: "compliance@rswitch.rw" },
  { label: "Participant — Kivu Commercial Bank", email: "ops@kvu.rw" },
  { label: "Participant — Akagera Savings & Credit", email: "ops@aks.rw" },
  { label: "Participant — MobiPesa Rwanda", email: "ops@mob.rw" },
  { label: "Participant — Nyanza Microfinance", email: "ops@nym.rw" },
  { label: "Participant — Rubavu Union SACCO", email: "ops@rus.rw" },
];

function LoginRoute() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const attemptLogin = async (loginEmail: string, loginPassword: string) => {
    setError("");
    setBusy(true);
    try {
      await login(loginEmail, loginPassword);
      navigate({ to: "/" });
    } catch (err: any) {
      setError(err.message ?? "Could not sign in");
    } finally {
      setBusy(false);
    }
  };

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    attemptLogin(email, password);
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

        <label className="mb-5 block">
          <span className="mb-1.5 block text-[15px] text-ink-muted">Quick login (demo)</span>
          <select
            defaultValue=""
            disabled={busy}
            className="h-9 w-full rounded border border-[#EBEBEB] bg-white px-2 text-sm"
            onChange={(e) => {
              const guest = GUEST_USERS.find((g) => g.email === e.target.value);
              if (guest) attemptLogin(guest.email, DEMO_PASSWORD);
            }}
          >
            <option value="" disabled>
              Select a seeded account…
            </option>
            {GUEST_USERS.map((g) => (
              <option key={g.email} value={g.email}>
                {g.label}
              </option>
            ))}
          </select>
        </label>

        <div className="mb-5 flex items-center gap-3 text-[13px] text-ink-muted">
          <div className="h-px flex-1 bg-border" />
          or sign in manually
          <div className="h-px flex-1 bg-border" />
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
