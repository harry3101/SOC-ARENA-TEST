import { useCallback, useEffect, useState } from "react";
import {
  CircleStop,
  Clock3,
  DoorOpen,
  Download,
  Flag,
  Hourglass,
  LockKeyhole,
  Pause,
  Play,
  RotateCcw,
  Zap,
} from "lucide-react";

import { useOps } from "@/app/providers/ops-context";
import {
  fetchFinishReports,
  getFinishReportDownloadUrl,
  type FinishReportItem,
} from "@/features/ops/services/opsService";
import { SCENARIO_ID } from "@/lib/config";
import {
  PLANNED_PHASES,
  plannedPhase,
} from "@/features/ops/data/plannedPhases";
import { useOpsPhaseClock } from "@/features/ops/hooks/useOpsPhaseClock";
import { OpsStatusBadge } from "@/features/ops/components/OpsStatusBadge";
import type { PhaseStatus } from "@/features/ops/types";
import type { SupportConsoleController } from "@/features/support/hooks/useSupportConsole";
import { cn } from "@/lib/cn";
import { formatDuration, formatNumber, humanizeKey } from "@/lib/format";

function phaseStatusClass(status: PhaseStatus): string {
  if (status === "RUNNING") {
    return "border-soc-emerald/40 bg-soc-emerald/10 text-soc-emerald";
  }
  if (status === "PAUSED") {
    return "border-soc-amber/40 bg-soc-amber/10 text-soc-amber";
  }
  if (status === "COMPLETED") {
    return "border-soc-cyan/40 bg-soc-cyan/10 text-soc-cyan";
  }
  return "border-soc-border bg-soc-bg text-soc-dim";
}

const WELCOME_DURATION_PRESETS = [5, 10, 15, 30, 60] as const;

function formatCountdownClock(remainingMs: number): string {
  const totalSeconds = Math.max(0, Math.ceil(remainingMs / 1000));
  const hours = Math.floor(totalSeconds / 3600);
  const minutes = Math.floor((totalSeconds % 3600) / 60);
  const seconds = totalSeconds % 60;
  if (hours > 0) {
    return `${String(hours).padStart(2, "0")}:${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`;
  }
  return `${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`;
}

function FinishEventCard() {
  const { state, finishGateActive, setFinishGate } = useOps();
  const [busy, setBusy] = useState(false);
  const [reports, setReports] = useState<FinishReportItem[]>([]);

  const loadReports = useCallback(async () => {
    try {
      const items = await fetchFinishReports(SCENARIO_ID);
      setReports(items);
    } catch {
      // Non-fatal; latest reportFile on state still enables direct download.
    }
  }, []);

  useEffect(() => {
    void loadReports();
  }, [loadReports, state.finishGate.reportFile, state.finishGate.finishedAt]);

  async function handleFinish() {
    if (
      !window.confirm(
        "Finish the hackathon now? Every participant will immediately see the Finish Page, the simulation stops, and a distinct final rankings CSV file will be recorded for download.",
      )
    ) {
      return;
    }
    setBusy(true);
    try {
      await setFinishGate(true);
      await loadReports();
    } finally {
      setBusy(false);
    }
  }

  async function handleReopen() {
    if (
      !window.confirm(
        "Reopen the arena and dismiss the Finish Page for participants? Your recorded rankings files remain available to download.",
      )
    ) {
      return;
    }
    setBusy(true);
    try {
      await setFinishGate(false);
    } finally {
      setBusy(false);
    }
  }

  const latestCsv = state.finishGate.reportFile;
  const csvReports = reports.filter((item) => item.format === "csv");

  return (
    <section
      className={cn(
        "soc-panel relative overflow-hidden p-4",
        finishGateActive && "border-soc-emerald/45",
      )}
      aria-label="Finish hackathon and final rankings export"
    >
      <div
        className={cn(
          "pointer-events-none absolute inset-0",
          finishGateActive
            ? "bg-[radial-gradient(520px_180px_at_0%_0%,rgba(16,185,129,0.16),transparent_70%)]"
            : "bg-[radial-gradient(520px_180px_at_0%_0%,rgba(99,102,241,0.09),transparent_70%)]",
        )}
      />

      <div className="relative flex flex-wrap items-start justify-between gap-3">
        <div className="flex items-start gap-3">
          <span
            className={cn(
              "grid h-10 w-10 shrink-0 place-items-center rounded-lg border",
              finishGateActive
                ? "border-soc-emerald/40 bg-soc-emerald/15 text-soc-emerald"
                : "border-soc-violet/35 bg-soc-violet/10 text-soc-violet",
            )}
          >
            <Flag className="h-5 w-5" />
          </span>
          <div>
            <p className="font-mono text-[10px] font-bold uppercase tracking-[0.16em] text-soc-cyan">
              Event completion
            </p>
            <h2 className="mt-0.5 text-base font-semibold text-white">
              Finish hackathon &amp; export rankings
            </h2>
            <p className="mt-1 max-w-2xl text-[11px] leading-5 text-soc-muted">
              Switches every participant to the{" "}
              <span className="font-semibold text-soc-text">Finish Page</span>{" "}
              (certificate in 24 hours notice), stops the simulation, and saves
              a distinct timestamped rankings file you can download below.
            </p>
          </div>
        </div>

        <OpsStatusBadge
          className={
            finishGateActive
              ? "border-soc-emerald/40 bg-soc-emerald/10 text-soc-emerald"
              : "border-soc-border bg-soc-bg text-soc-dim"
          }
          dot={finishGateActive ? "bg-soc-emerald" : "bg-soc-dim"}
        >
          {finishGateActive ? "ENDED" : "ACTIVE"}
        </OpsStatusBadge>
      </div>

      <div className="relative mt-3 flex flex-wrap items-center justify-between gap-2.5 rounded-lg border border-soc-border-soft bg-soc-bg/60 px-3 py-2.5">
        <p className="font-mono text-[10px] leading-4 text-soc-dim">
          {latestCsv
            ? `Latest snapshot: ${latestCsv} (${state.finishGate.participantCount} participants recorded)`
            : "No final rankings snapshot recorded yet."}
        </p>

        <div className="flex flex-wrap items-center gap-2">
          {latestCsv ? (
            <a
              href={getFinishReportDownloadUrl(latestCsv)}
              download={latestCsv}
              className="inline-flex h-8 items-center justify-center gap-1.5 rounded-md border border-soc-cyan/45 bg-soc-cyan/15 px-3 font-mono text-[10px] font-bold uppercase tracking-[0.1em] text-soc-cyan transition-colors hover:bg-soc-cyan/25"
            >
              <Download className="h-3.5 w-3.5" />
              Download Rankings (CSV)
            </a>
          ) : null}

          {finishGateActive ? (
            <button
              type="button"
              disabled={busy}
              onClick={() => void handleReopen()}
              className="inline-flex h-8 items-center justify-center gap-1.5 rounded-md border border-soc-amber/45 bg-soc-amber/15 px-3 font-mono text-[10px] font-bold uppercase tracking-[0.1em] text-soc-amber transition-colors hover:bg-soc-amber/25 disabled:opacity-50"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              Reopen Arena
            </button>
          ) : (
            <button
              type="button"
              disabled={busy}
              onClick={() => void handleFinish()}
              className="inline-flex h-8 items-center justify-center gap-1.5 rounded-md border border-soc-emerald/45 bg-soc-emerald/15 px-3 font-mono text-[10px] font-bold uppercase tracking-[0.1em] text-soc-emerald transition-colors hover:bg-soc-emerald/25 disabled:opacity-50"
            >
              <Flag className="h-3.5 w-3.5" />
              {busy ? "Recording…" : "Finish Hackathon & Record Ranks"}
            </button>
          )}
        </div>
      </div>

      {csvReports.length > 0 ? (
        <div className="relative mt-2.5 space-y-1.5">
          <p className="font-mono text-[9px] font-bold uppercase tracking-[0.14em] text-soc-dim">
            Recorded ranking files
          </p>
          <div className="max-h-32 space-y-1 overflow-y-auto pr-1">
            {csvReports.map((item) => (
              <div
                key={item.filename}
                className="flex items-center justify-between gap-2 rounded-md border border-soc-border-soft bg-soc-bg/50 px-2.5 py-1.5 font-mono text-[10px]"
              >
                <span className="truncate text-soc-text">{item.filename}</span>
                <div className="flex shrink-0 items-center gap-2">
                  <span className="text-soc-dim">
                    {Math.max(1, Math.round(item.sizeBytes / 1024))} KB
                  </span>
                  <a
                    href={getFinishReportDownloadUrl(item.filename)}
                    download={item.filename}
                    className="inline-flex items-center gap-1 rounded border border-soc-cyan/35 bg-soc-cyan/10 px-2 py-0.5 text-[9px] font-bold uppercase text-soc-cyan hover:bg-soc-cyan/20"
                  >
                    <Download className="h-3 w-3" />
                    CSV
                  </a>
                </div>
              </div>
            ))}
          </div>
        </div>
      ) : null}
    </section>
  );
}

function WelcomeGateCard() {
  const { state, welcomeGateActive, setWelcomeGate } = useOps();
  const [selectedMinutes, setSelectedMinutes] = useState<number>(10);
  const [customMinutes, setCustomMinutes] = useState<string>("");
  const [manualHold, setManualHold] = useState<boolean>(false);
  const [now, setNow] = useState(() => Date.now());

  const startsAt = state.welcomeGate.startsAt;
  const hasTimer = welcomeGateActive && startsAt != null;

  useEffect(() => {
    if (!hasTimer) return;
    setNow(Date.now());
    const timer = window.setInterval(() => {
      setNow(Date.now());
    }, 1000);
    return () => window.clearInterval(timer);
  }, [hasTimer, startsAt]);

  function resolveDurationMinutes(): number | null {
    if (manualHold) return null;
    const trimmed = customMinutes.trim();
    if (trimmed) {
      const parsed = Number(trimmed);
      if (Number.isFinite(parsed) && parsed > 0 && parsed <= 1440) {
        return parsed;
      }
    }
    return selectedMinutes;
  }

  function handleActivate() {
    const durationMinutes = resolveDurationMinutes();
    if (durationMinutes == null) {
      setWelcomeGate(true, { startsAtMs: null, durationMinutes: null });
      return;
    }
    setWelcomeGate(true, { durationMinutes });
  }

  function handleClose() {
    if (
      window.confirm(
        "Close the Welcome Page and open the Login Page for all participants right now?",
      )
    ) {
      setWelcomeGate(false);
    }
  }

  const remainingMs = hasTimer ? Math.max(0, startsAt - now) : 0;

  return (
    <section
      className={cn(
        "soc-panel relative overflow-hidden p-4",
        welcomeGateActive && "border-soc-cyan/45",
      )}
      aria-label="Pre-event welcome page gate"
    >
      <div
        className={cn(
          "pointer-events-none absolute inset-0",
          welcomeGateActive
            ? "bg-[radial-gradient(520px_180px_at_0%_0%,rgba(6,182,212,0.16),transparent_70%)]"
            : "bg-[radial-gradient(520px_180px_at_0%_0%,rgba(16,185,129,0.08),transparent_70%)]",
        )}
      />

      <div className="relative flex flex-wrap items-start justify-between gap-3">
        <div className="flex items-start gap-3">
          <span
            className={cn(
              "grid h-10 w-10 shrink-0 place-items-center rounded-lg border",
              welcomeGateActive
                ? "border-soc-cyan/40 bg-soc-cyan/10 text-soc-cyan"
                : "border-soc-emerald/35 bg-soc-emerald/10 text-soc-emerald",
            )}
          >
            {welcomeGateActive ? (
              <Hourglass className="h-5 w-5" />
            ) : (
              <DoorOpen className="h-5 w-5" />
            )}
          </span>
          <div>
            <p className="font-mono text-[10px] font-bold uppercase tracking-[0.16em] text-soc-cyan">
              Pre-event gate
            </p>
            <h2 className="mt-0.5 text-base font-semibold text-white">
              Participant welcome page & countdown
            </h2>
            <p className="mt-1 max-w-2xl text-[11px] leading-5 text-soc-muted">
              Holds every participant on the welcome countdown screen and blocks{" "}
              <span className="font-mono text-soc-text">/api/auth/login</span>{" "}
              (HTTP 423) until the countdown finishes or you shut it down to
              reveal the login page.
            </p>
          </div>
        </div>

        <OpsStatusBadge
          className={
            welcomeGateActive
              ? "border-soc-amber/40 bg-soc-amber/10 text-soc-amber"
              : "border-soc-emerald/35 bg-soc-emerald/10 text-soc-emerald"
          }
          dot={welcomeGateActive ? "bg-soc-amber" : "bg-soc-emerald"}
        >
          {welcomeGateActive ? "HOLD ACTIVE" : "LOGIN OPEN"}
        </OpsStatusBadge>
      </div>

      <div className="relative mt-3 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-soc-border-soft bg-soc-bg/60 px-3 py-2.5">
        {welcomeGateActive ? (
          <div className="flex flex-wrap items-center gap-3">
            <div className="rounded-md border border-soc-cyan/30 bg-soc-panel/90 px-3 py-1.5 font-mono text-sm font-bold tabular-nums tracking-wider text-soc-cyan">
              {hasTimer ? formatCountdownClock(remainingMs) : "MANUAL RELEASE"}
            </div>
            <p className="font-mono text-[10px] leading-4 text-soc-dim">
              {hasTimer
                ? "Welcome screen is live. Login opens automatically at 00:00 or when closed below."
                : "Manual hold active. Participants stay on the welcome screen until you close it."}
            </p>
          </div>
        ) : (
          <div className="flex flex-wrap items-center gap-2">
            <div className="flex flex-wrap items-center gap-1 rounded-md border border-soc-border bg-soc-bg p-0.5">
              {WELCOME_DURATION_PRESETS.map((minutes) => (
                <button
                  key={minutes}
                  type="button"
                  disabled={manualHold}
                  onClick={() => {
                    setSelectedMinutes(minutes);
                    setCustomMinutes("");
                  }}
                  className={cn(
                    "rounded px-2 py-1 font-mono text-[10px] font-bold uppercase transition-colors disabled:opacity-40",
                    !manualHold && !customMinutes.trim() && selectedMinutes === minutes
                      ? "bg-soc-cyan/20 text-soc-cyan"
                      : "text-soc-dim hover:text-soc-text",
                  )}
                >
                  {minutes}m
                </button>
              ))}
            </div>

            <input
              type="number"
              min={1}
              max={1440}
              step={1}
              disabled={manualHold}
              value={customMinutes}
              onChange={(event) => setCustomMinutes(event.target.value)}
              placeholder="Custom min"
              aria-label="Custom countdown minutes"
              className="h-7 w-24 rounded-md border border-soc-border bg-soc-bg px-2 font-mono text-[10px] text-soc-text placeholder:text-soc-dim focus:border-soc-cyan/50 focus:outline-none disabled:opacity-40"
            />

            <label className="inline-flex cursor-pointer items-center gap-1.5 font-mono text-[10px] text-soc-dim">
              <input
                type="checkbox"
                checked={manualHold}
                onChange={(event) => setManualHold(event.target.checked)}
                className="h-3.5 w-3.5 rounded border-soc-border bg-soc-bg accent-cyan-400"
              />
              Hold until manual open
            </label>
          </div>
        )}

        <div className="flex items-center gap-2">
          {welcomeGateActive ? (
            <button
              type="button"
              onClick={handleClose}
              className="inline-flex h-8 items-center justify-center gap-1.5 rounded-md border border-soc-emerald/45 bg-soc-emerald/15 px-3 font-mono text-[10px] font-bold uppercase tracking-[0.1em] text-soc-emerald transition-colors hover:bg-soc-emerald/25 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-soc-emerald/40"
            >
              <DoorOpen className="h-3.5 w-3.5" />
              Close Welcome Page &amp; Open Login
            </button>
          ) : (
            <button
              type="button"
              onClick={handleActivate}
              className="inline-flex h-8 items-center justify-center gap-1.5 rounded-md border border-soc-cyan/45 bg-soc-cyan/15 px-3 font-mono text-[10px] font-bold uppercase tracking-[0.1em] text-soc-cyan transition-colors hover:bg-soc-cyan/25 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-soc-cyan/40"
            >
              <Hourglass className="h-3.5 w-3.5" />
              Activate Welcome Page
            </button>
          )}
        </div>
      </div>
    </section>
  );
}

function GlobalLockCard() {
  const { globalLocked, state, setGlobalLock } = useOps();

  function handleToggle() {
    if (globalLocked) {
      if (
        window.confirm(
          "Release the global break lock? All participant consoles will resume the locked phase.",
        )
      ) {
        setGlobalLock(false);
      }
      return;
    }

    if (
      window.confirm(
        "Engage the global break lock? Every participant console will freeze immediately behind a non-dismissible break screen.",
      )
    ) {
      setGlobalLock(true);
    }
  }

  const resumePhase =
    state.lockedPhase != null ? plannedPhase(state.lockedPhase) : null;

  return (
    <section
      className={cn(
        "soc-panel relative overflow-hidden p-4",
        globalLocked && "border-soc-amber/45",
      )}
      aria-label="Global break lock"
    >
      <div
        className={cn(
          "pointer-events-none absolute inset-0",
          globalLocked
            ? "bg-[radial-gradient(420px_160px_at_0%_0%,rgba(245,158,11,0.16),transparent_70%)]"
            : "bg-[radial-gradient(420px_160px_at_0%_0%,rgba(6,182,212,0.09),transparent_70%)]",
        )}
      />
      <div className="relative flex flex-wrap items-start justify-between gap-3">
        <div className="flex items-start gap-3">
          <span
            className={cn(
              "grid h-10 w-10 shrink-0 place-items-center rounded-lg border",
              globalLocked
                ? "border-soc-amber/40 bg-soc-amber/10 text-soc-amber"
                : "border-soc-cyan/30 bg-soc-cyan/10 text-soc-cyan",
            )}
          >
            <LockKeyhole className="h-5 w-5" />
          </span>
          <div>
            <p className="font-mono text-[10px] font-bold uppercase tracking-[0.16em] text-soc-cyan">
              Global event control
            </p>
            <h2 className="mt-0.5 text-base font-semibold text-white">
              Mandatory break lock
            </h2>
            <p className="mt-1 max-w-xl text-[11px] leading-5 text-soc-muted">
              Freezes every participant console behind a non-dismissible break
              overlay and pauses the active phase clock. Only this console can
              release it.
            </p>
          </div>
        </div>

        <OpsStatusBadge
          className={
            globalLocked
              ? "border-soc-amber/40 bg-soc-amber/10 text-soc-amber"
              : "border-soc-emerald/35 bg-soc-emerald/10 text-soc-emerald"
          }
          dot={globalLocked ? "bg-soc-amber" : "bg-soc-emerald"}
        >
          {globalLocked ? "LOCKED" : "UNLOCKED"}
        </OpsStatusBadge>
      </div>

      <div className="relative mt-3 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-soc-border-soft bg-soc-bg/60 px-3 py-2">
        <p className="font-mono text-[10px] leading-4 text-soc-dim">
          {globalLocked
            ? resumePhase
              ? `Resume target: ${resumePhase.code} — ${resumePhase.name}`
              : "Break lock engaged. No phase was running; every console stays frozen until release."
            : "No hold engaged. Phase telemetry is flowing to all analysts."}
        </p>

        <button
          type="button"
          onClick={handleToggle}
          className={cn(
            "inline-flex h-8 items-center justify-center gap-1.5 rounded-md border px-3 font-mono text-[10px] font-bold uppercase tracking-[0.1em] transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-soc-cyan/40",
            globalLocked
              ? "border-soc-emerald/40 bg-soc-emerald/15 text-soc-emerald hover:bg-soc-emerald/25"
              : "border-soc-amber/45 bg-soc-amber/15 text-soc-amber hover:bg-soc-amber/25",
          )}
        >
          {globalLocked ? (
            <Play className="h-3.5 w-3.5" />
          ) : (
            <LockKeyhole className="h-3.5 w-3.5" />
          )}
          {globalLocked ? "Release break lock" : "Engage break lock"}
        </button>
      </div>
    </section>
  );
}

function EngineCard({ support }: { support: SupportConsoleController }) {
  const simulation = support.overview?.simulation ?? null;
  const running = simulation?.status === "running";
  const busy = support.action !== null;

  return (
    <section className="soc-panel p-4" aria-label="Simulation engine">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="flex items-start gap-3">
          <span className="grid h-10 w-10 shrink-0 place-items-center rounded-lg border border-soc-violet/35 bg-soc-violet/10 text-soc-violet">
            <Zap className="h-5 w-5" />
          </span>
          <div>
            <p className="font-mono text-[10px] font-bold uppercase tracking-[0.16em] text-soc-cyan">
              Backend engine
            </p>
            <h2 className="mt-0.5 text-base font-semibold text-white">
              Simulation runner
            </h2>
          </div>
        </div>
        <OpsStatusBadge
          className={
            running
              ? "border-soc-emerald/35 bg-soc-emerald/10 text-soc-emerald"
              : "border-soc-border bg-soc-bg text-soc-dim"
          }
          dot={running ? "bg-soc-emerald" : "bg-soc-dim"}
        >
          {humanizeKey(simulation?.status ?? "idle")}
        </OpsStatusBadge>
      </div>

      <div className="mt-3 grid gap-2 sm:grid-cols-2">
        <div className="soc-inset px-3 py-2">
          <p className="font-mono text-[9px] uppercase tracking-[0.14em] text-soc-dim">
            Phase / mode
          </p>
          <p className="mt-0.5 truncate text-xs font-semibold text-soc-text">
            {simulation?.currentPhase
              ? `${simulation.currentPhase.index}/${simulation.currentPhase.totalPhases} · ${simulation.currentPhase.name}`
              : "Not started"}
          </p>
          <p className="font-mono text-[10px] uppercase text-soc-dim">
            {simulation?.mode ?? support.mode} runner
          </p>
        </div>
        <div className="soc-inset px-3 py-2">
          <p className="font-mono text-[9px] uppercase tracking-[0.14em] text-soc-dim">
            Phase clock
          </p>
          <p className="mt-0.5 flex items-center gap-1 font-mono text-sm font-bold text-soc-amber">
            <Clock3 className="h-3.5 w-3.5" />
            {simulation?.currentPhase
              ? formatDuration(simulation.currentPhase.remainingSeconds)
              : "--:--"}
          </p>
          <p className="font-mono text-[10px] uppercase text-soc-dim">
            {support.overview
              ? `${support.overview.totals.activeParticipants} active analysts`
              : "awaiting overview"}
          </p>
        </div>
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-2">
        <div className="flex items-center gap-1 rounded-md border border-soc-border bg-soc-bg p-0.5">
          {(["demo", "normal"] as const).map((mode) => (
            <button
              key={mode}
              type="button"
              onClick={() => support.setMode(mode)}
              disabled={busy || running}
              className={cn(
                "rounded px-2.5 py-1 font-mono text-[10px] font-bold uppercase tracking-[0.08em] transition-colors disabled:opacity-50",
                support.mode === mode
                  ? "bg-soc-cyan/20 text-soc-cyan"
                  : "text-soc-dim hover:text-soc-text",
              )}
            >
              {mode}
            </button>
          ))}
        </div>

        <button
          type="button"
          onClick={() => void support.handleRun()}
          disabled={busy || Boolean(running)}
          className="inline-flex h-8 items-center gap-1.5 rounded-md border border-soc-emerald/40 bg-soc-emerald/15 px-3 font-mono text-[10px] font-bold uppercase tracking-[0.1em] text-soc-emerald transition-colors hover:bg-soc-emerald/25 disabled:cursor-not-allowed disabled:opacity-40"
        >
          <Play className="h-3.5 w-3.5" />
          {support.action === "run" ? "Starting…" : "Run engine"}
        </button>

        <button
          type="button"
          onClick={() => void support.handleStop()}
          disabled={busy || !running}
          className="inline-flex h-8 items-center gap-1.5 rounded-md border border-soc-red/40 bg-soc-red/10 px-3 font-mono text-[10px] font-bold uppercase tracking-[0.1em] text-soc-red transition-colors hover:bg-soc-red/20 disabled:cursor-not-allowed disabled:opacity-40"
        >
          <CircleStop className="h-3.5 w-3.5" />
          {support.action === "stop" ? "Stopping…" : "Stop"}
        </button>
      </div>

      {support.runNotice ? (
        <p className="mt-2 rounded border border-soc-emerald/30 bg-soc-emerald/10 px-2.5 py-1.5 text-[10px] leading-5 text-soc-emerald">
          {support.runNotice}
        </p>
      ) : null}
      {support.actionError ? (
        <p className="mt-2 rounded border border-soc-red/30 bg-soc-red/10 px-2.5 py-1.5 text-[10px] leading-5 text-soc-red">
          {support.actionError}
        </p>
      ) : null}
    </section>
  );
}

function PhaseCard({
  phaseId,
  active,
  locked,
}: {
  phaseId: number;
  active: boolean;
  locked: boolean;
}) {
  const { startPhase, pausePhase, restartPhase } = useOps();
  const plan = plannedPhase(phaseId);
  const clock = useOpsPhaseClock(phaseId);
  const status = clock.status;
  const progress = clock.progressPercentage;

  function handleRestart() {
    if (
      window.confirm(
        `Reset ${plan.code}? The current leaderboard will be saved as a downloadable CSV in Manage Team, then the phase clock resets to ${formatDuration(plan.durationSeconds)}, logs clear, and all participant answers and leaderboard scores for ${plan.code} reset.`,
      )
    ) {
      restartPhase(phaseId);
    }
  }

  return (
    <article
      className={cn(
        "soc-panel flex flex-col p-3 transition-colors",
        active && "border-soc-cyan/45",
        status === "RUNNING" && "border-soc-emerald/45",
        locked && "opacity-90",
      )}
      aria-label={`${plan.code} ${plan.name}`}
    >
      <div className="flex items-start justify-between gap-1.5">
        <div>
          <p className="font-mono text-[9px] font-bold uppercase tracking-[0.14em] text-soc-dim">
            {plan.code}
          </p>
          <h3 className="mt-0.5 line-clamp-2 min-h-[2.25rem] text-xs font-semibold leading-4 text-white">
            {plan.name}
          </h3>
        </div>
        <div className="flex flex-col items-end gap-1">
          <OpsStatusBadge
            className={phaseStatusClass(status)}
            dot={
              status === "RUNNING"
                ? "bg-soc-emerald"
                : status === "PAUSED"
                  ? "bg-soc-amber"
                  : status === "COMPLETED"
                    ? "bg-soc-cyan"
                    : "bg-soc-dim"
            }
          >
            {status}
          </OpsStatusBadge>
          {active ? (
            <span className="font-mono text-[8px] font-bold uppercase tracking-[0.14em] text-soc-cyan">
              ON AIR
            </span>
          ) : null}
        </div>
      </div>

      <p className="mt-1 font-mono text-[9px] uppercase tracking-[0.08em] text-soc-violet">
        {plan.mitre}
      </p>

      <dl className="mt-2 space-y-1 font-mono text-[9px]">
        <div className="flex items-center justify-between gap-2">
          <dt className="uppercase tracking-[0.1em] text-soc-dim">Duration</dt>
          <dd className="text-soc-text">{formatDuration(plan.durationSeconds)}</dd>
        </div>
        <div className="flex items-center justify-between gap-2">
          <dt className="uppercase tracking-[0.1em] text-soc-dim">Log delay</dt>
          <dd className="text-soc-text">{plan.logDelayMs} ms</dd>
        </div>
        <div className="flex items-center justify-between gap-2">
          <dt className="uppercase tracking-[0.1em] text-soc-dim">Log rate</dt>
          <dd className="text-soc-text">{plan.logPaceLabel}</dd>
        </div>
        <div className="flex items-center justify-between gap-2">
          <dt className="uppercase tracking-[0.1em] text-soc-dim">Remaining</dt>
          <dd className="font-bold text-soc-amber">
            {formatDuration(clock.remainingSeconds)}
          </dd>
        </div>
      </dl>

      <div className="mt-2 h-1 overflow-hidden rounded-full bg-soc-border-soft">
        <div
          className={cn(
            "h-full rounded-full transition-[width] duration-500",
            status === "RUNNING"
              ? "bg-soc-emerald"
              : status === "COMPLETED"
                ? "bg-soc-cyan"
                : "bg-soc-amber",
          )}
          style={{ width: `${progress}%` }}
        />
      </div>

      <div className="mt-2 flex items-center gap-1.5">
        <button
          type="button"
          onClick={() => startPhase(phaseId)}
          disabled={status === "RUNNING"}
          className="inline-flex h-7 flex-1 items-center justify-center gap-1 rounded border border-soc-emerald/40 bg-soc-emerald/10 px-1.5 font-mono text-[9px] font-bold uppercase tracking-[0.08em] text-soc-emerald transition-colors hover:bg-soc-emerald/20 disabled:cursor-not-allowed disabled:opacity-35"
        >
          <Play className="h-3 w-3" />
          {status === "PAUSED"
            ? "Resume"
            : status === "RUNNING"
              ? "Live"
              : "Start"}
        </button>
        <button
          type="button"
          onClick={() => pausePhase(phaseId)}
          disabled={status !== "RUNNING"}
          className="inline-flex h-7 flex-1 items-center justify-center gap-1 rounded border border-soc-amber/40 bg-soc-amber/10 px-1.5 font-mono text-[9px] font-bold uppercase tracking-[0.08em] text-soc-amber transition-colors hover:bg-soc-amber/20 disabled:cursor-not-allowed disabled:opacity-35"
        >
          <Pause className="h-3 w-3" />
          Pause
        </button>
        <button
          type="button"
          onClick={handleRestart}
          title={`Reset ${plan.code} clock, logs, and all participant answers for this phase`}
          className="inline-flex h-7 flex-1 items-center justify-center gap-1 rounded border border-soc-cyan/40 bg-soc-cyan/10 px-1.5 font-mono text-[9px] font-bold uppercase tracking-[0.08em] text-soc-cyan transition-colors hover:bg-soc-cyan/20"
        >
          <RotateCcw className="h-3 w-3" />
          Reset
        </button>
      </div>
    </article>
  );
}

export function OperationsView({ support }: { support: SupportConsoleController }) {
  const { globalLocked, state } = useOps();
  const activePhase = plannedPhase(state.activePhase);

  return (
    <div className="space-y-3">
      <div className="grid gap-3 xl:grid-cols-2">
        <WelcomeGateCard />
        <FinishEventCard />
      </div>

      <div className="grid gap-3 lg:grid-cols-[1.35fr_1fr]">
        <GlobalLockCard />
        <EngineCard support={support} />
      </div>

      <section aria-label="Phase control">
        <div className="mb-2 flex flex-wrap items-end justify-between gap-2">
          <div>
            <p className="font-mono text-[10px] font-bold uppercase tracking-[0.18em] text-soc-cyan">
              Five-phase orchestration
            </p>
            <h2 className="text-lg font-semibold tracking-tight text-white">
              Phase control
            </h2>
          </div>
          <div className="flex flex-wrap items-center gap-1.5">
            <OpsStatusBadge className="border-soc-border bg-soc-bg text-soc-dim">
              <Clock3 className="h-3 w-3" />
              {formatDuration(activePhase.durationSeconds)} planned
            </OpsStatusBadge>
            <OpsStatusBadge className="border-soc-border bg-soc-bg text-soc-dim">
              <RotateCcw className="h-3 w-3" />
              {activePhase.logPaceLabel}
            </OpsStatusBadge>
            <OpsStatusBadge className="border-soc-cyan/30 bg-soc-cyan/10 text-soc-cyan">
              {formatNumber(support.overview?.totals.totalEvents ?? 0)} events
            </OpsStatusBadge>
          </div>
        </div>

        <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-5">
          {PLANNED_PHASES.map((phase) => (
            <PhaseCard
              key={phase.id}
              phaseId={phase.id}
              active={state.activePhase === phase.id}
              locked={globalLocked}
            />
          ))}
        </div>
      </section>
    </div>
  );
}
