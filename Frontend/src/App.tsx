import { ErrorBoundary } from "@/app/ErrorBoundary";
import { OpsStateProvider } from "@/app/providers/OpsStateProvider";
import { AppRoutes } from "@/app/routes";

export default function App() {
  return (
    <ErrorBoundary>
      <OpsStateProvider>
        <AppRoutes />
      </OpsStateProvider>
    </ErrorBoundary>
  );
}
