import { Activity, Clock3, Database, Waves } from "lucide-react";

import { Badge } from "@/components/ui/Badge";
import { Card, CardHeader } from "@/components/ui/Card";
import { formatNumber, formatTimestamp, humanizeKey } from "@/lib/format";
import type { SupportEventSummary, SupportTotals } from "@/types/api";

type SeverityTone = "danger" | "warning" | "info" | "success" | "neutral";

function severityTone(severity: string): SeverityTone {
  const normalized = severity.toLowerCase();
  if (["critical", "high"].includes(normalized)) return "danger";
  if (["medium", "warning"].includes(normalized)) return "warning";
  if (["low", "info"].includes(normalized)) return "info";
  if (["success", "ok"].includes(normalized)) return "success";
  return "neutral";
}

export function SupportEventCard({
  summary,
  totals,
}: {
  summary: SupportEventSummary;
  totals: SupportTotals;
}) {
  const severities = Object.entries(summary.bySeverity).sort(
    (left, right) => right[1] - left[1],
  );
  const types = Object.entries(summary.byType)
    .sort((left, right) => right[1] - left[1])
    .slice(0, 5);

  return (
    <Card>
      <CardHeader
        title="Event pipeline"
        description="Ingested synthetic telemetry across the scenario"
        icon={<Waves className="h-4 w-4" />}
        action={
          <Badge tone={summary.eventsLastMinute > 0 ? "success" : "neutral"}>
            {summary.eventsLastMinute > 0
              ? `${summary.eventsLastMinute}/min`
              : "Quiet"}
          </Badge>
        }
      />

      <div className="grid grid-cols-2 gap-3 p-4">
        <div className="rounded-lg border border-arena-border-soft bg-arena-bg/40 px-3 py-2.5">
          <p className="text-[10px] uppercase tracking-[0.14em] text-arena-dim">
            Events
          </p>
          <p className="mt-0.5 text-lg font-semibold text-arena-text">
            {formatNumber(summary.total)}
          </p>
        </div>
        <div className="rounded-lg border border-arena-border-soft bg-arena-bg/40 px-3 py-2.5">
          <p className="text-[10px] uppercase tracking-[0.14em] text-arena-dim">
            Submissions
          </p>
          <p className="mt-0.5 text-lg font-semibold text-arena-text">
            {formatNumber(totals.totalSubmissions)}
          </p>
        </div>
        <div className="rounded-lg border border-arena-border-soft bg-arena-bg/40 px-3 py-2.5">
          <p className="text-[10px] uppercase tracking-[0.14em] text-arena-dim">
            Score awarded
          </p>
          <p className="mt-0.5 text-lg font-semibold text-arena-accent">
            {formatNumber(totals.totalScoreAwarded)} pts
          </p>
        </div>
        <div className="rounded-lg border border-arena-border-soft bg-arena-bg/40 px-3 py-2.5">
          <p className="text-[10px] uppercase tracking-[0.14em] text-arena-dim">
            Last event
          </p>
          <p className="mt-0.5 truncate text-xs font-medium text-arena-text">
            {summary.lastEventAt ? formatTimestamp(summary.lastEventAt) : "None"}
          </p>
        </div>
      </div>

      <div className="space-y-3 border-t border-arena-border-soft p-4">
        <div>
          <p className="mb-2 flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-[0.16em] text-arena-dim">
            <Clock3 className="h-3 w-3" />
            Severity mix
          </p>
          {severities.length === 0 ? (
            <p className="text-[11px] text-arena-dim">
              No events ingested yet. Run a phase to start the log generator.
            </p>
          ) : (
            <div className="flex flex-wrap gap-1.5">
              {severities.map(([severity, count]) => (
                <Badge key={severity} tone={severityTone(severity)}>
                  {humanizeKey(severity)} · {formatNumber(count)}
                </Badge>
              ))}
            </div>
          )}
        </div>

        {types.length > 0 ? (
          <div>
            <p className="mb-2 flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-[0.16em] text-arena-dim">
              <Database className="h-3 w-3" />
              Top event types
            </p>
            <ul className="space-y-1">
              {types.map(([type, count]) => (
                <li
                  key={type}
                  className="flex items-center justify-between gap-2 text-[11px]"
                >
                  <span className="truncate font-mono text-arena-muted">
                    {type}
                  </span>
                  <span className="font-mono text-arena-dim">
                    {formatNumber(count)}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        ) : null}

        <p className="flex items-start gap-1.5 text-[10px] leading-4 text-arena-dim">
          <Activity className="mt-0.5 h-3 w-3 shrink-0 text-arena-accent" />
          Counts are derived from the backend event store. The support console
          never sees expected answers or answer hashes.
        </p>
      </div>
    </Card>
  );
}
