import { useEffect, useRef, useState } from "react";

const URGENT_WINDOW_SECONDS = 120;
const PULSE_INTERVAL_SECONDS = 20;

/**
 * Non-intrusive full-screen tint that pulses once every 20 seconds during the
 * final two minutes of a running phase. The overlay is pointer-events-none and
 * sits above the console so it never blocks answering or navigation.
 */
export function UrgencyPulseOverlay({
  remainingSeconds,
  active,
}: {
  remainingSeconds: number;
  active: boolean;
}) {
  const [pulseKey, setPulseKey] = useState(0);
  const lastFiredRef = useRef<number | null>(null);

  useEffect(() => {
    const inWindow =
      active &&
      remainingSeconds > 0 &&
      remainingSeconds <= URGENT_WINDOW_SECONDS;

    if (!inWindow) {
      // Reset when leaving the window (or when the phase is no longer running)
      // so re-entry fires the first threshold again.
      lastFiredRef.current = null;
      return;
    }

    const threshold = Math.floor(remainingSeconds / PULSE_INTERVAL_SECONDS) * PULSE_INTERVAL_SECONDS;
    if (threshold === remainingSeconds && lastFiredRef.current !== threshold) {
      lastFiredRef.current = threshold;
      setPulseKey((current) => current + 1);
    }
  }, [active, remainingSeconds]);

  if (pulseKey === 0) return null;

  return (
    <div
      key={pulseKey}
      aria-hidden="true"
      className="urgency-pulse pointer-events-none fixed inset-0 z-[100]"
    />
  );
}
