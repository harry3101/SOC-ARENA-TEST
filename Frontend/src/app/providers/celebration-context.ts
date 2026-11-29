import { createContext, useContext } from "react";

export interface CelebrationOptions {
  message?: string;
  points?: number;
}

export interface CelebrationContextValue {
  soundEnabled: boolean;
  setSoundEnabled: (enabled: boolean) => void;
  toggleSound: () => void;
  celebrate: (options?: CelebrationOptions) => void;
}

export const CelebrationContext =
  createContext<CelebrationContextValue | null>(null);

export function useCelebration(): CelebrationContextValue {
  const value = useContext(CelebrationContext);
  if (!value) {
    throw new Error("useCelebration must be used inside <CelebrationProvider>.");
  }
  return value;
}
