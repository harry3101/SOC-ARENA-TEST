import type { ReactNode } from "react";

import { FinishPage } from "@/features/auth/components/FinishPage";

/**
 * Static post-event lock: unconditionally displays the Hackathon Ended page
 * so no participant can access the login screen or arena.
 */
export function AuthGate(_props: { children: ReactNode }) {
  return <FinishPage />;
}
