import { Link } from "react-router-dom";
import { Compass } from "lucide-react";

import { EmptyState } from "@/components/ui/Feedback";

export function NotFoundPage() {
  return (
    <div className="panel">
      <EmptyState
        title="Route not found"
        description="The requested SOC Arena view does not exist. Return to the scenario overview."
        icon={<Compass className="h-5 w-5" />}
        action={
          <Link to="/" className="btn-primary">
            Back to overview
          </Link>
        }
      />
    </div>
  );
}
