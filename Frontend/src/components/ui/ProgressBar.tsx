import { cn } from "@/lib/cn";

const tones = {
  accent: "bg-arena-accent",
  success: "bg-arena-green",
  warning: "bg-arena-amber",
  danger: "bg-arena-red",
  blue: "bg-arena-blue",
} as const;

export function ProgressBar({
  value,
  tone = "accent",
  className,
  label,
}: {
  value: number;
  tone?: keyof typeof tones;
  className?: string;
  label?: string;
}) {
  const bounded = Math.max(0, Math.min(100, value));
  return (
    <div
      className={cn("h-1.5 w-full overflow-hidden rounded-full bg-arena-border-soft", className)}
      role="progressbar"
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={Math.round(bounded)}
      aria-label={label}
    >
      <div
        className={cn("h-full rounded-full transition-[width] duration-500", tones[tone])}
        style={{ width: `${bounded}%` }}
      />
    </div>
  );
}
