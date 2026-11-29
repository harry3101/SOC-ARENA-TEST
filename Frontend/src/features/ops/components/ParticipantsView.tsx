import { useMemo, useState, type FormEvent } from "react";
import {
  Ban,
  CheckCircle2,
  Crown,
  Download,
  Medal,
  UserCheck,
  UserPlus,
  UserX,
  Users,
} from "lucide-react";

import { useOps } from "@/app/providers/ops-context";
import { OpsStatusBadge } from "@/features/ops/components/OpsStatusBadge";
import { downloadParticipantsCsv } from "@/features/ops/services/participantExportService";
import type { SupportConsoleController } from "@/features/support/hooks/useSupportConsole";
import { cn } from "@/lib/cn";
import { formatNumber, formatTimestamp } from "@/lib/format";
import type { SupportParticipant } from "@/types/api";

const ONLINE_WINDOW_MS = 5 * 60 * 1000;

type AccountStatus = "ACTIVE" | "BLOCKED" | "TERMINATED";
type ConnectionState = "LIVE" | "STANDBY" | "OFFLINE";

interface OpsParticipantRow extends SupportParticipant {
  accountStatus: AccountStatus;
  connection: ConnectionState;
  email?: string;
}

function accountClass(status: AccountStatus): string {
  if (status === "TERMINATED") {
    return "border-soc-red/40 bg-soc-red/10 text-soc-red";
  }
  if (status === "BLOCKED") {
    return "border-soc-amber/40 bg-soc-amber/10 text-soc-amber";
  }
  return "border-soc-emerald/35 bg-soc-emerald/10 text-soc-emerald";
}

function connectionDot(state: ConnectionState): string {
  if (state === "LIVE") {
    return "bg-soc-emerald shadow-[0_0_7px_1px_rgba(16,185,129,0.6)]";
  }
  if (state === "STANDBY") return "bg-soc-amber";
  return "bg-soc-red";
}

function ParticipantTable({
  rows,
  support,
}: {
  rows: OpsParticipantRow[];
  support: SupportConsoleController;
}) {
  const {
    state,
    blockParticipant,
    unblockParticipant,
    setGlobalLock,
    globalLocked,
  } = useOps();

  function handleTerminate(participant: OpsParticipantRow) {
    if (
      window.confirm(
        `Terminate ${participant.displayName}? The backend will reject all future submissions from this account.`,
      )
    ) {
      support.terminateParticipant(participant);
    }
  }

  function handleReinstate(participant: OpsParticipantRow) {
    support.reinstateParticipant(participant);
    if (
      state.participantOverrides[participant.participantId]?.accountStatus ===
      "BLOCKED"
    ) {
      unblockParticipant(participant.participantId);
    }
  }

  return (
    <section className="soc-panel overflow-hidden" aria-label="Participant control">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-soc-border bg-soc-bg/45 px-4 py-2.5">
        <div className="flex items-center gap-2">
          <Users className="h-4 w-4 text-soc-cyan" />
          <div>
            <p className="font-mono text-[10px] font-bold uppercase tracking-[0.16em] text-soc-cyan">
              Participant control
            </p>
            <p className="text-[10px] uppercase tracking-[0.1em] text-soc-dim">
              Ranked accounts, connection state, and enforcement
            </p>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          <OpsStatusBadge
            className={cn(
              "border-soc-border bg-soc-bg text-soc-dim",
              globalLocked && "border-soc-amber/40 bg-soc-amber/10 text-soc-amber",
            )}
          >
            {globalLocked ? "BREAK LOCK ON" : "BREAK LOCK OFF"}
          </OpsStatusBadge>
          {globalLocked ? (
            <button
              type="button"
              onClick={() => setGlobalLock(false)}
              className="inline-flex h-6 items-center rounded border border-soc-emerald/40 bg-soc-emerald/10 px-2 font-mono text-[9px] font-bold uppercase tracking-[0.1em] text-soc-emerald"
            >
              Release
            </button>
          ) : null}
          <button
            type="button"
            onClick={() => downloadParticipantsCsv(rows)}
            disabled={rows.length === 0}
            title="Download participant roster as an Excel-compatible CSV"
            className="inline-flex h-7 items-center gap-1.5 rounded-md border border-soc-emerald/40 bg-soc-emerald/15 px-2.5 font-mono text-[9px] font-bold uppercase tracking-[0.1em] text-soc-emerald transition-colors hover:bg-soc-emerald/25 disabled:cursor-not-allowed disabled:opacity-40 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-soc-cyan/40"
          >
            <Download className="h-3.5 w-3.5" />
            Export to Excel
          </button>
        </div>
      </div>

      {rows.length === 0 ? (
        <div className="grid min-h-32 place-items-center px-4 py-8 text-center">
          <div>
            <p className="font-mono text-[11px] font-bold uppercase tracking-[0.12em] text-soc-muted">
              No participants registered
            </p>
            <p className="mt-1 text-[11px] leading-5 text-soc-dim">
              Add an analyst below to create their backend account and leaderboard
              row.
            </p>
          </div>
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[1000px] text-left text-xs">
            <thead className="bg-soc-panel-2 font-mono text-[9px] uppercase tracking-[0.12em] text-soc-dim">
              <tr className="border-b border-soc-border">
                <th className="w-14 px-3 py-2 font-semibold">Rank</th>
                <th className="px-3 py-2 font-semibold">Analyst / team</th>
                <th className="w-28 px-3 py-2 font-semibold">Connection</th>
                <th className="w-28 px-3 py-2 font-semibold">Account</th>
                <th className="w-24 px-3 py-2 text-right font-semibold">Points</th>
                <th className="w-28 px-3 py-2 font-semibold">Solved</th>
                <th className="w-40 px-3 py-2 font-semibold">Last activity</th>
                <th className="w-64 px-3 py-2 text-right font-semibold">Actions</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((participant) => {
                const busy = support.busyKey === participant.participantId;
                const terminated = participant.accountStatus === "TERMINATED";
                return (
                  <tr
                    key={participant.participantId}
                    className="border-b border-soc-border-soft/70 font-mono transition-colors hover:bg-white/[0.025]"
                  >
                    <td className="px-3 py-2">
                      <span
                        className={cn(
                          "inline-flex h-6 w-6 items-center justify-center rounded border border-soc-border bg-soc-bg text-[10px] font-bold",
                          participant.rank === 1
                            ? "text-soc-amber"
                            : participant.rank === 2
                              ? "text-soc-muted"
                              : participant.rank === 3
                                ? "text-soc-violet"
                                : "text-soc-dim",
                        )}
                      >
                        {participant.rank === 1 ? (
                          <Crown className="h-3.5 w-3.5" />
                        ) : participant.rank <= 3 ? (
                          <Medal className="h-3.5 w-3.5" />
                        ) : (
                          String(participant.rank).padStart(2, "0")
                        )}
                      </span>
                    </td>
                    <td className="px-3 py-2">
                      <p className="truncate text-[11px] font-semibold text-soc-text">
                        {participant.displayName}
                      </p>
                      <p className="truncate text-[9px] text-soc-dim">
                        {participant.email || participant.participantId}
                        {participant.isDefault ? " · DEFAULT" : ""}
                      </p>
                    </td>
                    <td className="px-3 py-2">
                      <OpsStatusBadge
                        className={
                          participant.connection === "LIVE"
                            ? "border-soc-emerald/35 bg-soc-emerald/10 text-soc-emerald"
                            : participant.connection === "STANDBY"
                              ? "border-soc-amber/35 bg-soc-amber/10 text-soc-amber"
                              : "border-soc-border bg-soc-bg text-soc-dim"
                        }
                        dot={connectionDot(participant.connection)}
                      >
                        {participant.connection}
                      </OpsStatusBadge>
                    </td>
                    <td className="px-3 py-2">
                      <OpsStatusBadge className={accountClass(participant.accountStatus)}>
                        {participant.accountStatus}
                      </OpsStatusBadge>
                    </td>
                    <td className="px-3 py-2 text-right text-[11px] font-bold tabular-nums text-soc-text">
                      {formatNumber(participant.score)}
                    </td>
                    <td className="px-3 py-2 text-[10px] text-soc-muted">
                      {participant.completedQuestions}/{participant.totalQuestions}
                      <span className="ml-1 text-soc-dim">
                        ({Math.round(participant.completionPercentage)}%)
                      </span>
                    </td>
                    <td className="px-3 py-2 text-[9px] text-soc-dim">
                      {formatTimestamp(participant.lastSubmissionAt)}
                    </td>
                    <td className="px-3 py-2">
                      <div className="flex items-center justify-end gap-1">
                        {terminated ? (
                          <button
                            type="button"
                            onClick={() => handleReinstate(participant)}
                            disabled={busy}
                            className="inline-flex h-6 items-center gap-1 rounded border border-soc-emerald/35 bg-soc-emerald/10 px-1.5 font-mono text-[9px] font-bold uppercase text-soc-emerald hover:bg-soc-emerald/20 disabled:opacity-40"
                          >
                            <UserCheck className="h-3 w-3" />
                            Reinstate
                          </button>
                        ) : (
                          <>
                            {participant.accountStatus === "BLOCKED" ? (
                              <button
                                type="button"
                                onClick={() =>
                                  unblockParticipant(participant.participantId)
                                }
                                className="inline-flex h-6 items-center gap-1 rounded border border-soc-cyan/35 bg-soc-cyan/10 px-1.5 font-mono text-[9px] font-bold uppercase text-soc-cyan hover:bg-soc-cyan/20"
                              >
                                <CheckCircle2 className="h-3 w-3" />
                                Unblock
                              </button>
                            ) : (
                              <button
                                type="button"
                                onClick={() =>
                                  blockParticipant(participant.participantId)
                                }
                                className="inline-flex h-6 items-center gap-1 rounded border border-soc-amber/40 bg-soc-amber/10 px-1.5 font-mono text-[9px] font-bold uppercase text-soc-amber hover:bg-soc-amber/20"
                              >
                                <Ban className="h-3 w-3" />
                                Block
                              </button>
                            )}
                            <button
                              type="button"
                              onClick={() => handleTerminate(participant)}
                              disabled={busy}
                              className="inline-flex h-6 items-center gap-1 rounded border border-soc-red/40 bg-soc-red/10 px-1.5 font-mono text-[9px] font-bold uppercase text-soc-red hover:bg-soc-red/20 disabled:opacity-40"
                            >
                              <UserX className="h-3 w-3" />
                              Terminate
                            </button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      {support.participantNotice ? (
        <p className="border-t border-soc-emerald/20 bg-soc-emerald/5 px-4 py-1.5 text-[10px] text-soc-emerald">
          {support.participantNotice}
        </p>
      ) : null}
      {support.participantError ? (
        <p className="border-t border-soc-red/20 bg-soc-red/5 px-4 py-1.5 text-[10px] text-soc-red">
          {support.participantError}
        </p>
      ) : null}
    </section>
  );
}

export function ParticipantsView({
  support,
}: {
  support: SupportConsoleController;
}) {
  const { state } = useOps();
  const [participantId, setParticipantId] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [formError, setFormError] = useState<string | null>(null);

  const rows = useMemo<OpsParticipantRow[]>(() => {
    const now = Date.now();
    return (support.overview?.participants ?? [])
      .map((participant) => {
        const override = state.participantOverrides[participant.participantId];
        const terminated = participant.status.toLowerCase() === "terminated";
        const accountStatus: AccountStatus = terminated
          ? "TERMINATED"
          : override?.accountStatus === "BLOCKED"
            ? "BLOCKED"
            : "ACTIVE";
        const lastSubmission = participant.lastSubmissionAt
          ? Date.parse(participant.lastSubmissionAt)
          : Number.NaN;
        const connection: ConnectionState =
          accountStatus === "TERMINATED"
            ? "OFFLINE"
            : Number.isFinite(lastSubmission) &&
                now - lastSubmission <= ONLINE_WINDOW_MS
              ? "LIVE"
              : "STANDBY";

        return {
          ...participant,
          accountStatus,
          connection,
          email: override?.email,
        };
      })
      .sort((left, right) => left.rank - right.rank);
  }, [state.participantOverrides, support.overview?.participants]);

  const activeCount = rows.filter(
    (participant) => participant.accountStatus === "ACTIVE",
  ).length;
  const blockedCount = rows.filter(
    (participant) => participant.accountStatus === "BLOCKED",
  ).length;
  const terminatedCount = rows.filter(
    (participant) => participant.accountStatus === "TERMINATED",
  ).length;
  const liveCount = rows.filter(
    (participant) => participant.connection === "LIVE",
  ).length;

  async function handleAddParticipant(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setFormError(null);
    const normalized = participantId.trim().toLowerCase();
    if (!/^[a-z0-9][a-z0-9_-]{0,63}$/.test(normalized)) {
      setFormError(
        "Use 1-64 lowercase letters, numbers, hyphens, or underscores.",
      );
      return;
    }
    const created = await support.handleRegister(normalized, displayName.trim());
    if (created) {
      setParticipantId("");
      setDisplayName("");
    }
  }

  return (
    <div className="space-y-3">
      <section className="grid gap-3 lg:grid-cols-[1fr_1.8fr]">
        <div className="soc-panel p-4" aria-label="Add participant">
          <div className="flex items-start gap-2.5">
            <span className="grid h-9 w-9 shrink-0 place-items-center rounded-lg border border-soc-emerald/35 bg-soc-emerald/10 text-soc-emerald">
              <UserPlus className="h-4 w-4" />
            </span>
            <div>
              <p className="font-mono text-[10px] font-bold uppercase tracking-[0.16em] text-soc-cyan">
                Roster
              </p>
              <h2 className="text-base font-semibold text-white">
                Add participant
              </h2>
              <p className="mt-1 text-[10px] leading-4 text-soc-dim">
                Creates the backend participant account used for scoring,
                ranking, and login.
              </p>
            </div>
          </div>

          <form
            onSubmit={(event) => void handleAddParticipant(event)}
            className="mt-3 space-y-2.5"
            noValidate
          >
            <label className="block">
              <span className="mb-1 block font-mono text-[9px] uppercase tracking-[0.12em] text-soc-muted">
                Participant ID
              </span>
              <input
                className="soc-field font-mono text-xs"
                value={participantId}
                onChange={(event) => setParticipantId(event.target.value)}
                placeholder="blue-team-02"
                maxLength={64}
                required
              />
            </label>
            <label className="block">
              <span className="mb-1 block font-mono text-[9px] uppercase tracking-[0.12em] text-soc-muted">
                Display name
              </span>
              <input
                className="soc-field text-xs"
                value={displayName}
                onChange={(event) => setDisplayName(event.target.value)}
                placeholder="Blue Team 02"
                maxLength={120}
              />
            </label>

            {formError ? (
              <p className="rounded border border-soc-amber/30 bg-soc-amber/10 px-2 py-1.5 text-[10px] leading-4 text-soc-amber">
                {formError}
              </p>
            ) : null}

            <button
              type="submit"
              disabled={support.registering}
              className="inline-flex h-8 w-full items-center justify-center gap-1.5 rounded-md border border-soc-emerald/40 bg-soc-emerald/15 px-3 font-mono text-[10px] font-bold uppercase tracking-[0.1em] text-soc-emerald transition-colors hover:bg-soc-emerald/25 disabled:opacity-40"
            >
              <UserPlus className="h-3.5 w-3.5" />
              {support.registering ? "Registering…" : "Register participant"}
            </button>
          </form>

          <div className="mt-3 grid grid-cols-2 gap-1.5 font-mono text-[9px]">
            <div className="soc-inset px-2 py-1.5">
              <p className="uppercase tracking-[0.1em] text-soc-dim">Active</p>
              <p className="text-sm font-bold text-soc-emerald">{activeCount}</p>
            </div>
            <div className="soc-inset px-2 py-1.5">
              <p className="uppercase tracking-[0.1em] text-soc-dim">Live now</p>
              <p className="text-sm font-bold text-soc-cyan">{liveCount}</p>
            </div>
            <div className="soc-inset px-2 py-1.5">
              <p className="uppercase tracking-[0.1em] text-soc-dim">Blocked</p>
              <p className="text-sm font-bold text-soc-amber">{blockedCount}</p>
            </div>
            <div className="soc-inset px-2 py-1.5">
              <p className="uppercase tracking-[0.1em] text-soc-dim">
                Terminated
              </p>
              <p className="text-sm font-bold text-soc-red">{terminatedCount}</p>
            </div>
          </div>
        </div>

        <ParticipantTable rows={rows} support={support} />
      </section>
    </div>
  );
}
