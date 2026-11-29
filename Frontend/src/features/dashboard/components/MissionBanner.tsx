import type { ReactNode } from "react";
import {
  Clock3,
  ListChecks,
  Medal,
  Radio,
  Siren,
  Trophy,
} from "lucide-react";

import { Badge, statusTone } from "@/components/ui/Badge";
import { AttackerProgressBar } from "@/features/simulation/components/AttackerProgressBar";
import { SimulationRunControls } from "@/features/simulation/components/SimulationRunControls";
import { useSimulationClock } from "@/features/simulation/hooks/useSimulationClock";
import { useArena } from "@/app/providers/arena-context";
import { cn } from "@/lib/cn";
import {
  formatDuration,
  formatNumber,
  humanizeKey,
} from "@/lib/format";

const STREAM_TONE = {
  connecting: "warning" as const,
  open: "success" as const,
  reconnecting: "warning" as const,
  closed: "neutral" as const,
};

const STREAM_LABEL = {
  connecting: "Connecting",
  open: "Live stream",
  reconnecting: "Polling fallback",
  closed: "Polling only",
};

function BannerStat({
  label,
  value,
  icon,
}: {
  label: string;
  value: string;
  icon: ReactNode;
}) {
  return (
    <span className="inline-flex items-center gap-1.5 rounded-md border border-arena-border-soft bg-arena-bg/45 px-2 py-1 text-[11px] text-arena-muted">
      <span className="text-arena-accent" aria-hidden="true">
        {icon}
      </span>
      {label}
      <strong className="font-mono font-semibold text-arena-text">{value}</strong>
    </span>
  );
}

export function MissionBanner() {
  const {
    simulation,
    simulationStatus,
    simulationReceivedAt,
    simulationError,
    streamStatus,
    scenario,
    scenarioError,
    progress,
    progressError,
    leaderboard,
  } = useArena();
  const clock = useSimulationClock(simulation, simulationReceivedAt);

  const phase = simulation?.currentPhase ?? null;
  const running = simulation?.status === "running";
  const rankEntry = leaderboard?.entries.find(
    (entry) => entry.isCurrentParticipant,
  );
  const completed = progress?.completedQuestions ?? 0;
  const total = progress?.totalQuestions ?? 0;

  return (
    <section
      className="panel relative overflow-hidden px-4 py-4 sm:px-5"
      aria-label="Mission banner"
    >
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(760px_240px_at_0%_0%,rgba(45,212,191,0.12),transparent_70%),radial-gradient(620px_220px_at_100%_0%,rgba(248,113,113,0.08),transparent_70%)]" />

      <div className="relative grid gap-4 xl:grid-cols-[minmax(0,1fr)_auto] xl:items-start">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <p className="flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-[0.24em] text-arena-accent">
              <Siren className="h-3.5 w-3.5" />
              Live attack banner
            </p>
            <Badge tone={STREAM_TONE[streamStatus]}>
              <Radio className="mr-1 h-3 w-3" />
              {STREAM_LABEL[streamStatus]}
            </Badge>
            <Badge tone={statusTone(simulation?.status ?? simulationStatus)}>
              {humanizeKey(simulation?.status ?? simulationStatus)}
            </Badge>
            {simulation?.mode ? (
              <Badge tone="neutral">
                {humanizeKey(simulation.mode)} mode
              </Badge>
            ) : null}
          </div>

          <h2 className="mt-1.5 text-xl font-semibold tracking-tight text-arena-text sm:text-2xl">
            {phase
              ? `Phase ${phase.index}/${phase.totalPhases} · ${phase.name}`
              : "Awaiting the attacker"}
          </h2>
          <p className="mt-1 max-w-3xl text-xs leading-6 text-arena-muted sm:text-sm">
            {phase?.description ??
              "Start a simulation to open the attack banner. The phase name, countdown, and attacker progress come from the backend clock."}
          </p>

          <div className="mt-3 flex flex-wrap items-center gap-2">
            <BannerStat
              label="Score"
              value={progress ? formatNumber(progress.totalScore) : "—"}
              icon={<Trophy className="h-3.5 w-3.5" />}
            />
            <BannerStat
              label="Solved"
              value={progress ? `${completed}/${total}` : "—"}
              icon={<ListChecks className="h-3.5 w-3.5" />}
            />
            <BannerStat
              label="Rank"
              value={rankEntry ? `#${rankEntry.rank}` : "—"}
              icon={<Medal className="h-3.5 w-3.5" />}
            />
            {scenario?.name ? (
              <span className="text-[11px] text-arena-dim">{scenario.name}</span>
            ) : null}
          </div>
        </div>

        <div className="flex flex-col gap-3 sm:flex-row sm:items-center xl:flex-col xl:items-end">
          <div className="rounded-lg border border-arena-border-soft bg-arena-bg/55 px-3.5 py-2">
            <p className="flex items-center justify-end gap-1 text-[9px] font-semibold uppercase tracking-[0.18em] text-arena-dim">
              <Clock3 className="h-3 w-3" />
              Time remaining
            </p>
            <p
              className={cn(
                "mt-0.5 text-right font-mono text-xl font-semibold tracking-tight",
                phase && clock.remainingSeconds <= 30 && running
                  ? "text-arena-red"
                  : "text-arena-text",
              )}
            >
              {phase ? formatDuration(clock.remainingSeconds) : "--:--"}
            </p>
          </div>
          <SimulationRunControls compact size="sm" />
        </div>
      </div>

      <div className="relative mt-4">
        <AttackerProgressBar value={clock.progressPercentage} />
      </div>

      {scenarioError ? (
        <p
          role="alert"
          className="relative mt-3 rounded-lg border border-arena-amber/25 bg-arena-amber/5 px-3 py-2 text-[11px] leading-5 text-arena-amber"
        >
          Scenario refresh failed: {scenarioError}
        </p>
      ) : null}
      {progressError ? (
        <p
          role="alert"
          className="relative mt-3 rounded-lg border border-arena-amber/25 bg-arena-amber/5 px-3 py-2 text-[11px] leading-5 text-arena-amber"
        >
          Progress refresh failed: {progressError}
        </p>
      ) : null}
      {simulationError ? (
        <p
          role="alert"
          className="relative mt-3 rounded-lg border border-arena-red/25 bg-arena-red/5 px-3 py-2 text-[11px] leading-5 text-arena-red"
        >
          Simulation refresh failed: {simulationError}
        </p>
      ) : null}
    </section>
  );
}
