import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  Ban,
  CheckCircle2,
  Download,
  FileSpreadsheet,
  Mail,
  RefreshCw,
  ShieldCheck,
  UserCheck,
  UserPlus,
  Users,
  X,
} from "lucide-react";

import { useAdminTeam } from "@/features/ops/hooks/useAdminTeam";
import {
  fetchFinishReports,
  getFinishReportDownloadUrl,
  type FinishReportItem,
} from "@/features/ops/services/opsService";
import { SCENARIO_ID } from "@/lib/config";
import type {
  AdminRole,
  AdminTeamMemberInput,
} from "@/features/ops/types";
import { cn } from "@/lib/cn";

const ROLES: Array<{ value: AdminRole; label: string; className: string }> = [
  {
    value: "SUPER_ADMIN",
    label: "Super Admin",
    className: "border-soc-violet/40 bg-soc-violet/10 text-soc-violet",
  },
  {
    value: "PHASE_CONTROLLER",
    label: "Phase Controller",
    className: "border-soc-cyan/40 bg-soc-cyan/10 text-soc-cyan",
  },
  {
    value: "SUPPORT_MODERATOR",
    label: "Support Moderator",
    className: "border-soc-emerald/35 bg-soc-emerald/10 text-soc-emerald",
  },
];

function roleMeta(role: AdminRole) {
  return ROLES.find((item) => item.value === role) ?? ROLES[0];
}

function SavedLeaderboardReports() {
  const [reports, setReports] = useState<FinishReportItem[]>([]);
  const [loading, setLoading] = useState(false);

  const loadReports = useCallback(async () => {
    setLoading(true);
    try {
      const items = await fetchFinishReports(SCENARIO_ID);
      setReports(items.filter((item) => item.format === "csv"));
    } catch {
      // Leave current list visible if API is briefly unreachable.
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadReports();
  }, [loadReports]);

  function formatReportTime(ms: number): string {
    return new Intl.DateTimeFormat("en-IN", {
      day: "2-digit",
      month: "short",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
      hour12: true,
      timeZone: "Asia/Kolkata",
    }).format(new Date(ms));
  }

  return (
    <section
      className="soc-panel overflow-hidden"
      aria-label="Saved leaderboard CSV files"
    >
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-soc-border bg-soc-bg/45 px-4 py-2.5">
        <div className="flex items-center gap-2">
          <FileSpreadsheet className="h-4 w-4 text-soc-emerald" />
          <div>
            <p className="font-mono text-[10px] font-bold uppercase tracking-[0.16em] text-soc-emerald">
              Leaderboard snapshots
            </p>
            <p className="text-[10px] uppercase tracking-[0.1em] text-soc-dim">
              {reports.length} saved CSV {reports.length === 1 ? "file" : "files"} (auto-saved on Reset &amp; Finish)
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={() => void loadReports()}
          disabled={loading}
          className="inline-flex h-7 items-center gap-1.5 rounded border border-soc-cyan/35 bg-soc-cyan/10 px-2.5 font-mono text-[9px] font-bold uppercase tracking-[0.1em] text-soc-cyan transition-colors hover:bg-soc-cyan/20 disabled:opacity-50"
        >
          <RefreshCw className={cn("h-3 w-3", loading && "animate-spin")} />
          Refresh
        </button>
      </div>

      {reports.length === 0 ? (
        <p className="px-4 py-6 text-center font-mono text-[10px] uppercase tracking-[0.12em] text-soc-dim">
          No leaderboard CSV snapshots saved yet. Clicking Reset or Finish in Operations automatically saves one here.
        </p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[700px] text-left font-mono text-xs">
            <thead className="bg-soc-panel-2 text-[9px] uppercase tracking-[0.12em] text-soc-dim">
              <tr className="border-b border-soc-border">
                <th className="px-3 py-2 font-semibold">Type</th>
                <th className="px-3 py-2 font-semibold">CSV File</th>
                <th className="px-3 py-2 font-semibold">Saved (IST)</th>
                <th className="px-3 py-2 text-right font-semibold">Participants</th>
                <th className="px-3 py-2 text-right font-semibold">Size</th>
                <th className="px-3 py-2 text-right font-semibold">Download</th>
              </tr>
            </thead>
            <tbody>
              {reports.map((item) => {
                const isReset =
                  item.kind === "reset" || item.filename.startsWith("reset_");
                return (
                  <tr
                    key={item.filename}
                    className="border-b border-soc-border-soft/70 transition-colors hover:bg-white/[0.025]"
                  >
                    <td className="px-3 py-2">
                      <span
                        className={cn(
                          "inline-flex rounded border px-1.5 py-0.5 text-[9px] font-bold uppercase tracking-[0.08em]",
                          isReset
                            ? "border-soc-amber/40 bg-soc-amber/10 text-soc-amber"
                            : "border-soc-emerald/40 bg-soc-emerald/10 text-soc-emerald",
                        )}
                      >
                        {isReset
                          ? `RESET · ${item.label || "PHASE"}`
                          : "FINISH"}
                      </span>
                    </td>
                    <td className="max-w-[20rem] truncate px-3 py-2 text-[10px] text-soc-text">
                      {item.filename}
                    </td>
                    <td className="whitespace-nowrap px-3 py-2 text-[10px] text-soc-muted">
                      {formatReportTime(item.createdAt)}
                    </td>
                    <td className="px-3 py-2 text-right text-[10px] tabular-nums text-soc-text">
                      {item.participantCount ?? "—"}
                    </td>
                    <td className="px-3 py-2 text-right text-[10px] tabular-nums text-soc-dim">
                      {Math.max(1, Math.round(item.sizeBytes / 1024))} KB
                    </td>
                    <td className="px-3 py-2 text-right">
                      <a
                        href={getFinishReportDownloadUrl(item.filename)}
                        download={item.filename}
                        className="inline-flex h-6 items-center gap-1 rounded border border-soc-cyan/40 bg-soc-cyan/15 px-2.5 text-[9px] font-bold uppercase tracking-[0.08em] text-soc-cyan transition-colors hover:bg-soc-cyan/25"
                      >
                        <Download className="h-3 w-3" />
                        CSV
                      </a>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

export function ManageTeamPanel() {
  const team = useAdminTeam();
  const [formOpen, setFormOpen] = useState(false);
  const [name, setName] = useState("");
  const [handle, setHandle] = useState("");
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<AdminRole>("SUPPORT_MODERATOR");
  const [error, setError] = useState<string | null>(null);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);

    const cleanName = name.trim();
    const cleanHandle = handle.trim();
    const cleanEmail = email.trim();
    if (!cleanName || !cleanHandle || !cleanEmail) {
      setError("Name, handle, and email are required.");
      return;
    }
    if (!/^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$/.test(cleanHandle)) {
      setError("Handle must use letters, numbers, dashes, or underscores.");
      return;
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(cleanEmail)) {
      setError("Enter a valid email address.");
      return;
    }
    if (
      team.members.some(
        (member) => member.handle.toLowerCase() === cleanHandle.toLowerCase(),
      )
    ) {
      setError("That handle is already authorized.");
      return;
    }

    const input: AdminTeamMemberInput = {
      name: cleanName,
      handle: cleanHandle,
      email: cleanEmail,
      role,
    };
    team.addMember(input);
    setName("");
    setHandle("");
    setEmail("");
    setRole("SUPPORT_MODERATOR");
    setFormOpen(false);
  }

  function handleRevoke(id: string, memberName: string) {
    if (
      window.confirm(`Revoke admin access for ${memberName}? This is local-only.`)
    ) {
      team.changeStatus(id, "REVOKED");
    }
  }

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <p className="font-mono text-[10px] font-bold uppercase tracking-[0.18em] text-soc-cyan">
            Access control
          </p>
          <h2 className="text-lg font-semibold tracking-tight text-white">
            Manage Team
          </h2>
          <p className="mt-1 text-[11px] text-soc-muted">
            Authorized admins and support staff for this operations console.
          </p>
        </div>

        <button
          type="button"
          onClick={() => setFormOpen((current) => !current)}
          aria-expanded={formOpen}
          className="inline-flex h-8 items-center gap-1.5 rounded-md border border-soc-cyan/40 bg-soc-cyan/15 px-3 font-mono text-[10px] font-bold uppercase tracking-[0.1em] text-soc-cyan transition-colors hover:bg-soc-cyan/25 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-soc-cyan/40"
        >
          {formOpen ? <X className="h-3.5 w-3.5" /> : <UserPlus className="h-3.5 w-3.5" />}
          {formOpen ? "Close form" : "Add team member"}
        </button>
      </div>

      {formOpen ? (
        <section className="soc-panel p-4" aria-label="Add team member">
          <div className="flex items-start gap-2.5">
            <span className="grid h-9 w-9 shrink-0 place-items-center rounded-lg border border-soc-emerald/35 bg-soc-emerald/10 text-soc-emerald">
              <UserPlus className="h-4 w-4" />
            </span>
            <div>
              <h3 className="text-sm font-semibold text-white">Add team member</h3>
              <p className="mt-0.5 text-[10px] leading-4 text-soc-dim">
                Grants local access to the hidden ops console. No backend account
                is created.
              </p>
            </div>
          </div>

          <form
            onSubmit={handleSubmit}
            className="mt-3 grid gap-2.5 md:grid-cols-2"
            noValidate
          >
            <label className="block">
              <span className="mb-1 block font-mono text-[9px] uppercase tracking-[0.12em] text-soc-muted">
                Name
              </span>
              <input
                className="soc-field text-xs"
                value={name}
                onChange={(event) => setName(event.target.value)}
                placeholder="Alex Morgan"
                maxLength={120}
              />
            </label>
            <label className="block">
              <span className="mb-1 block font-mono text-[9px] uppercase tracking-[0.12em] text-soc-muted">
                Handle / Username
              </span>
              <input
                className="soc-field font-mono text-xs"
                value={handle}
                onChange={(event) => setHandle(event.target.value)}
                placeholder="alex.morgan"
                maxLength={64}
              />
            </label>
            <label className="block">
              <span className="mb-1 block font-mono text-[9px] uppercase tracking-[0.12em] text-soc-muted">
                Email
              </span>
              <input
                className="soc-field text-xs"
                type="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                placeholder="alex@soc-arena.local"
                maxLength={160}
              />
            </label>
            <label className="block">
              <span className="mb-1 block font-mono text-[9px] uppercase tracking-[0.12em] text-soc-muted">
                Role
              </span>
              <select
                className="soc-select text-xs"
                value={role}
                onChange={(event) => setRole(event.target.value as AdminRole)}
              >
                {ROLES.map((item) => (
                  <option key={item.value} value={item.value}>
                    {item.label}
                  </option>
                ))}
              </select>
            </label>

            {error ? (
              <p
                role="alert"
                className="rounded border border-soc-amber/30 bg-soc-amber/10 px-2.5 py-1.5 text-[10px] leading-4 text-soc-amber md:col-span-2"
              >
                {error}
              </p>
            ) : null}

            <button
              type="submit"
              className="inline-flex h-8 items-center justify-center gap-1.5 rounded-md border border-soc-emerald/40 bg-soc-emerald/15 px-3 font-mono text-[10px] font-bold uppercase tracking-[0.1em] text-soc-emerald transition-colors hover:bg-soc-emerald/25 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-soc-cyan/40 md:col-span-2"
            >
              <UserPlus className="h-3.5 w-3.5" />
              Save team member
            </button>
          </form>
        </section>
      ) : null}

      <section className="soc-panel overflow-hidden" aria-label="Authorized team">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-soc-border bg-soc-bg/45 px-4 py-2.5">
          <div className="flex items-center gap-2">
            <Users className="h-4 w-4 text-soc-cyan" />
            <div>
              <p className="font-mono text-[10px] font-bold uppercase tracking-[0.16em] text-soc-cyan">
                Authorized staff
              </p>
              <p className="text-[10px] uppercase tracking-[0.1em] text-soc-dim">
                {team.members.length} roster entries
              </p>
            </div>
          </div>
          <span className="inline-flex items-center gap-1.5 rounded border border-soc-border bg-soc-bg px-2 py-0.5 font-mono text-[9px] font-bold uppercase tracking-[0.1em] text-soc-dim">
            <ShieldCheck className="h-3 w-3 text-soc-cyan" />
            LOCAL ROSTER SERVICE
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full min-w-[820px] text-left text-xs">
            <thead className="bg-soc-panel-2 font-mono text-[9px] uppercase tracking-[0.12em] text-soc-dim">
              <tr className="border-b border-soc-border">
                <th className="px-3 py-2 font-semibold">Name / Handle</th>
                <th className="px-3 py-2 font-semibold">Email</th>
                <th className="w-40 px-3 py-2 font-semibold">Role</th>
                <th className="w-24 px-3 py-2 font-semibold">Status</th>
                <th className="w-64 px-3 py-2 text-right font-semibold">Actions</th>
              </tr>
            </thead>
            <tbody>
              {team.members.map((member) => {
                const meta = roleMeta(member.role);
                const revoked = member.status === "REVOKED";
                return (
                  <tr
                    key={member.id}
                    className={cn(
                      "border-b border-soc-border-soft/70 font-mono transition-colors hover:bg-white/[0.025]",
                      revoked && "opacity-60",
                    )}
                  >
                    <td className="px-3 py-2">
                      <p className="text-[11px] font-semibold text-soc-text">
                        {member.name}
                      </p>
                      <p className="text-[9px] text-soc-dim">@{member.handle}</p>
                    </td>
                    <td className="px-3 py-2">
                      <span className="inline-flex items-center gap-1.5 text-[10px] text-soc-muted">
                        <Mail className="h-3 w-3 text-soc-dim" />
                        {member.email}
                      </span>
                    </td>
                    <td className="px-3 py-2">
                      <span
                        className={cn(
                          "inline-flex rounded border px-1.5 py-0.5 text-[9px] font-bold uppercase tracking-[0.08em]",
                          meta.className,
                        )}
                      >
                        {meta.label}
                      </span>
                    </td>
                    <td className="px-3 py-2">
                      <span
                        className={cn(
                          "inline-flex items-center gap-1 rounded border px-1.5 py-0.5 text-[9px] font-bold uppercase tracking-[0.08em]",
                          revoked
                            ? "border-soc-red/40 bg-soc-red/10 text-soc-red"
                            : "border-soc-emerald/35 bg-soc-emerald/10 text-soc-emerald",
                        )}
                      >
                        <span
                          className={cn(
                            "h-1.5 w-1.5 rounded-full",
                            revoked ? "bg-soc-red" : "bg-soc-emerald",
                          )}
                        />
                        {member.status}
                      </span>
                    </td>
                    <td className="px-3 py-2">
                      <div className="flex items-center justify-end gap-1.5">
                        <select
                          aria-label={`Change role for ${member.name}`}
                          className="h-6 rounded border border-soc-border bg-soc-bg px-1.5 font-mono text-[9px] text-soc-muted outline-none focus:border-soc-cyan/60"
                          value={member.role}
                          onChange={(event) =>
                            team.changeRole(
                              member.id,
                              event.target.value as AdminRole,
                            )
                          }
                        >
                          {ROLES.map((item) => (
                            <option key={item.value} value={item.value}>
                              {item.label}
                            </option>
                          ))}
                        </select>
                        {revoked ? (
                          <button
                            type="button"
                            onClick={() => team.changeStatus(member.id, "ACTIVE")}
                            className="inline-flex h-6 items-center gap-1 rounded border border-soc-emerald/35 bg-soc-emerald/10 px-1.5 font-mono text-[9px] font-bold uppercase text-soc-emerald hover:bg-soc-emerald/20"
                          >
                            <UserCheck className="h-3 w-3" />
                            Restore
                          </button>
                        ) : (
                          <button
                            type="button"
                            onClick={() => handleRevoke(member.id, member.name)}
                            className="inline-flex h-6 items-center gap-1 rounded border border-soc-red/40 bg-soc-red/10 px-1.5 font-mono text-[9px] font-bold uppercase text-soc-red hover:bg-soc-red/20"
                          >
                            <Ban className="h-3 w-3" />
                            Revoke
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {team.members.every((member) => member.status === "REVOKED") ? (
          <p className="flex items-center gap-1.5 border-t border-soc-amber/20 bg-soc-amber/5 px-4 py-2 text-[10px] text-soc-amber">
            <CheckCircle2 className="h-3 w-3" />
            All local admin access is revoked. Restore a member to regain ops
            access.
          </p>
        ) : null}
      </section>

      <SavedLeaderboardReports />

      <p className="flex items-start gap-2 rounded-lg border border-soc-border-soft bg-soc-panel/60 px-3 py-2 font-mono text-[9px] leading-4 text-soc-dim">
        <ShieldCheck className="mt-0.5 h-3 w-3 shrink-0 text-soc-cyan" />
        Manage Team is a local service stub stored in this browser and synced
        across tabs. It is ready to be swapped for FastAPI admin/auth endpoints;
        the ops access key remains a separate client-side gate.
      </p>
    </div>
  );
}
