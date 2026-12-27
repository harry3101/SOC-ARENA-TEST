import { useEffect, useState } from "react";
import { Clock3, LockKeyhole, ShieldCheck, Sparkles } from "lucide-react";

import { useOps } from "@/app/providers/ops-context";
import { ConsoleBackdrop } from "@/components/layout/ConsoleBackdrop";

const WAITING_QUOTES = [
  {
    text: "Every great defender starts with patience. Study the noise, trust the telemetry, and wait for the signal.",
    author: "SOC Arena Command",
  },
  {
    text: "Attack chains unravel when analysts stay calm under pressure and verify every clue before acting.",
    author: "Blue Team Playbook",
  },
  {
    text: "Zero shortcuts, zero guesswork — just sharp instincts, clean correlation, and decisive response.",
    author: "Incident Response Ethos",
  },
  {
    text: "The best time to prepare your mind for a breach is the quiet minute before the first alert fires.",
    author: "Threat Hunting Principle",
  },
  {
    text: "Teamwork turns scattered logs into a complete story. Get ready to defend the network.",
    author: "SOC Arena Command",
  },
];

function splitCountdown(remainingMs: number) {
  const totalSeconds = Math.max(0, Math.ceil(remainingMs / 1000));
  const hours = Math.floor(totalSeconds / 3600);
  const minutes = Math.floor((totalSeconds % 3600) / 60);
  const seconds = totalSeconds % 60;
  return {
    hours: String(hours).padStart(2, "0"),
    minutes: String(minutes).padStart(2, "0"),
    seconds: String(seconds).padStart(2, "0"),
    totalSeconds,
  };
}

/**
 * Pre-event participant welcome & countdown screen.
 * Deliberately exposes no login form, skip button, or bypass control.
 * Login opens automatically when the countdown expires or when Operations
 * Command closes the welcome page from the Ops Panel.
 */
export function WelcomePage() {
  const { state } = useOps();
  const startsAt = state.welcomeGate.startsAt;
  const [now, setNow] = useState(() => Date.now());
  const [quoteIndex, setQuoteIndex] = useState(0);

  useEffect(() => {
    const clock = window.setInterval(() => {
      setNow(Date.now());
    }, 1000);
    return () => window.clearInterval(clock);
  }, []);

  useEffect(() => {
    const rotator = window.setInterval(() => {
      setQuoteIndex((current) => (current + 1) % WAITING_QUOTES.length);
    }, 7000);
    return () => window.clearInterval(rotator);
  }, []);

  const hasTimer = startsAt != null;
  const remainingMs = hasTimer ? Math.max(0, startsAt - now) : 0;
  const time = splitCountdown(remainingMs);
  const activeQuote = WAITING_QUOTES[quoteIndex];

  const startLabel = hasTimer
    ? new Intl.DateTimeFormat("en-IN", {
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
        hour12: true,
        timeZone: "Asia/Kolkata",
      }).format(new Date(startsAt))
    : null;

  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden bg-soc-bg px-4 py-10 text-soc-text sm:px-6">
      <ConsoleBackdrop />

      <div
        role="region"
        aria-label="Hackathon welcome and launch countdown"
        className="pointer-events-auto relative w-full max-w-2xl overflow-hidden rounded-2xl border border-soc-cyan/35 bg-soc-panel/90 p-6 text-center shadow-[0_0_95px_-18px_rgba(34,211,238,0.28)] backdrop-blur-2xl sm:p-9"
      >
        {/* Top subtle neon accent line */}
        <div className="pointer-events-none absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-soc-cyan/80 to-transparent" />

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

        {/* Status Emblem */}
        <div className="relative mx-auto flex h-16 w-16 items-center justify-center">
          <span className="absolute inset-0 animate-ping rounded-full border border-soc-cyan/35 opacity-25" />
          <span className="relative grid h-16 w-16 place-items-center rounded-full border border-soc-cyan/45 bg-soc-cyan/10 text-soc-cyan shadow-[0_0_28px_rgba(34,211,238,0.28)]">
            <ShieldCheck className="h-8 w-8" />
          </span>
        </div>

        <p className="mt-5 inline-flex items-center gap-1.5 rounded-full border border-soc-amber/35 bg-soc-amber/10 px-3 py-1 font-mono text-[10px] font-bold uppercase tracking-[0.2em] text-soc-amber">
          <LockKeyhole className="h-3.5 w-3.5" />
          Login locked until launch
        </p>

        <h1 className="mt-3 text-3xl font-semibold tracking-tight text-white sm:text-4xl">
          Welcome to <span className="text-soc-cyan">SOC Arena</span>
        </h1>

        <p className="mx-auto mt-3 max-w-lg text-sm leading-6 text-soc-muted">
          The hackathon will start automatically when the countdown is over.
          Participant login stays locked until the timer reaches zero or
          Operations Command launches the arena.
        </p>

        {/* Live Countdown Block */}
        <div className="mt-7 rounded-2xl border border-soc-cyan/25 bg-soc-bg/75 px-4 py-5 sm:px-6">
          <div className="flex items-center justify-center gap-2 font-mono text-[10px] font-bold uppercase tracking-[0.2em] text-soc-dim">
            <Clock3 className="h-3.5 w-3.5 text-soc-cyan" />
            {hasTimer ? "Hackathon starts in" : "Standby for launch signal"}
          </div>

          {hasTimer ? (
            <>
              <div
                className="mt-4 flex items-center justify-center gap-2 sm:gap-4"
                aria-live="polite"
                aria-atomic="true"
              >
                {[
                  { label: "Hours", value: time.hours },
                  { label: "Minutes", value: time.minutes },
                  { label: "Seconds", value: time.seconds },
                ].map((unit, index) => (
                  <div key={unit.label} className="flex items-center gap-2 sm:gap-4">
                    <div className="min-w-[74px] rounded-xl border border-white/10 bg-soc-panel/90 px-3 py-3 shadow-inner sm:min-w-[100px] sm:py-4">
                      <span className="block font-mono text-3xl font-bold tabular-nums tracking-wider text-white sm:text-5xl">
                        {unit.value}
                      </span>
                      <span className="mt-1 block font-mono text-[9px] font-semibold uppercase tracking-[0.18em] text-soc-dim sm:text-[10px]">
                        {unit.label}
                      </span>
                    </div>
                    {index < 2 ? (
                      <span
                        aria-hidden="true"
                        className="pb-4 font-mono text-2xl font-bold text-soc-cyan/70 sm:text-4xl"
                      >
                        :
                      </span>
                    ) : null}
                  </div>
                ))}
              </div>
              {startLabel ? (
                <p className="mt-3 font-mono text-[10px] uppercase tracking-[0.16em] text-soc-dim">
                  Scheduled launch · {startLabel} IST
                </p>
              ) : null}
            </>
          ) : (
            <div className="mt-4 py-4">
              <p className="font-mono text-xl font-bold uppercase tracking-[0.18em] text-soc-amber sm:text-2xl">
                Awaiting Start Command
              </p>
              <p className="mt-2 text-xs text-soc-muted">
                Please stay on this screen. The login portal will appear as soon
                as Operations Command opens the event.
              </p>
            </div>
          )}
        </div>

        {/* Rotating Waiting Quote Card */}
        <div className="mt-6 rounded-xl border border-soc-cyan/20 bg-gradient-to-b from-soc-cyan/[0.06] to-soc-bg/55 px-5 py-4 text-left">
          <div className="flex items-center justify-between gap-2">
            <span className="inline-flex items-center gap-1.5 font-mono text-[10px] font-semibold uppercase tracking-[0.18em] text-soc-cyan">
              <Sparkles className="h-3.5 w-3.5" />
              While you wait
            </span>
            <div className="flex items-center gap-1.5" aria-hidden="true">
              {WAITING_QUOTES.map((_, idx) => (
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

        {/* Live Sync Footer */}
        <div className="soc-inset mt-5 flex flex-wrap items-center justify-center gap-2.5 px-4 py-3 font-mono text-[11px] tracking-[0.1em] text-soc-text">
          <span className="relative flex h-2.5 w-2.5">
            <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-soc-cyan opacity-70" />
            <span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-soc-cyan" />
          </span>
          NO LOGIN OR BYPASS AVAILABLE UNTIL COUNTDOWN ENDS
        </div>
      </div>
    </div>
  );
}
