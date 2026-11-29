import { useId, useState, type FormEvent } from "react";
import {
  ArrowRight,
  Eye,
  EyeOff,
  Fingerprint,
  KeyRound,
  LockKeyhole,
  Radio,
  ShieldCheck,
  Siren,
  Trophy,
  Users,
} from "lucide-react";

import { useAuth } from "@/app/providers/auth-context";
import { readStoredParticipantId } from "@/features/auth/services/authService";
import { PARTICIPANT_ACCESS_KEY } from "@/lib/config";

function BrandMark() {
  return (
    <div className="flex items-center gap-3">
      <span className="relative grid h-11 w-11 place-items-center rounded-xl border border-arena-accent/30 bg-arena-accent/10 text-arena-accent">
        <ShieldCheck className="h-5 w-5" />
        <span className="absolute -right-0.5 -top-0.5 h-2 w-2 rounded-full bg-arena-accent shadow-[0_0_10px_2px_rgba(45,212,191,0.55)]" />
      </span>
      <div className="leading-tight">
        <p className="text-sm font-semibold tracking-[0.16em] text-arena-text">
          SOC ARENA
        </p>
        <p className="text-[10px] font-medium uppercase tracking-[0.22em] text-arena-dim">
          Participant access
        </p>
      </div>
    </div>
  );
}

export function LoginScreen() {
  const { login } = useAuth();
  const formId = useId();
  const [teamName, setTeamName] = useState("");
  const [participantId, setParticipantId] = useState(
    () => readStoredParticipantId() ?? "",
  );
  const [accessKey, setAccessKey] = useState("");
  const [showKey, setShowKey] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);

    const result = login({ teamName, participantId, accessKey });
    if (!result.ok) {
      setError(result.error);
    }
  }

  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden px-4 py-10 sm:px-6">
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(800px_420px_at_12%_0%,rgba(45,212,191,0.12),transparent_65%),radial-gradient(700px_380px_at_100%_10%,rgba(96,165,250,0.10),transparent_60%)]" />

      <div className="relative grid w-full max-w-5xl gap-5 lg:grid-cols-[1.08fr_0.92fr]">
        <section className="panel hidden flex-col justify-between overflow-hidden p-8 lg:flex">
          <div>
            <BrandMark />
            <p className="mt-10 text-[10px] font-semibold uppercase tracking-[0.24em] text-arena-accent">
              Live incident response
            </p>
            <h1 className="mt-2 text-3xl font-semibold leading-tight tracking-tight text-arena-text">
              Enter the arena.
              <br />
              Defend the network.
            </h1>
            <p className="mt-3 max-w-md text-sm leading-6 text-arena-muted">
              Work the active attack, follow the threat storyline, and submit
              backend-verified flags while the event is live.
            </p>
          </div>

          <div className="mt-8 grid gap-2.5 sm:grid-cols-2">
            {[
              { icon: <Radio className="h-4 w-4" />, label: "Live telemetry" },
              { icon: <Siren className="h-4 w-4" />, label: "Attacker progression" },
              { icon: <Trophy className="h-4 w-4" />, label: "Verified scoring" },
              { icon: <Users className="h-4 w-4" />, label: "Team mission control" },
            ].map((item) => (
              <div
                key={item.label}
                className="flex items-center gap-2.5 rounded-lg border border-arena-border-soft bg-arena-bg/45 px-3 py-2.5 text-xs text-arena-muted"
              >
                <span className="text-arena-accent">{item.icon}</span>
                {item.label}
              </div>
            ))}
          </div>

          <p className="mt-8 flex items-start gap-2 border-t border-arena-border-soft pt-4 text-[10px] leading-5 text-arena-dim">
            <LockKeyhole className="mt-0.5 h-3.5 w-3.5 shrink-0 text-arena-accent" />
            The session gate is stored locally in this browser. Scoring, flags, and
            participant data remain authoritative on the SOC Arena API.
          </p>
        </section>

        <section className="panel p-5 sm:p-7">
          <div className="lg:hidden">
            <BrandMark />
          </div>

          <div className="mt-6 lg:mt-0">
            <p className="text-[10px] font-semibold uppercase tracking-[0.22em] text-arena-accent">
              Participant login
            </p>
            <h2 className="mt-1.5 text-2xl font-semibold tracking-tight text-arena-text">
              Join the mission
            </h2>
            <p className="mt-1.5 text-xs leading-5 text-arena-muted">
              Use the team name, participant ID, and access key issued for this
              event. Your session stays active for 12 hours.
            </p>
          </div>

          <form className="mt-6 space-y-4" onSubmit={handleSubmit} noValidate>
            <div>
              <label
                htmlFor={`${formId}-team`}
                className="mb-1.5 flex items-center gap-1.5 text-[11px] font-medium text-arena-muted"
              >
                <Users className="h-3.5 w-3.5 text-arena-accent" />
                Team name
              </label>
              <input
                id={`${formId}-team`}
                name="teamName"
                className="field"
                value={teamName}
                onChange={(event) => setTeamName(event.target.value)}
                placeholder="Blue Team Alpha"
                autoComplete="organization"
                maxLength={60}
                required
              />
            </div>

            <div>
              <label
                htmlFor={`${formId}-participant`}
                className="mb-1.5 flex items-center gap-1.5 text-[11px] font-medium text-arena-muted"
              >
                <Fingerprint className="h-3.5 w-3.5 text-arena-accent" />
                Participant ID
              </label>
              <input
                id={`${formId}-participant`}
                name="participantId"
                className="field font-mono"
                value={participantId}
                onChange={(event) => setParticipantId(event.target.value)}
                placeholder="analyst-01"
                autoComplete="username"
                autoCapitalize="none"
                spellCheck={false}
                required
              />
              <p className="mt-1.5 text-[10px] leading-4 text-arena-dim">
                Use the ID registered by the event administrator. Lowercase letters,
                numbers, dashes, and underscores only.
              </p>
            </div>

            <div>
              <label
                htmlFor={`${formId}-access-key`}
                className="mb-1.5 flex items-center gap-1.5 text-[11px] font-medium text-arena-muted"
              >
                <KeyRound className="h-3.5 w-3.5 text-arena-accent" />
                Access key
              </label>
              <div className="relative">
                <input
                  id={`${formId}-access-key`}
                  name="accessKey"
                  className="field pr-11"
                  type={showKey ? "text" : "password"}
                  value={accessKey}
                  onChange={(event) => setAccessKey(event.target.value)}
                  placeholder="Shared event access key"
                  autoComplete="current-password"
                  required
                />
                <button
                  type="button"
                  onClick={() => setShowKey((current) => !current)}
                  className="absolute inset-y-0 right-0 grid w-10 place-items-center rounded-r-lg text-arena-dim transition-colors hover:text-arena-text focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-arena-accent/40"
                  aria-label={showKey ? "Hide access key" : "Show access key"}
                >
                  {showKey ? (
                    <EyeOff className="h-4 w-4" />
                  ) : (
                    <Eye className="h-4 w-4" />
                  )}
                </button>
              </div>
            </div>

            {error ? (
              <p
                role="alert"
                className="rounded-lg border border-arena-red/30 bg-arena-red/10 px-3 py-2.5 text-xs leading-5 text-arena-red"
              >
                {error}
              </p>
            ) : null}

            <button type="submit" className="btn-primary w-full">
              Enter arena
              <ArrowRight className="h-4 w-4" />
            </button>

            <p className="rounded-lg border border-arena-border-soft bg-arena-bg/40 px-3 py-2.5 text-[10px] leading-5 text-arena-dim">
              {PARTICIPANT_ACCESS_KEY
                ? "The access key is checked against the configured event key. This is a client-side gate, not backend authentication."
                : "Local event mode: any non-empty access key is accepted. Set VITE_PARTICIPANT_ACCESS_KEY to require a shared event key."}
            </p>
          </form>
        </section>
      </div>
    </div>
  );
}
