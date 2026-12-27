import { Award, CheckCircle2, Mail, ShieldCheck } from "lucide-react";

import { useOps } from "@/app/providers/ops-context";
import { ConsoleBackdrop } from "@/components/layout/ConsoleBackdrop";

/**
 * Post-event participant completion screen triggered from the Ops Panel.
 * Deliberately exposes no bypass buttons or login controls.
 */
export function FinishPage() {
  const { state } = useOps();
  const finishedAt = state.finishGate.finishedAt;

  const finishedLabel = finishedAt
    ? new Intl.DateTimeFormat("en-IN", {
        day: "2-digit",
        month: "short",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
        hour12: true,
        timeZone: "Asia/Kolkata",
      }).format(new Date(finishedAt))
    : null;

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
          Event completed
        </p>

        <h1 className="mt-3 text-3xl font-semibold tracking-tight text-white sm:text-4xl">
          Hackathon Ended
        </h1>

        <p className="mx-auto mt-3 max-w-lg text-sm leading-6 text-soc-muted">
          Thank you for competing in <span className="font-semibold text-white">SOC Arena</span>.
          Final standings have been recorded by Operations Command.
        </p>

        {/* Certificate Notice Card */}
        <div className="mt-7 rounded-2xl border border-soc-cyan/30 bg-gradient-to-b from-soc-cyan/[0.08] to-soc-bg/70 px-5 py-5 text-center">
          <span className="mx-auto grid h-10 w-10 place-items-center rounded-xl border border-soc-cyan/35 bg-soc-cyan/10 text-soc-cyan">
            <Mail className="h-5 w-5" />
          </span>
          <p className="mt-3 text-base font-semibold text-white sm:text-lg">
            Your certificate will be sent in 24 hours.
          </p>
          <p className="mx-auto mt-1.5 max-w-md text-xs leading-5 text-soc-muted">
            Certificates and official results will be delivered to your
            registered email address. Please check your inbox and spam folder.
          </p>
        </div>

        {/* Recorded Footer */}
        <div className="soc-inset mt-6 flex flex-wrap items-center justify-center gap-2.5 px-4 py-3 font-mono text-[11px] tracking-[0.1em] text-soc-text">
          <ShieldCheck className="h-4 w-4 text-soc-emerald" />
          {finishedLabel
            ? `FINAL RANKINGS LOCKED · ${finishedLabel} IST`
            : "FINAL RANKINGS LOCKED BY OPERATIONS COMMAND"}
        </div>
      </div>
    </div>
  );
}
