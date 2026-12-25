import { useEffect, useState } from "react";
import { LockKeyhole, Sparkles } from "lucide-react";

const DEFENDER_QUOTES = [
  {
    text: "Calm minds catch what rushed eyes miss. Reset, breathe, and come back sharper.",
    author: "SOC Arena Command",
  },
  {
    text: "Every great incident responder knows: the pause between alerts is where clarity is built.",
    author: "Blue Team Playbook",
  },
  {
    text: "Attackers rely on noise and fatigue. Defenders win with patience, precision, and teamwork.",
    author: "Cyber Defense Ethos",
  },
  {
    text: "Look beyond the surface log—every trail leaves a signature when you return with fresh eyes.",
    author: "Threat Hunting Principle",
  },
  {
    text: "Stay steady under pressure. The next phase is yours to read, contain, and command.",
    author: "SOC Arena Command",
  },
];

/**
 * Non-dismissible participant hold screen. It deliberately renders no
 * controls: the only way out is the operations console releasing the lock.
 */
export function BreakLockOverlay() {
  const [quoteIndex, setQuoteIndex] = useState(0);

  useEffect(() => {
    const interval = window.setInterval(() => {
      setQuoteIndex((current) => (current + 1) % DEFENDER_QUOTES.length);
    }, 8000);
    return () => window.clearInterval(interval);
  }, []);

  const activeQuote = DEFENDER_QUOTES[quoteIndex];

  return (
    <div
      role="alertdialog"
      aria-modal="true"
      aria-label="Simulation paused for a mandatory break"
      className="fixed inset-0 z-[100] grid place-items-center overflow-hidden bg-soc-bg/90 p-4 backdrop-blur-xl"
    >
      {/* Ambient tactical glow */}
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(680px_340px_at_50%_18%,rgba(245,158,11,0.16),transparent_65%),radial-gradient(560px_320px_at_50%_88%,rgba(34,211,238,0.10),transparent_65%)]" />

      <div className="pointer-events-auto relative w-full max-w-xl overflow-hidden rounded-2xl border border-soc-amber/40 bg-soc-panel/90 p-7 text-center shadow-[0_0_90px_-15px_rgba(245,158,11,0.28)] backdrop-blur-2xl sm:p-8">
        {/* Top subtle neon accent line */}
        <div className="pointer-events-none absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-soc-amber/80 to-transparent" />

        {/* Organizer & Partner Logos */}
        <div className="mx-auto mb-6 inline-flex flex-wrap items-center justify-center gap-3 rounded-xl border border-white/10 bg-soc-bg/70 px-4 py-2 backdrop-blur-md">
          <div className="flex items-center gap-2">
            <span className="font-mono text-[9px] font-medium uppercase tracking-[0.16em] text-soc-dim">
              Hosted by
            </span>
            <img
              src="/organizer-logo.png"
              alt="Organizer logo"
              className="h-5 w-auto max-w-[100px] object-contain opacity-95"
            />
          </div>

          <span className="h-4 w-px bg-white/15" />

          <div className="flex items-center gap-2">
            <span className="font-mono text-[9px] font-medium uppercase tracking-[0.16em] text-soc-dim">
              Partner
            </span>
            <img
              src="/partner-logo.png"
              alt="Partner logo"
              className="h-5 w-auto max-w-[100px] object-contain opacity-95"
            />
          </div>
        </div>

        {/* Pulsing Lock Emblem */}
        <div className="relative mx-auto flex h-16 w-16 items-center justify-center">
          <span className="absolute inset-0 animate-ping rounded-full border border-soc-amber/35 opacity-30" />
          <span className="relative grid h-16 w-16 place-items-center rounded-full border border-soc-amber/45 bg-soc-amber/10 text-soc-amber shadow-[0_0_25px_rgba(245,158,11,0.25)]">
            <LockKeyhole className="h-7 w-7" />
          </span>
        </div>

        <p className="mt-5 inline-flex items-center gap-1.5 rounded-full border border-soc-amber/35 bg-soc-amber/10 px-3 py-1 font-mono text-[10px] font-bold uppercase tracking-[0.2em] text-soc-amber">
          <span className="h-1.5 w-1.5 rounded-full bg-soc-amber" />
          Arena operations hold
        </p>

        <h1 className="mt-3 text-2xl font-semibold tracking-tight text-white">
          SIMULATION PAUSED — MANDATORY BREAK
        </h1>

        <p className="mx-auto mt-2.5 max-w-md text-sm leading-6 text-soc-muted">
          All telemetry streams, phase timers, and answer submissions are frozen
          by SOC Arena Command. Your console resumes automatically once unlocked.
        </p>

        {/* Rotating Motivational Quote Card */}
        <div className="mt-6 rounded-xl border border-soc-cyan/25 bg-gradient-to-b from-soc-cyan/[0.07] to-soc-bg/60 px-5 py-4 text-left">
          <div className="flex items-center justify-between gap-2">
            <span className="inline-flex items-center gap-1.5 font-mono text-[10px] font-semibold uppercase tracking-[0.18em] text-soc-cyan">
              <Sparkles className="h-3.5 w-3.5" />
              Analyst Mindset
            </span>
            <div className="flex items-center gap-1.5" aria-hidden="true">
              {DEFENDER_QUOTES.map((_, idx) => (
                <span
                  key={idx}
                  className={`h-1.5 rounded-full transition-all duration-300 ${
                    idx === quoteIndex
                      ? "w-4 bg-soc-cyan shadow-[0_0_8px_rgba(34,211,238,0.6)]"
                      : "w-1.5 bg-white/20"
                  }`}
                />
              ))}
            </div>
          </div>

          <blockquote className="mt-2.5 text-sm font-medium italic leading-6 text-white/95">
            “{activeQuote.text}”
          </blockquote>
          <p className="mt-1.5 font-mono text-[10px] uppercase tracking-[0.16em] text-soc-dim">
            — {activeQuote.author}
          </p>
        </div>

        {/* Status Bar */}
        <div className="soc-inset mt-5 flex items-center justify-center gap-3 px-4 py-3 font-mono text-xs tracking-[0.12em] text-soc-text">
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
