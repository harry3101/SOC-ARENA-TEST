import { useEffect } from "react";
import {
  ChevronRight,
  Gauge,
  ShieldCheck,
  Users,
  X,
  type LucideIcon,
} from "lucide-react";

import { cn } from "@/lib/cn";
import type { OpsView } from "@/features/ops/types";

const NAV_ITEMS: Array<{
  id: OpsView;
  label: string;
  description: string;
  icon: LucideIcon;
}> = [
  {
    id: "operations",
    label: "Operations & Phases",
    description: "Break lock · 5-phase simulation",
    icon: Gauge,
  },
  {
    id: "participants",
    label: "Participants",
    description: "Roster · enforcement · export",
    icon: Users,
  },
  {
    id: "team",
    label: "Manage Team",
    description: "Admin & support access",
    icon: ShieldCheck,
  },
];

export function OpsNavDrawer({
  open,
  activeView,
  onSelect,
  onClose,
}: {
  open: boolean;
  activeView: OpsView;
  onSelect: (view: OpsView) => void;
  onClose: () => void;
}) {
  useEffect(() => {
    if (!open) return;
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [onClose, open]);

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-40" aria-label="Operations navigation">
      <button
        type="button"
        aria-label="Close navigation"
        onClick={onClose}
        className="absolute inset-0 h-full w-full cursor-default bg-black/65 backdrop-blur-[2px]"
      />

      <aside
        role="dialog"
        aria-modal="true"
        aria-label="Admin console views"
        className="drawer-enter absolute inset-y-0 left-0 flex w-[19rem] max-w-[85vw] flex-col border-r border-soc-border bg-soc-panel shadow-[20px_0_60px_-25px_rgba(0,0,0,0.95)]"
      >
        <div className="flex shrink-0 items-center justify-between border-b border-soc-border px-4 py-3.5">
          <div>
            <p className="font-mono text-[10px] font-bold uppercase tracking-[0.18em] text-soc-cyan">
              SOC Arena
            </p>
            <p className="text-[10px] uppercase tracking-[0.14em] text-soc-dim">
              Admin navigation
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close navigation drawer"
            className="grid h-7 w-7 place-items-center rounded border border-soc-border bg-soc-bg text-soc-dim transition-colors hover:text-soc-text focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-soc-cyan/40"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1.5 overflow-y-auto p-3">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = item.id === activeView;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => {
                  onSelect(item.id);
                  onClose();
                }}
                aria-current={active ? "page" : undefined}
                className={cn(
                  "group flex w-full items-center gap-3 rounded-lg border px-3 py-2.5 text-left transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-soc-cyan/40",
                  active
                    ? "border-soc-cyan/45 bg-soc-cyan/10"
                    : "border-transparent hover:border-soc-border hover:bg-soc-panel-2",
                )}
              >
                <span
                  className={cn(
                    "grid h-8 w-8 shrink-0 place-items-center rounded-md border",
                    active
                      ? "border-soc-cyan/40 bg-soc-cyan/15 text-soc-cyan"
                      : "border-soc-border bg-soc-bg text-soc-dim group-hover:text-soc-text",
                  )}
                >
                  <Icon className="h-4 w-4" />
                </span>
                <span className="min-w-0 flex-1">
                  <span
                    className={cn(
                      "block truncate text-xs font-semibold",
                      active ? "text-soc-cyan" : "text-soc-text",
                    )}
                  >
                    {item.label}
                  </span>
                  <span className="mt-0.5 block truncate font-mono text-[9px] uppercase tracking-[0.08em] text-soc-dim">
                    {item.description}
                  </span>
                </span>
                <ChevronRight
                  className={cn(
                    "h-3.5 w-3.5 shrink-0",
                    active ? "text-soc-cyan" : "text-soc-dim",
                  )}
                />
              </button>
            );
          })}
        </nav>

        <p className="shrink-0 border-t border-soc-border-soft px-4 py-3 font-mono text-[9px] leading-4 text-soc-dim">
          Views stay inside /ops-command. No participant route or navigation is
          affected.
        </p>
      </aside>
    </div>
  );
}
