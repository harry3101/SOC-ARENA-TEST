import {
  Activity,
  BookOpen,
  CircleSlash,
  Gauge,
  RefreshCw,
  Server,
} from "lucide-react";

import type { ReactNode } from "react";

import { Badge, statusTone } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, CardHeader } from "@/components/ui/Card";
import { ErrorState, SkeletonRows } from "@/components/ui/Feedback";
import type { Scenario } from "@/types/api";
import { formatNumber, humanizeKey } from "@/lib/format";

function Meta({
  label,
  value,
  icon,
}: {
  label: string;
  value: string;
  icon: ReactNode;
}) {
  return (
    <div className="flex items-start gap-2.5 rounded-lg border border-arena-border-soft bg-arena-bg/40 px-3 py-2.5">
      <span className="mt-0.5 text-arena-dim">{icon}</span>
      <div className="min-w-0">
        <p className="text-[10px] font-semibold uppercase tracking-[0.16em] text-arena-dim">
          {label}
        </p>
        <p className="truncate text-sm font-medium text-arena-text">{value}</p>
      </div>
    </div>
  );
}

export function ScenarioOverview({
  scenario,
  loading,
  error,
  onRetry,
}: {
  scenario: Scenario | null;
  loading: boolean;
  error: string | null;
  onRetry: () => void;
}) {
  if (loading && !scenario) {
    return (
      <Card>
        <CardHeader
          title="Scenario brief"
          description="Loaded from the SOC Arena backend"
          icon={<BookOpen className="h-4 w-4" />}
        />
        <SkeletonRows rows={5} />
      </Card>
    );
  }

  if (!scenario) {
    return (
      <Card>
        <CardHeader
          title="Scenario brief"
          description="Loaded from the SOC Arena backend"
          icon={<BookOpen className="h-4 w-4" />}
        />
        <ErrorState
          title="Scenario unavailable"
          message={
            error ??
            "The scenario could not be loaded. Confirm the FastAPI backend is running and exposes the scenario endpoint."
          }
          onRetry={onRetry}
        />
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader
        title={
          <span className="flex flex-wrap items-center gap-2">
            {scenario.name}
            <Badge tone={statusTone(scenario.status)}>
              {humanizeKey(scenario.status)}
            </Badge>
          </span>
        }
        description={scenario.description}
        icon={<BookOpen className="h-4 w-4" />}
        action={
          <Button
            variant="ghost"
            size="sm"
            onClick={onRetry}
            loading={loading}
            icon={!loading ? <RefreshCw className="h-3.5 w-3.5" /> : undefined}
          >
            Reload
          </Button>
        }
      />
      <div className="grid gap-2.5 p-5 sm:grid-cols-2 xl:grid-cols-4">
        <Meta
          label="Scenario ID"
          value={scenario.id}
          icon={<Server className="h-4 w-4" />}
        />
        <Meta
          label="Difficulty"
          value={humanizeKey(scenario.difficulty)}
          icon={<Gauge className="h-4 w-4" />}
        />
        <Meta
          label="Questions"
          value={
            scenario.totalQuestions > 0
              ? formatNumber(scenario.totalQuestions)
              : "Provided at runtime"
          }
          icon={<CircleSlash className="h-4 w-4" />}
        />
        <Meta
          label="Available points"
          value={
            scenario.totalPoints > 0
              ? `${formatNumber(scenario.totalPoints)} pts`
              : "Provided at runtime"
          }
          icon={<Activity className="h-4 w-4" />}
        />
      </div>
      {error ? (
        <p className="border-t border-arena-amber/20 bg-arena-amber/5 px-5 py-2 text-[11px] text-arena-amber">
          Showing the last successful scenario payload. Refresh failed: {error}
        </p>
      ) : null}
    </Card>
  );
}
