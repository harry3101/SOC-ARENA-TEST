import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { Eye, EyeOff, KeyRound, ShieldAlert } from "lucide-react";

import { OPS_ACCESS_KEY, OPS_UNLOCK_STORAGE_KEY } from "@/lib/config";

function readUnlocked(): boolean {
  if (typeof window === "undefined") return false;
  try {
    return window.sessionStorage.getItem(OPS_UNLOCK_STORAGE_KEY) === "1";
  } catch {
    return false;
  }
}

/**
 * Client-side guard for the hidden operations route. This is intentionally
 * separate from participant auth; the backend exposes no admin login endpoint.
 */
export function OpsGate({ children }: { children: ReactNode }) {
  const [unlocked, setUnlocked] = useState(readUnlocked);
  const [accessKey, setAccessKey] = useState("");
  const [showKey, setShowKey] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!unlocked) return;
    document.title = "Ops Command · SOC Arena";
  }, [unlocked]);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!accessKey.trim()) {
      setError("Enter the operations access key.");
      return;
    }
    if (accessKey.trim() !== OPS_ACCESS_KEY) {
      setError("Access denied. The operations key is not valid.");
      setAccessKey("");
      return;
    }
    try {
      window.sessionStorage.setItem(OPS_UNLOCK_STORAGE_KEY, "1");
    } catch {
      // Session storage may be blocked; the in-memory unlock still works.
    }
    setError(null);
    setUnlocked(true);
  }

  if (unlocked) return <>{children}</>;

  return (
    <div className="relative grid min-h-screen place-items-center overflow-hidden bg-soc-bg px-4 py-10">
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(700px_360px_at_50%_0%,rgba(6,182,212,0.10),transparent_65%)]" />

      <div className="relative w-full max-w-sm">
        <div className="mb-4 flex items-center justify-center gap-2.5">
          <span className="grid h-10 w-10 place-items-center rounded-lg border border-soc-cyan/30 bg-soc-cyan/10 text-soc-cyan">
            <ShieldAlert className="h-5 w-5" />
          </span>
          <div className="leading-tight">
            <p className="font-mono text-sm font-bold tracking-[0.18em] text-white">
              SOC ARENA
            </p>
            <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-soc-dim">
              Ops command
            </p>
          </div>
        </div>

        <form
          onSubmit={handleSubmit}
          className="soc-panel space-y-4 p-6"
          noValidate
        >
          <div>
            <p className="font-mono text-[10px] font-bold uppercase tracking-[0.18em] text-soc-cyan">
              Restricted console
            </p>
            <h1 className="mt-1 text-lg font-semibold tracking-tight text-white">
              Operations authorization
            </h1>
            <p className="mt-1.5 text-[11px] leading-5 text-soc-muted">
              This console controls the global break lock, phase timers, and
              participant accounts. Enter the operations key to continue.
            </p>
          </div>

          <label className="block">
            <span className="mb-1.5 flex items-center gap-1.5 font-mono text-[10px] uppercase tracking-[0.1em] text-soc-muted">
              <KeyRound className="h-3.5 w-3.5 text-soc-cyan" />
              Access key
            </span>
            <div className="relative">
              <input
                className="soc-field pr-10 font-mono text-xs"
                type={showKey ? "text" : "password"}
                value={accessKey}
                onChange={(event) => setAccessKey(event.target.value)}
                placeholder="Operations key"
                autoComplete="current-password"
                autoFocus
                required
              />
              <button
                type="button"
                onClick={() => setShowKey((current) => !current)}
                aria-label={showKey ? "Hide access key" : "Show access key"}
                className="absolute inset-y-0 right-0 grid w-9 place-items-center rounded-r-lg text-soc-dim transition-colors hover:text-soc-text"
              >
                {showKey ? (
                  <EyeOff className="h-4 w-4" />
                ) : (
                  <Eye className="h-4 w-4" />
                )}
              </button>
            </div>
          </label>

          {error ? (
            <p
              role="alert"
              className="rounded border border-soc-red/30 bg-soc-red/10 px-2.5 py-2 text-[11px] leading-5 text-soc-red"
            >
              {error}
            </p>
          ) : null}

          <button
            type="submit"
            className="inline-flex h-9 w-full items-center justify-center gap-2 rounded-md border border-soc-cyan/40 bg-soc-cyan/15 px-3 font-mono text-[11px] font-bold uppercase tracking-[0.12em] text-soc-cyan transition-colors hover:bg-soc-cyan/25 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-soc-cyan/40"
          >
            Unlock ops console
          </button>

          <p className="border-t border-soc-border-soft pt-3 font-mono text-[9px] leading-4 text-soc-dim">
            Local client-side guard only. Set VITE_OPS_ACCESS_KEY for a
            deployment-specific key. No backend admin endpoint is called.
          </p>
        </form>
      </div>
    </div>
  );
}
