import { AttackerProgressBar } from "@/features/simulation/components/AttackerProgressBar";
import { useSimulationClock } from "@/features/simulation/hooks/useSimulationClock";
import { ChallengeArena } from "@/features/dashboard/components/ChallengeArena";
import { HomeLogsPanel } from "@/features/dashboard/components/HomeLogsPanel";
import { StorylinePanel } from "@/features/dashboard/components/StorylinePanel";
import { useArena } from "@/app/providers/arena-context";
import { useAuth } from "@/app/providers/auth-context";
import { cn } from "@/lib/cn";

export function HomePage() {
  const { simulation, simulationReceivedAt, connectionStatus } = useArena();
  const { session } = useAuth();
  const clock = useSimulationClock(simulation, simulationReceivedAt);

  const phase = simulation?.currentPhase ?? null;
  const active =
    simulation?.status === "running" && connectionStatus === "online";

  return (
    <div className="space-y-3">
      <header className="panel flex flex-wrap items-center justify-between gap-3 px-4 py-3">
        <div className="min-w-0">
          <p className="text-[9px] font-semibold uppercase tracking-[0.22em] text-arena-dim">
            Home
          </p>
          <h2 className="mt-0.5 truncate text-base font-semibold tracking-tight text-arena-text sm:text-lg">
            {phase
              ? `Phase ${phase.index}/${phase.totalPhases} · ${phase.name}`
              : "No active phase"}
          </h2>
        </div>

        <div className="flex items-center gap-3">
          <div className="min-w-0 text-right leading-tight">
            <p className="max-w-[14rem] truncate text-xs font-medium text-arena-text">
              {session?.teamName ?? "Unassigned team"}
            </p>
            <p className="max-w-[14rem] truncate font-mono text-[10px] text-arena-dim">
              {session?.participantId ?? "no participant"}
            </p>
          </div>
          <span
            role="status"
            aria-label={active ? "Active" : "Inactive"}
            title={active ? "Active" : "Inactive"}
            className={cn(
              "h-3 w-3 shrink-0 rounded-full",
              active
                ? "bg-arena-green shadow-[0_0_10px_2px_rgba(74,222,128,0.55)]"
                : "bg-arena-red shadow-[0_0_10px_2px_rgba(248,113,113,0.5)]",
            )}
          />
        </div>
      </header>

      <div className="panel px-4 py-2.5" aria-label="Attacker progress">
        <AttackerProgressBar value={clock.progressPercentage} minimal />
      </div>

      <div className="grid gap-4 md:h-[calc(100dvh-17rem)] md:min-h-[34rem] md:grid-rows-2">
        <div className="grid min-h-0 gap-4 md:grid-cols-[minmax(0,1fr)_21rem]">
          <div className="min-h-0 overflow-y-auto pr-0.5">
            <ChallengeArena compact />
          </div>
          <div className="min-h-0 overflow-y-auto pr-0.5">
            <StorylinePanel collapsible={false} />
          </div>
        </div>

        <div className="min-h-0">
          <HomeLogsPanel />
        </div>
      </div>
    </div>
  );
}
