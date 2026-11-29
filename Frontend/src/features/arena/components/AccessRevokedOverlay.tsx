import { LogOut, ShieldX } from "lucide-react";

export function AccessRevokedOverlay({
  status,
  participantId,
  onSignOut,
}: {
  status: "BLOCKED" | "TERMINATED";
  participantId: string;
  onSignOut: () => void;
}) {
  const terminated = status === "TERMINATED";

  return (
    <div
      role="alertdialog"
      aria-modal="true"
      aria-label={
        terminated ? "Participant account terminated" : "Analyst session blocked"
      }
      className="fixed inset-0 z-[110] grid place-items-center overflow-hidden bg-soc-bg p-4"
    >
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(700px_360px_at_50%_18%,rgba(239,68,68,0.13),transparent_65%)]" />
      <div className="pointer-events-auto relative w-full max-w-md rounded-2xl border-2 border-soc-red/45 bg-soc-panel p-8 text-center shadow-[0_0_70px_rgba(239,68,68,0.17)]">
        <div className="mx-auto grid h-16 w-16 place-items-center rounded-full border border-soc-red/40 bg-soc-red/10 text-soc-red">
          <ShieldX className="h-8 w-8" />
        </div>

        <p className="mt-5 inline-flex items-center rounded border border-soc-red/30 bg-soc-red/10 px-3 py-1 font-mono text-[10px] font-bold uppercase tracking-[0.2em] text-soc-red">
          {terminated ? "Account terminated" : "Access suspended"}
        </p>
        <h1 className="mt-3 text-2xl font-semibold tracking-tight text-white">
          {terminated ? "PARTICIPANT DISQUALIFIED" : "ANALYST SESSION BLOCKED"}
        </h1>
        <p className="mt-3 text-sm leading-6 text-soc-muted">
          {terminated
            ? "Your account has been permanently terminated from the SOC Arena event by Operations Command."
            : "Your terminal connection has been temporarily blocked by Arena Support. Stand by for clearance."}
        </p>

        <div className="soc-inset mt-6 px-4 py-3 font-mono text-[11px] leading-5 text-soc-red">
          <p>PARTICIPANT: {participantId}</p>
          <p>STATUS: DISCONNECTED // TELEMETRY REVOKED</p>
        </div>

        <button
          type="button"
          onClick={onSignOut}
          className="mt-5 inline-flex h-9 items-center justify-center gap-2 rounded-lg border border-soc-border bg-soc-panel-2 px-4 font-mono text-xs font-semibold text-soc-muted transition-colors hover:border-soc-red/40 hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-soc-cyan/40"
        >
          <LogOut className="h-3.5 w-3.5" />
          Sign out
        </button>
      </div>
    </div>
  );
}
