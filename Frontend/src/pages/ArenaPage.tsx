import { useMemo, useState } from "react";

import { useArena } from "@/app/providers/arena-context";
import { useAuth } from "@/app/providers/auth-context";
import { useOps } from "@/app/providers/ops-context";
import { ConsoleBackdrop } from "@/components/layout/ConsoleBackdrop";
import { AccessRevokedOverlay } from "@/features/arena/components/AccessRevokedOverlay";
import { ArenaHeader } from "@/features/arena/components/ArenaHeader";
import { ArenaQuestionsPanel } from "@/features/arena/components/ArenaQuestionsPanel";
import { BreakLockOverlay } from "@/features/arena/components/BreakLockOverlay";
import { PhaseHistoryDrawer } from "@/features/arena/components/PhaseHistoryDrawer";
import { PhaseStorylinePanel } from "@/features/arena/components/PhaseStorylinePanel";
import { SiemLogsPanel } from "@/features/arena/components/SiemLogsPanel";
import { Top10Modal } from "@/features/arena/components/Top10Modal";
import { UrgencyPulseOverlay } from "@/features/arena/components/UrgencyPulseOverlay";
import { RankChangeToast } from "@/features/arena/components/RankChangeToast";

import { buildArenaStandings } from "@/features/arena/data/arenaStandings";
import { useActivePhaseView } from "@/features/arena/hooks/useActivePhaseView";

type RevokeStatus = "BLOCKED" | "TERMINATED" | null;

export function ArenaPage() {
  const { session, logout } = useAuth();
  const {
    participantId,
    participants,
    progress,
    connectionStatus,
  } = useArena();
  const { state, globalLocked } = useOps();
  const phase = useActivePhaseView();
  const [top10Open, setTop10Open] = useState(false);
  const [historyOpen, setHistoryOpen] = useState(false);

  const { top10, current: ownEntry, totalDisplayCount } = useMemo(
    () => buildArenaStandings(participants, participantId),
    [participantId, participants],
  );

  const override = state.participantOverrides[participantId];
  const backendStatus = (
    ownEntry?.status ??
    progress?.participantStatus ??
    ""
  ).toLowerCase();

  const revoked = useMemo<RevokeStatus>(() => {
    if (backendStatus === "terminated") return "TERMINATED";
    if (override?.accountStatus === "BLOCKED" || backendStatus === "blocked") {
      return "BLOCKED";
    }
    return null;
  }, [backendStatus, override?.accountStatus]);

  const handle =
    ownEntry?.displayName?.trim() ||
    session?.teamName?.trim() ||
    participantId ||
    "analyst";

  const rank = ownEntry?.rank ?? null;
  const points = ownEntry?.score ?? progress?.totalScore ?? 0;
  const online = connectionStatus === "online";

  const phaseRunning = phase.status === "RUNNING" && !globalLocked && !revoked;
  const urgent =
    phaseRunning && phase.remainingSeconds > 0 && phase.remainingSeconds <= 120;

  return (
    <div className="arena-console flex h-screen flex-col overflow-hidden bg-soc-bg text-soc-text">
      <ConsoleBackdrop />
      <ArenaHeader
        phaseCode={phase.code}
        phaseNumber={phase.number}
        totalPhases={phase.totalPhases}
        phaseName={phase.name}
        phaseStatus={phase.status}
        remainingSeconds={phase.remainingSeconds}
        handle={handle}
        teamName={session?.teamName ?? ""}
        rank={rank}
        points={points}
        online={online}
        urgent={urgent}
        onOpenMenu={() => setHistoryOpen(true)}
        onOpenTop10={() => setTop10Open(true)}
      />

      <main className="grid min-h-0 flex-1 grid-cols-1 gap-3 p-3 lg:grid-cols-12">
        {/* Left Column (42%): 50/50 Phase Intelligence + Investigation Questions */}
        <div className="grid min-h-0 grid-rows-2 gap-3 lg:col-span-5">
          <PhaseStorylinePanel phase={phase} />
          <ArenaQuestionsPanel />
        </div>

        {/* Right Column (58%): Full-Height Live SIEM Telemetry */}
        <div className="flex min-h-0 flex-col lg:col-span-7">
          <SiemLogsPanel />
        </div>
      </main>


      <UrgencyPulseOverlay
        remainingSeconds={phase.remainingSeconds}
        active={phaseRunning}
      />

      <RankChangeToast rank={rank} resetKey={participantId} />


      <Top10Modal
        open={top10Open}
        onClose={() => setTop10Open(false)}
        entries={top10}
        currentEntry={ownEntry}
        totalCount={totalDisplayCount}
        participantId={participantId}
      />

      <PhaseHistoryDrawer
        open={historyOpen}
        onClose={() => setHistoryOpen(false)}
      />

      {globalLocked && !revoked ? <BreakLockOverlay /> : null}

      {revoked ? (
        <AccessRevokedOverlay
          status={revoked}
          participantId={participantId}
          onSignOut={logout}
        />
      ) : null}
    </div>
  );
}
