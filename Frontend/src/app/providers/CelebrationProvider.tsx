import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";

import {
  CelebrationContext,
  type CelebrationContextValue,
  type CelebrationOptions,
} from "@/app/providers/celebration-context";
import { CelebrationCanvas } from "@/features/celebration/components/CelebrationCanvas";
import { playSuccessChime } from "@/features/celebration/services/celebrationSound";
import { formatNumber } from "@/lib/format";

const SOUND_STORAGE_KEY = "soc-arena.celebration-sound";
const TOAST_DURATION_MS = 3_200;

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
        message: options?.message ?? "Correct flag captured",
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
            className="celebration-toast flex items-center gap-3 rounded-xl border border-arena-green/35 bg-arena-panel/95 px-4 py-3 text-sm text-arena-text shadow-[0_18px_60px_-18px_rgba(74,222,128,0.45)] backdrop-blur-md"
          >
            <span className="text-xl" aria-hidden="true">
              🎉
            </span>
            <span>
              <span className="block font-semibold text-arena-green">
                {toast.message}
              </span>
              {toast.points && toast.points > 0 ? (
                <span className="block text-[11px] text-arena-muted">
                  +{formatNumber(toast.points)} points verified by the backend
                </span>
              ) : (
                <span className="block text-[11px] text-arena-muted">
                  Backend verification complete
                </span>
              )}
            </span>
          </div>
        ) : null}
      </div>
    </CelebrationContext.Provider>
  );
}
