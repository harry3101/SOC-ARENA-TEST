import { Component, type ErrorInfo, type ReactNode } from "react";

import { ErrorState } from "@/components/ui/Feedback";

interface ErrorBoundaryProps {
  children: ReactNode;
}

interface ErrorBoundaryState {
  error: Error | null;
}

/**
 * Catches render-time failures so a single broken feature cannot blank the whole
 * console. Data-fetch failures are handled per-feature; this is the last resort.
 */
export class ErrorBoundary extends Component<
  ErrorBoundaryProps,
  ErrorBoundaryState
> {
  state: ErrorBoundaryState = { error: null };

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { error };
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    console.error("Unhandled UI error", error, info.componentStack);
  }

  reset = (): void => {
    this.setState({ error: null });
  };

  render(): ReactNode {
    const { error } = this.state;
    if (!error) return this.props.children;

    return (
      <div className="p-6">
        <div className="panel">
          <ErrorState
            title="The console hit an unexpected error"
            message={
              error.message ||
              "An unexpected rendering error occurred. Reload or retry the view."
            }
            onRetry={this.reset}
            retryLabel="Try again"
          />
        </div>
      </div>
    );
  }
}
