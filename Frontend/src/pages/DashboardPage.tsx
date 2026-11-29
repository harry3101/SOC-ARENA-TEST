import { useState } from "react";
import { TerminalSquare } from "lucide-react";

import { ChallengeArena } from "@/features/dashboard/components/ChallengeArena";
import { ConnectionStatusPanel } from "@/features/dashboard/components/ConnectionStatusPanel";
import { MissionBanner } from "@/features/dashboard/components/MissionBanner";
import { StorylinePanel } from "@/features/dashboard/components/StorylinePanel";
import { SubmissionHistory } from "@/features/dashboard/components/SubmissionHistory";
import { EventExplorer } from "@/features/events/components/EventExplorer";
import { LeaderboardCard } from "@/features/leaderboard/components/LeaderboardCard";
import { useArena } from "@/app/providers/arena-context";

export function DashboardPage() {
  const { progress } = useArena();
  const [storylineOpen, setStorylineOpen] = useState(true);

  return (
    <div className="space-y-5">
      <MissionBanner />

      <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_21rem]">
        <div className="min-w-0">
          <ChallengeArena />
        </div>

        <div className="min-w-0 space-y-4 xl:sticky xl:top-24 xl:self-start">
          <ConnectionStatusPanel />
          <StorylinePanel
            open={storylineOpen}
            onToggle={() => setStorylineOpen((current) => !current)}
          />
        </div>
      </div>

      <div className="grid gap-5 xl:grid-cols-2">
        <LeaderboardCard />
        <SubmissionHistory submissions={progress?.submissions ?? []} />
      </div>

      <section
        id="logs"
        className="scroll-mt-24 space-y-3"
        aria-label="Scenario logs"
      >
        <div className="flex flex-wrap items-end justify-between gap-2">
          <div>
            <p className="flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-[0.2em] text-arena-dim">
              <TerminalSquare className="h-3.5 w-3.5" />
              Logs
            </p>
            <h2 className="mt-0.5 text-lg font-semibold tracking-tight text-arena-text">
              Live event logs
            </h2>
          </div>
          <p className="text-[11px] text-arena-dim">
            Server-side events, newest first. Select a row to inspect its payload.
          </p>
        </div>
        <EventExplorer compact />
      </section>
    </div>
  );
}
