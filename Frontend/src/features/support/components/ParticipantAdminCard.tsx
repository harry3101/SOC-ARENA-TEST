import { useState, type FormEvent } from "react";
import {
  Crown,
  Medal,
  RotateCcw,
  UserCheck,
  UserPlus,
  Users,
  UserX,
} from "lucide-react";

import { Badge, statusTone } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/Feedback";
import { ProgressBar } from "@/components/ui/ProgressBar";
import { cn } from "@/lib/cn";
import { formatNumber, formatTimestamp, humanizeKey } from "@/lib/format";
import type { SupportParticipant, SupportTotals } from "@/types/api";

const RANK_TONES = ["text-arena-amber", "text-arena-muted", "text-arena-violet"];
const ID_PATTERN = /^[a-z0-9][a-z0-9_-]{0,63}$/;

export function ParticipantAdminCard({
  participants,
  totals,
  busyKey,
  registering,
  notice,
  error,
  onRegister,
  onTerminate,
  onReinstate,
  onReset,
}: {
  participants: SupportParticipant[];
  totals: SupportTotals;
  busyKey: string | null;
  registering: boolean;
  notice: string | null;
  error: string | null;
  onRegister: (participantId: string, displayName: string) => Promise<boolean>;
  onTerminate: (participant: SupportParticipant) => void;
  onReinstate: (participant: SupportParticipant) => void;
  onReset: (participant: SupportParticipant) => void;
}) {
  const [participantId, setParticipantId] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [formError, setFormError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const normalized = participantId.trim().toLowerCase();
    setFormError(null);
    if (!ID_PATTERN.test(normalized)) {
      setFormError(
        "Use 1-64 lowercase letters, numbers, hyphens, or underscores.",
      );
      return;
    }
    const created = await onRegister(normalized, displayName.trim());
    if (created) {
      setParticipantId("");
      setDisplayName("");
    }
  }

  function handleTerminate(participant: SupportParticipant) {
    if (
      window.confirm(
        `Terminate ${participant.displayName}? They will be blocked from submitting answers until reinstated.`,
      )
    ) {
      onTerminate(participant);
    }
  }

  function handleReset(participant: SupportParticipant) {
    if (
      window.confirm(
        `Clear all submissions and points for ${participant.displayName}? Their account and status stay unchanged.`,
      )
    ) {
      onReset(participant);
    }
  }

  return (
    <section className="space-y-3" aria-labelledby="participant-standings">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-[10px] font-semibold uppercase tracking-[0.22em] text-arena-accent">
            Separate section
          </p>
          <h2
            id="participant-standings"
            className="mt-1 text-xl font-semibold tracking-tight text-arena-text"
          >
            Participant ranks &amp; points
          </h2>
          <p className="mt-1 max-w-2xl text-xs leading-5 text-arena-muted">
            Backend-scored standings for every registered participant. Tech
            support can terminate, reinstate, or reset individual accounts
            without touching anyone else&apos;s score.
          </p>
        </div>
        <div className="flex flex-wrap gap-1.5">
          <Badge tone="accent">{totals.participants} registered</Badge>
          <Badge tone="success">{totals.activeParticipants} active</Badge>
          <Badge tone="danger">
            {totals.terminatedParticipants} terminated
          </Badge>
          <Badge tone="info">
            {formatNumber(totals.totalScoreAwarded)} pts awarded
          </Badge>
        </div>
      </div>

      <Card>
        <CardHeader
          title="Leaderboard and account control"
          description="Scores are derived from correct backend submissions per participant"
          icon={<Users className="h-4 w-4" />}
          action={
            <Badge tone="neutral">
              {totals.totalSubmissions} submissions
            </Badge>
          }
        />

        {participants.length === 0 ? (
          <EmptyState
            title="No participants registered"
            description="Register a participant below to give them a separate score, completion state, and leaderboard rank."
            icon={<Users className="h-5 w-5" />}
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[920px] text-left text-sm">
              <thead>
                <tr className="table-header">
                  <th className="px-4 py-2.5 font-semibold">Rank</th>
                  <th className="px-4 py-2.5 font-semibold">Participant</th>
                  <th className="px-4 py-2.5 font-semibold">Status</th>
                  <th className="px-4 py-2.5 text-right font-semibold">Points</th>
                  <th className="px-4 py-2.5 font-semibold">Completion</th>
                  <th className="px-4 py-2.5 font-semibold">Last activity</th>
                  <th className="px-4 py-2.5 text-right font-semibold">Actions</th>
                </tr>
              </thead>
              <tbody>
                {participants.map((participant) => {
                  const terminated = participant.status === "terminated";
                  const rowBusy = busyKey === participant.participantId;
                  return (
                    <tr key={participant.participantId} className="table-row">
                      <td className="px-4 py-3">
                        <span
                          className={cn(
                            "grid h-7 w-7 place-items-center rounded-md border border-arena-border bg-arena-panel-2 text-[11px] font-semibold",
                            RANK_TONES[participant.rank - 1] ?? "text-arena-dim",
                          )}
                        >
                          {participant.rank === 1 ? (
                            <Crown className="h-3.5 w-3.5" />
                          ) : participant.rank <= 3 ? (
                            <Medal className="h-3.5 w-3.5" />
                          ) : (
                            participant.rank
                          )}
                        </span>
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex items-center gap-2">
                          <div className="min-w-0">
                            <p className="truncate text-sm font-medium text-arena-text">
                              {participant.displayName}
                            </p>
                            <p className="truncate font-mono text-[10px] text-arena-dim">
                              {participant.participantId}
                            </p>
                          </div>
                          {participant.isDefault ? (
                            <Badge tone="accent">default</Badge>
                          ) : null}
                        </div>
                      </td>
                      <td className="px-4 py-3">
                        <Badge tone={statusTone(participant.status)}>
                          {humanizeKey(participant.status)}
                        </Badge>
                      </td>
                      <td className="px-4 py-3 text-right font-mono text-sm font-semibold text-arena-text">
                        {formatNumber(participant.score)}
                      </td>
                      <td className="px-4 py-3">
                        <div className="w-32">
                          <div className="mb-1 flex items-center justify-between text-[10px] text-arena-dim">
                            <span>
                              {participant.completedQuestions}/
                              {participant.totalQuestions}
                            </span>
                            <span>{Math.round(participant.completionPercentage)}%</span>
                          </div>
                          <ProgressBar
                            value={participant.completionPercentage}
                            tone={
                              terminated
                                ? "danger"
                                : participant.completionPercentage >= 100
                                  ? "success"
                                  : "accent"
                            }
                            label={`${participant.displayName} completion`}
                          />
                        </div>
                      </td>
                      <td className="px-4 py-3 text-[11px] text-arena-muted">
                        {formatTimestamp(participant.lastSubmissionAt)}
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex flex-wrap items-center justify-end gap-1.5">
                          {terminated ? (
                            <Button
                              variant="secondary"
                              size="sm"
                              onClick={() => onReinstate(participant)}
                              loading={rowBusy}
                              icon={<UserCheck className="h-3.5 w-3.5" />}
                            >
                              Reinstate
                            </Button>
                          ) : (
                            <Button
                              variant="danger"
                              size="sm"
                              onClick={() => handleTerminate(participant)}
                              loading={rowBusy}
                              icon={<UserX className="h-3.5 w-3.5" />}
                            >
                              Terminate
                            </Button>
                          )}
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => handleReset(participant)}
                            loading={rowBusy}
                            icon={<RotateCcw className="h-3.5 w-3.5" />}
                          >
                            Reset
                          </Button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        {notice ? (
          <p className="border-t border-arena-green/20 bg-arena-green/5 px-4 py-2 text-[11px] text-arena-green">
            {notice}
          </p>
        ) : null}
        {error ? (
          <p className="border-t border-arena-red/20 bg-arena-red/5 px-4 py-2 text-[11px] text-arena-red">
            {error}
          </p>
        ) : null}

        <form
          onSubmit={(event) => void handleSubmit(event)}
          className="grid gap-3 border-t border-arena-border-soft bg-arena-panel-2/30 p-4 sm:grid-cols-[1fr_1fr_auto] sm:items-end"
        >
          <label className="space-y-1 text-[11px] text-arena-muted">
            <span className="font-medium text-arena-text">Participant ID</span>
            <input
              className="field"
              value={participantId}
              onChange={(event) => setParticipantId(event.target.value)}
              placeholder="e.g. blue-team-02"
              maxLength={64}
              required
            />
          </label>
          <label className="space-y-1 text-[11px] text-arena-muted">
            <span className="font-medium text-arena-text">Display name</span>
            <input
              className="field"
              value={displayName}
              onChange={(event) => setDisplayName(event.target.value)}
              placeholder="e.g. Blue Team 02"
              maxLength={120}
            />
          </label>
          <Button
            type="submit"
            variant="primary"
            loading={registering}
            icon={<UserPlus className="h-4 w-4" />}
          >
            Register participant
          </Button>
          {formError ? (
            <p className="text-[11px] text-arena-red sm:col-span-3">{formError}</p>
          ) : null}
        </form>
      </Card>
    </section>
  );
}
