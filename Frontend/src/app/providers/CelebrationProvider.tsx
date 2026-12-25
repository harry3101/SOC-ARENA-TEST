import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { ShieldCheck, Sparkles } from "lucide-react";

import {
  CelebrationContext,
  type CelebrationContextValue,
  type CelebrationOptions,
} from "@/app/providers/celebration-context";
import { CelebrationCanvas } from "@/features/celebration/components/CelebrationCanvas";
import { playSuccessChime } from "@/features/celebration/services/celebrationSound";
import { formatNumber } from "@/lib/format";

const SOUND_STORAGE_KEY = "soc-arena.celebration-sound";
const TOAST_DURATION_MS = 3_400;

interface CelebrationToast {
  id: number;
  message: string;
  points?: number;
}

function readSoundPreference(): boolean {
  if (typeof window === "undefined") return true;
  try {
    const stored = window.localStorage.getItem(SOUND_STORAGE_KEY);
    return stored === null ? true : stored === "true";
  } catch {
    return true;
  }
}

function persistSoundPreference(enabled: boolean): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(SOUND_STORAGE_KEY, String(enabled));
  } catch {
    // Preference still applies for the current session.
  }
}

export function CelebrationProvider({ children }: { children: ReactNode }) {
  const [soundEnabled, setSoundEnabledState] = useState(readSoundPreference);
  const [burst, setBurst] = useState(0);
  const [toast, setToast] = useState<CelebrationToast | null>(null);
  const toastTimerRef = useRef<number | null>(null);

  const setSoundEnabled = useCallback((enabled: boolean) => {
    persistSoundPreference(enabled);
    setSoundEnabledState(enabled);
  }, []);

  const toggleSound = useCallback(() => {
    setSoundEnabledState((current) => {
      const next = !current;
      persistSoundPreference(next);
      return next;
    });
  }, []);

  const celebrate = useCallback(
    (options?: CelebrationOptions) => {
      setBurst((current) => current + 1);
      if (soundEnabled) playSuccessChime();

      setToast({
        id: Date.now(),
        message: options?.message ?? "Flag Verified — Target Neutralized",
        points: options?.points,
      });

      if (toastTimerRef.current !== null) {
        window.clearTimeout(toastTimerRef.current);
      }
      toastTimerRef.current = window.setTimeout(() => {
        setToast(null);
        toastTimerRef.current = null;
      }, TOAST_DURATION_MS);
    },
    [soundEnabled],
  );

  useEffect(() => {
    return () => {
      if (toastTimerRef.current !== null) {
        window.clearTimeout(toastTimerRef.current);
      }
    };
  }, []);

  const value = useMemo<CelebrationContextValue>(
    () => ({
      soundEnabled,
      setSoundEnabled,
      toggleSound,
      celebrate,
    }),
    [celebrate, setSoundEnabled, soundEnabled, toggleSound],
  );

  return (
    <CelebrationContext.Provider value={value}>
      {children}
      <CelebrationCanvas burst={burst} />
      <div
        className="pointer-events-none fixed inset-x-0 top-20 z-[55] flex justify-center px-4"
        aria-live="polite"
        aria-atomic="true"
      >
        {toast ? (
          <div
            key={toast.id}
            role="status"
            className="celebration-toast relative overflow-hidden rounded-xl border border-soc-emerald/50 bg-[#061816]/95 px-5 py-3.5 text-sm text-white shadow-[0_0_55px_-10px_rgba(16,185,129,0.65)] backdrop-blur-xl"
          >
            {/* Tactical scanline sweep */}
            <div
              className="success-scan-sweep pointer-events-none absolute inset-y-0 left-0 w-1/2 bg-gradient-to-r from-transparent via-soc-emerald/25 to-transparent"
              aria-hidden="true"
            />
            <div
              className="pointer-events-none absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-soc-emerald to-transparent"
              aria-hidden="true"
            />

            <div className="relative flex items-center gap-3.5">
              {/* Pulsing verified shield */}
              <div className="relative grid h-10 w-10 shrink-0 place-items-center">
                <span
                  className="success-ring-burst absolute inset-0 rounded-full border border-soc-emerald/70"
                  aria-hidden="true"
                />
                <span className="relative grid h-10 w-10 place-items-center rounded-full border border-soc-emerald/60 bg-soc-emerald/20 text-soc-emerald shadow-[0_0_18px_rgba(16,185,129,0.5)]">
                  <ShieldCheck className="h-5 w-5" />
                </span>
              </div>

              <div className="min-w-0">
                <p className="flex items-center gap-1.5 font-mono text-[10px] font-bold uppercase tracking-[0.2em] text-soc-emerald">
                  <Sparkles className="h-3 w-3" />
                  Verification Confirmed
                </p>
                <p className="mt-0.5 font-semibold tracking-tight text-white">
                  {toast.message}
                </p>
                <p className="mt-0.5 font-mono text-[11px] text-soc-emerald/90">
                  {toast.points !== undefined && toast.points > 0
                    ? `+${formatNumber(toast.points)} PTS awarded by SOC Arena`
                    : toast.points !== undefined && toast.points < 0
                      ? `${formatNumber(toast.points)} PTS (late-attempt penalty applied)`
                      : "Objective completed & logged"}
                </p>
              </div>
            </div>
          </div>
        ) : null}
      </div>
    </CelebrationContext.Provider>
  );
}
