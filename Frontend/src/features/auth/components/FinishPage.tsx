import { useEffect, useState } from "react";
import { Award, CheckCircle2, Mail, ShieldCheck, Sparkles } from "lucide-react";

import { ConsoleBackdrop } from "@/components/layout/ConsoleBackdrop";

const CLOSING_QUOTES = [
  {
    text: "Great defenders are not born in calm waters — they are forged in the heat of live investigation and teamwork.",
    author: "SOC Arena Command",
  },
  {
    text: "Every log you traced, every clue you correlated, and every alert you questioned made you a sharper analyst today.",
    author: "Blue Team Playbook",
  },
  {
    text: "Security is never a single flag or scoreboard — it is the mindset of curiosity, persistence, and precision.",
    author: "Incident Response Ethos",
  },
  {
    text: "The arena closes, but the craft continues. Keep hunting, keep learning, and keep defending.",
    author: "Cyber Defense Community",
  },
  {
    text: "Thank you for bringing grit, focus, and integrity to every phase of SOC Arena.",
    author: "Organizing Team",
  },
];

/**
 * Static post-event page. Has zero backend/API dependency and exposes no
 * login form, arena link, or bypass control.
 */
export function FinishPage() {
  const [quoteIndex, setQuoteIndex] = useState(0);

  useEffect(() => {
    const timer = window.setInterval(() => {
      setQuoteIndex((current) => (current + 1) % CLOSING_QUOTES.length);
    }, 7000);
    return () => window.clearInterval(timer);
  }, []);

  const activeQuote = CLOSING_QUOTES[quoteIndex];

  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden bg-soc-bg px-4 py-10 text-soc-text sm:px-6">
      <ConsoleBackdrop />

      <div
        role="region"
        aria-label="Hackathon ended"
        className="pointer-events-auto relative w-full max-w-2xl overflow-hidden rounded-2xl border border-soc-emerald/40 bg-soc-panel/90 p-6 text-center shadow-[0_0_95px_-18px_rgba(16,185,129,0.28)] backdrop-blur-2xl sm:p-9"
      >
        {/* Top subtle accent line */}
        <div className="pointer-events-none absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-soc-emerald/80 to-transparent" />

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

        {/* Completion Emblem */}
        <div className="relative mx-auto flex h-16 w-16 items-center justify-center">
          <span className="absolute inset-0 rounded-full border border-soc-emerald/35 bg-soc-emerald/5" />
          <span className="relative grid h-16 w-16 place-items-center rounded-full border border-soc-emerald/50 bg-soc-emerald/15 text-soc-emerald shadow-[0_0_30px_rgba(16,185,129,0.3)]">
            <Award className="h-8 w-8" />
          </span>
        </div>

        <p className="mt-5 inline-flex items-center gap-1.5 rounded-full border border-soc-emerald/35 bg-soc-emerald/10 px-3 py-1 font-mono text-[10px] font-bold uppercase tracking-[0.2em] text-soc-emerald">
          <CheckCircle2 className="h-3.5 w-3.5" />
          Event concluded
        </p>

        <h1 className="mt-3 text-3xl font-semibold tracking-tight text-white sm:text-4xl">
          This Hackathon Has Ended
        </h1>

        <p className="mx-auto mt-3 max-w-lg text-sm leading-6 text-soc-muted">
          Thank you for competing in{" "}
          <span className="font-semibold text-white">SOC Arena</span>. Login and
          arena access are now permanently closed, and all final standings have
          been recorded.
        </p>

        {/* Rotating Closing Quote Card */}
        <div className="mt-7 rounded-xl border border-soc-cyan/25 bg-gradient-to-b from-soc-cyan/[0.07] to-soc-bg/60 px-5 py-4 text-left">
          <div className="flex items-center justify-between gap-2">
            <span className="inline-flex items-center gap-1.5 font-mono text-[10px] font-semibold uppercase tracking-[0.18em] text-soc-cyan">
              <Sparkles className="h-3.5 w-3.5" />
              Final thought
            </span>
            <div className="flex items-center gap-1.5" aria-hidden="true">
              {CLOSING_QUOTES.map((_, idx) => (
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

        {/* Certificate Notice Card */}
        <div className="mt-5 rounded-2xl border border-soc-emerald/25 bg-soc-bg/65 px-5 py-4 text-center">
          <span className="mx-auto grid h-9 w-9 place-items-center rounded-xl border border-soc-emerald/35 bg-soc-emerald/10 text-soc-emerald">
            <Mail className="h-4 w-4" />
          </span>
          <p className="mt-2.5 text-sm font-semibold text-white sm:text-base">
            Your certificate will be sent in 24 hours.
          </p>
          <p className="mx-auto mt-1 max-w-md text-xs leading-5 text-soc-muted">
            Certificates and official results will be delivered to your
            registered email address.
          </p>
        </div>

        {/* Closed Status Footer */}
        <div className="soc-inset mt-5 flex flex-wrap items-center justify-center gap-2.5 px-4 py-3 font-mono text-[11px] tracking-[0.1em] text-soc-text">
          <ShieldCheck className="h-4 w-4 text-soc-emerald" />
          LOGIN &amp; ARENA ACCESS CLOSED · THANK YOU FOR PARTICIPATING
        </div>
      </div>
    </div>
  );
}
