import { useId, useState, type FormEvent } from "react";
import {
  ArrowRight,
  Eye,
  EyeOff,
  KeyRound,
  LockKeyhole,
  Mail,
  Radio,
  ShieldCheck,
  Siren,
  Trophy,
  UserRound,
  Users,
} from "lucide-react";

import { useAuth } from "@/app/providers/auth-context";

function BrandMark() {
  return (
    <div className="flex items-center gap-3">
      <span className="relative grid h-11 w-11 place-items-center rounded-xl border border-arena-accent/30 bg-arena-accent/10 text-arena-accent">
        <ShieldCheck className="h-5 w-5" />
        <span className="absolute -right-0.5 -top-0.5 h-2 w-2 rounded-full bg-arena-accent shadow-[0_0_10px_2px_rgba(45,212,191,0.55)]" />
      </span>
      <div className="leading-tight">
        <p className="text-sm font-semibold tracking-[0.16em] text-arena-text">
          SOC ARENA
        </p>
        <p className="text-[10px] font-medium uppercase tracking-[0.22em] text-arena-dim">
          JWT participant access
        </p>
      </div>
    </div>
  );
}

export function LoginScreen() {
  const { login, register } = useAuth();
  const formId = useId();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [loginValue, setLoginValue] = useState("");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const result =
        mode === "login"
          ? await login({ login: loginValue, password })
          : await register({
              username,
              email,
              password,
              displayName: displayName || undefined,
            });
      if (!result.ok) setError(result.error);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden px-4 py-10 sm:px-6">
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(800px_420px_at_12%_0%,rgba(45,212,191,0.12),transparent_65%),radial-gradient(700px_380px_at_100%_10%,rgba(96,165,250,0.10),transparent_60%)]" />

      <div className="relative grid w-full max-w-5xl gap-5 lg:grid-cols-[1.08fr_0.92fr]">
        <section className="panel hidden flex-col justify-between overflow-hidden p-8 lg:flex">
          <div>
            <BrandMark />
            <p className="mt-10 text-[10px] font-semibold uppercase tracking-[0.24em] text-arena-accent">
              Live incident response
            </p>
            <h1 className="mt-2 text-3xl font-semibold leading-tight tracking-tight text-arena-text">
              Enter the arena.
              <br />
              Defend the network.
            </h1>
            <p className="mt-3 max-w-md text-sm leading-6 text-arena-muted">
              Sign in with your own account. Progress, events, and scoring stay
              isolated per user — two analysts never share the same simulator
              session.
            </p>
          </div>

          <div className="mt-8 grid gap-2.5 sm:grid-cols-2">
            {[
              { icon: <Radio className="h-4 w-4" />, label: "Live telemetry" },
              { icon: <Siren className="h-4 w-4" />, label: "Attacker progression" },
              { icon: <Trophy className="h-4 w-4" />, label: "Verified scoring" },
              { icon: <Users className="h-4 w-4" />, label: "Per-user isolation" },
            ].map((item) => (
              <div
                key={item.label}
                className="flex items-center gap-2.5 rounded-lg border border-arena-border-soft bg-arena-bg/45 px-3 py-2.5 text-xs text-arena-muted"
              >
                <span className="text-arena-accent">{item.icon}</span>
                {item.label}
              </div>
            ))}
          </div>

          <p className="mt-8 flex items-start gap-2 border-t border-arena-border-soft pt-4 text-[10px] leading-5 text-arena-dim">
            <LockKeyhole className="mt-0.5 h-3.5 w-3.5 shrink-0 text-arena-accent" />
            Accounts and passwords are stored in the SOC Arena database. JWT
            access tokens authorize every simulator API call.
          </p>
        </section>

        <section className="panel p-5 sm:p-7">
          <div className="lg:hidden">
            <BrandMark />
          </div>

          <div className="mt-6 lg:mt-0">
            <p className="text-[10px] font-semibold uppercase tracking-[0.22em] text-arena-accent">
              {mode === "login" ? "Participant login" : "Create account"}
            </p>
            <h2 className="mt-1.5 text-2xl font-semibold tracking-tight text-arena-text">
              {mode === "login" ? "Join the mission" : "Register for the arena"}
            </h2>
            <p className="mt-1.5 text-xs leading-5 text-arena-muted">
              {mode === "login"
                ? "Use your username or email and password. Your JWT session lasts up to 24 hours."
                : "Choose a unique username. Your simulator progress will only belong to this account."}
            </p>
          </div>

          <div className="mt-4 flex gap-2 rounded-lg border border-arena-border-soft bg-arena-bg/40 p-1">
            <button
              type="button"
              className={`flex-1 rounded-md px-3 py-2 text-xs font-medium transition ${
                mode === "login"
                  ? "bg-arena-accent/15 text-arena-accent"
                  : "text-arena-muted hover:text-arena-text"
              }`}
              onClick={() => {
                setMode("login");
                setError(null);
              }}
            >
              Sign in
            </button>
            <button
              type="button"
              className={`flex-1 rounded-md px-3 py-2 text-xs font-medium transition ${
                mode === "register"
                  ? "bg-arena-accent/15 text-arena-accent"
                  : "text-arena-muted hover:text-arena-text"
              }`}
              onClick={() => {
                setMode("register");
                setError(null);
              }}
            >
              Register
            </button>
          </div>

          <form className="mt-6 space-y-4" onSubmit={handleSubmit} noValidate>
            {mode === "login" ? (
              <div>
                <label
                  htmlFor={`${formId}-login`}
                  className="mb-1.5 flex items-center gap-1.5 text-[11px] font-medium text-arena-muted"
                >
                  <UserRound className="h-3.5 w-3.5 text-arena-accent" />
                  Username or email
                </label>
                <input
                  id={`${formId}-login`}
                  name="login"
                  className="field"
                  value={loginValue}
                  onChange={(event) => setLoginValue(event.target.value)}
                  placeholder="analyst01 or you@example.com"
                  autoComplete="username"
                  required
                />
              </div>
            ) : (
              <>
                <div>
                  <label
                    htmlFor={`${formId}-username`}
                    className="mb-1.5 flex items-center gap-1.5 text-[11px] font-medium text-arena-muted"
                  >
                    <UserRound className="h-3.5 w-3.5 text-arena-accent" />
                    Username
                  </label>
                  <input
                    id={`${formId}-username`}
                    name="username"
                    className="field font-mono"
                    value={username}
                    onChange={(event) => setUsername(event.target.value)}
                    placeholder="analyst01"
                    autoComplete="username"
                    autoCapitalize="none"
                    spellCheck={false}
                    required
                  />
                </div>
                <div>
                  <label
                    htmlFor={`${formId}-email`}
                    className="mb-1.5 flex items-center gap-1.5 text-[11px] font-medium text-arena-muted"
                  >
                    <Mail className="h-3.5 w-3.5 text-arena-accent" />
                    Email
                  </label>
                  <input
                    id={`${formId}-email`}
                    name="email"
                    type="email"
                    className="field"
                    value={email}
                    onChange={(event) => setEmail(event.target.value)}
                    placeholder="you@example.com"
                    autoComplete="email"
                    required
                  />
                </div>
                <div>
                  <label
                    htmlFor={`${formId}-display`}
                    className="mb-1.5 flex items-center gap-1.5 text-[11px] font-medium text-arena-muted"
                  >
                    <Users className="h-3.5 w-3.5 text-arena-accent" />
                    Display name (optional)
                  </label>
                  <input
                    id={`${formId}-display`}
                    name="displayName"
                    className="field"
                    value={displayName}
                    onChange={(event) => setDisplayName(event.target.value)}
                    placeholder="Blue Team Alpha"
                    maxLength={60}
                  />
                </div>
              </>
            )}

            <div>
              <label
                htmlFor={`${formId}-password`}
                className="mb-1.5 flex items-center gap-1.5 text-[11px] font-medium text-arena-muted"
              >
                <KeyRound className="h-3.5 w-3.5 text-arena-accent" />
                Password
              </label>
              <div className="relative">
                <input
                  id={`${formId}-password`}
                  name="password"
                  className="field pr-11"
                  type={showPassword ? "text" : "password"}
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder="At least 8 characters"
                  autoComplete={
                    mode === "login" ? "current-password" : "new-password"
                  }
                  minLength={8}
                  required
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((current) => !current)}
                  className="absolute inset-y-0 right-0 grid w-10 place-items-center rounded-r-lg text-arena-dim transition-colors hover:text-arena-text focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-arena-accent/40"
                  aria-label={showPassword ? "Hide password" : "Show password"}
                >
                  {showPassword ? (
                    <EyeOff className="h-4 w-4" />
                  ) : (
                    <Eye className="h-4 w-4" />
                  )}
                </button>
              </div>
            </div>

            {error ? (
              <p
                role="alert"
                className="rounded-lg border border-arena-red/30 bg-arena-red/10 px-3 py-2.5 text-xs leading-5 text-arena-red"
              >
                {error}
              </p>
            ) : null}

            <button type="submit" className="btn-primary w-full" disabled={busy}>
              {busy
                ? "Please wait…"
                : mode === "login"
                  ? "Enter arena"
                  : "Create account"}
              <ArrowRight className="h-4 w-4" />
            </button>
          </form>
        </section>
      </div>
    </div>
  );
}
