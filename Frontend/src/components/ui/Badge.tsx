import type { ReactNode } from "react";

import { cn } from "@/lib/cn";

type BadgeTone =
  | "neutral"
  | "accent"
  | "success"
  | "warning"
  | "danger"
  | "info"
  | "violet";

const tones: Record<BadgeTone, string> = {
  neutral:
    "border-arena-border bg-arena-panel-2 text-arena-muted",
  accent:
    "border-arena-accent/30 bg-arena-accent/10 text-arena-accent",
  success:
    "border-arena-green/30 bg-arena-green/10 text-arena-green",
  warning:
    "border-arena-amber/30 bg-arena-amber/10 text-arena-amber",
  danger: "border-arena-red/30 bg-arena-red/10 text-arena-red",
  info: "border-arena-blue/30 bg-arena-blue/10 text-arena-blue",
  violet:
    "border-arena-violet/30 bg-arena-violet/10 text-arena-violet",
};

export function Badge({
  children,
  tone = "neutral",
  className,
}: {
  children: ReactNode;
  tone?: BadgeTone;
  className?: string;
}) {
  return <span className={cn("chip", tones[tone], className)}>{children}</span>;
}

export function statusTone(status?: string): BadgeTone {
  const normalized = (status ?? "").toLowerCase();
  if (["active", "live", "open", "available", "in_progress", "running"].includes(normalized)) {
    return "success";
  }
  if (["completed", "solved", "passed", "qualified"].includes(normalized)) {
    return "accent";
  }
  if (["error", "failed", "blocked", "closed"].includes(normalized)) {
    return "danger";
  }
  if (["pending", "paused", "waiting", "locked"].includes(normalized)) {
    return "warning";
  }
  return "neutral";
}
