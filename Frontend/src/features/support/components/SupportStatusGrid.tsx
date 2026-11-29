import {
  Activity,
  Cpu,
  Database,
  RadioTower,
  Server,
  Users,
  type LucideIcon,
} from "lucide-react";

import { Badge } from "@/components/ui/Badge";
import { Card, CardHeader } from "@/components/ui/Card";
import { cn } from "@/lib/cn";
import { humanizeKey } from "@/lib/format";
import type { SupportAttacker, SupportSubsystem } from "@/types/api";

const ICONS: Record<string, LucideIcon> = {
  backend: Server,
  phase_engine: Activity,
  attacker: Cpu,
  log_generator: RadioTower,
  database: Database,
  participants: Users,
};

const TONES = {
  success: "border-arena-green/25 bg-arena-green/5 text-arena-green",
  accent: "border-arena-accent/25 bg-arena-accent/5 text-arena-accent",
  warning: "border-arena-amber/25 bg-arena-amber/5 text-arena-amber",
  danger: "border-arena-red/25 bg-arena-red/5 text-arena-red",
  neutral: "border-arena-border-soft bg-arena-panel-2/60 text-arena-muted",
} as const;

function toneFor(status: string): keyof typeof TONES {
  const normalized = status.toLowerCase();
  if (["online", "ready", "running", "streaming", "active"].includes(normalized)) {
    return "success";
  }
  if (["completed", "exited"].includes(normalized)) return "accent";
  if (["waiting", "starting", "idle", "pending"].includes(normalized)) {
    return "warning";
  }
  if (["failed", "error", "offline"].includes(normalized)) return "danger";
  return "neutral";
}

export function SupportStatusGrid({
  subsystems,
  attacker,
}: {
  subsystems: SupportSubsystem[];
  attacker: SupportAttacker;
}) {
  return (
    <Card>
      <CardHeader
        title="Subsystem health"
        description="Live status for the control plane and synthetic traffic pipeline"
        icon={<Activity className="h-4 w-4" />}
        action={
          <Badge tone={attacker.running ? "success" : "neutral"}>
            {attacker.running ? `PID ${attacker.pid ?? "—"}` : "Attacker offline"}
          </Badge>
        }
      />

      <div className="grid gap-3 p-4 sm:grid-cols-2 xl:grid-cols-3">
        {subsystems.map((subsystem) => {
          const Icon = ICONS[subsystem.key] ?? Activity;
          const tone = toneFor(subsystem.status);
          return (
            <div
              key={subsystem.key}
              className={cn(
                "rounded-lg border px-3 py-3 transition-colors",
                TONES[tone],
              )}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="flex items-center gap-2 text-xs font-semibold text-arena-text">
                  <Icon className="h-3.5 w-3.5" />
                  {subsystem.label}
                </span>
                <span className="rounded-full border border-current/30 px-2 py-0.5 text-[10px] font-medium uppercase tracking-wide">
                  {humanizeKey(subsystem.status)}
                </span>
              </div>
              <p className="mt-2 text-[11px] leading-4 text-arena-muted">
                {subsystem.detail}
              </p>
            </div>
          );
        })}
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-arena-border-soft px-4 py-2.5 text-[10px] text-arena-dim">
        <span className="font-mono">
          API · {attacker.apiUrl ?? "not configured"}
        </span>
        <span className="truncate font-mono" title={attacker.logPath}>
          Log · {attacker.logPath ?? "not configured"}
        </span>
      </div>
    </Card>
  );
}
