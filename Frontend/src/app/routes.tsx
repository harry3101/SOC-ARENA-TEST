import { lazy, Suspense } from "react";
import {
  createBrowserRouter,
  Navigate,
  RouterProvider,
} from "react-router-dom";

import { OpsGate } from "@/app/OpsGate";
import { ParticipantLayout } from "@/components/layout/ParticipantLayout";
import { NotFoundPage } from "@/pages/NotFoundPage";

const ArenaPage = lazy(() =>
  import("@/pages/ArenaPage").then((module) => ({
    default: module.ArenaPage,
  })),
);
const OpsCommandPage = lazy(() =>
  import("@/pages/OpsCommandPage").then((module) => ({
    default: module.OpsCommandPage,
  })),
);

function OpsFallback() {
  return (
    <div className="grid min-h-screen place-items-center bg-soc-bg">
      <div className="flex flex-col items-center gap-3 font-mono text-[11px] uppercase tracking-[0.2em] text-soc-dim">
        <span className="h-6 w-6 animate-spin rounded-full border-2 border-soc-border border-t-soc-cyan" />
        Loading ops command…
      </div>
    </div>
  );
}

/** Port 3001 is the ops console; 3000 (and anything else) is the arena. */
function RootRedirect() {
  const port =
    typeof window !== "undefined" ? window.location.port : "";
  if (port === "3001") {
    return <Navigate to="/ops-command" replace />;
  }
  return <Navigate to="/arena" replace />;
}

const router = createBrowserRouter([
  // Port 3001 must hit ops before any participant auth gate.
  { index: true, element: <RootRedirect /> },
  {
    element: <ParticipantLayout />,
    children: [
      { path: "arena", element: <ArenaPage /> },
      { path: "dashboard", element: <Navigate to="/arena" replace /> },
      { path: "events", element: <Navigate to="/arena" replace /> },
      { path: "investigation", element: <Navigate to="/arena" replace /> },
    ],
  },
  {
    path: "ops-command",
    element: (
      <OpsGate>
        <Suspense fallback={<OpsFallback />}>
          <OpsCommandPage />
        </Suspense>
      </OpsGate>
    ),
  },
  {
    path: "support",
    element: <Navigate to="/ops-command" replace />,
  },
  {
    path: "*",
    element: (
      <div className="grid min-h-screen place-items-center p-4">
        <NotFoundPage />
      </div>
    ),
  },
]);

export function AppRoutes() {
  return <RouterProvider router={router} />;
}
