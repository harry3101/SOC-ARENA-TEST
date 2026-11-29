import { LockKeyhole } from "lucide-react";

/**
 * Non-dismissible participant hold screen. It deliberately renders no
 * controls: the only way out is the operations console releasing the lock.
 */
export function BreakLockOverlay() {
  return (
    <div
      role="alertdialog"
      aria-modal="true"
      aria-label="Simulation paused for a mandatory break"
      className="fixed inset-0 z-[100] grid place-items-center overflow-hidden bg-soc-bg/95 p-4 backdrop-blur-md"
    >
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(700px_360px_at_50%_20%,rgba(245,158,11,0.12),transparent_65%)]" />
      <div className="pointer-events-auto relative w-full max-w-lg rounded-2xl border-2 border-soc-amber/45 bg-soc-panel p-8 text-center shadow-[0_0_70px_rgba(245,158,11,0.16)]">
        <div className="mx-auto grid h-16 w-16 place-items-center rounded-full border border-soc-amber/40 bg-soc-amber/10 text-soc-amber">
          <LockKeyhole className="h-8 w-8" />
        </div>

        <p className="mt-5 inline-flex items-center rounded border border-soc-amber/30 bg-soc-amber/10 px-3 py-1 font-mono text-[10px] font-bold uppercase tracking-[0.2em] text-soc-amber">
          Arena operations hold
        </p>
        <h1 className="mt-3 text-2xl font-semibold tracking-tight text-white">
          SIMULATION PAUSED — MANDATORY BREAK
        </h1>
        <p className="mt-3 text-sm leading-6 text-soc-muted">
          All telemetry streams, phase timers, and answer submissions are frozen
          by SOC Arena Command. This console resumes automatically when
          operations unlock the session.
        </p>

        <div className="soc-inset mt-6 flex items-center justify-center gap-3 px-4 py-3 font-mono text-xs text-soc-text">
          <span className="relative flex h-2.5 w-2.5">
            <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-soc-amber opacity-70" />
            <span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-soc-amber" />
          </span>
          AWAITING COMMAND UNLOCK SIGNAL…
        </div>
      </div>
    </div>
  );
}
