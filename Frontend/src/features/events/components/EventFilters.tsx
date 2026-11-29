import { ArrowDownUp, FilterX, Search, SlidersHorizontal } from "lucide-react";

import { Button } from "@/components/ui/Button";

export interface EventFilterState {
  search: string;
  eventType: string;
  severity: string;
  sourceIp: string;
  hostname: string;
  username: string;
  from: string;
  to: string;
  sort: "asc" | "desc";
}

export const DEFAULT_EVENT_FILTERS: EventFilterState = {
  search: "",
  eventType: "",
  severity: "",
  sourceIp: "",
  hostname: "",
  username: "",
  from: "",
  to: "",
  sort: "desc",
};

function FilterSelect({
  label,
  value,
  options,
  onChange,
}: {
  label: string;
  value: string;
  options: string[];
  onChange: (value: string) => void;
}) {
  return (
    <label className="block">
      <span className="mb-1 block text-[10px] font-semibold uppercase tracking-[0.16em] text-arena-dim">
        {label}
      </span>
      <select
        className="field-select"
        value={value}
        onChange={(event) => onChange(event.target.value)}
      >
        <option value="">All</option>
        {options.map((option) => (
          <option key={option} value={option}>
            {option}
          </option>
        ))}
      </select>
    </label>
  );
}

export function EventFilters({
  value,
  onChange,
  eventTypes,
  hostnames,
  usernames,
  severities,
  sourceIps,
  resultCount,
  totalCount,
}: {
  value: EventFilterState;
  onChange: (next: EventFilterState) => void;
  eventTypes: string[];
  hostnames: string[];
  usernames: string[];
  severities: string[];
  sourceIps: string[];
  resultCount: number;
  totalCount: number;
}) {
  const hasFilters =
    Boolean(value.search) ||
    Boolean(value.eventType) ||
    Boolean(value.severity) ||
    Boolean(value.sourceIp) ||
    Boolean(value.hostname) ||
    Boolean(value.username) ||
    Boolean(value.from) ||
    Boolean(value.to);

  function update<K extends keyof EventFilterState>(
    key: K,
    next: EventFilterState[K],
  ) {
    onChange({ ...value, [key]: next });
  }

  return (
    <div className="space-y-3 border-b border-arena-border-soft p-4">
      <div className="flex flex-wrap items-center gap-2">
        <div className="relative min-w-[220px] flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-arena-dim" />
          <input
            type="search"
            className="field pl-9"
            placeholder="Search hostname, user, IP, process, event type, command line…"
            value={value.search}
            onChange={(event) => update("search", event.target.value)}
            aria-label="Search events"
          />
        </div>
        <Button
          variant="secondary"
          onClick={() => update("sort", value.sort === "asc" ? "desc" : "asc")}
          icon={<ArrowDownUp className="h-3.5 w-3.5" />}
          title="Toggle timestamp sort order"
        >
          {value.sort === "asc" ? "Oldest first" : "Newest first"}
        </Button>
        <Button
          variant="ghost"
          onClick={() => onChange(DEFAULT_EVENT_FILTERS)}
          disabled={!hasFilters}
          icon={<FilterX className="h-3.5 w-3.5" />}
        >
          Reset
        </Button>
      </div>

      <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-7">
        <FilterSelect
          label="Event type"
          value={value.eventType}
          options={eventTypes}
          onChange={(next) => update("eventType", next)}
        />
        <FilterSelect
          label="Severity"
          value={value.severity}
          options={severities}
          onChange={(next) => update("severity", next)}
        />
        <FilterSelect
          label="Source IP"
          value={value.sourceIp}
          options={sourceIps}
          onChange={(next) => update("sourceIp", next)}
        />
        <FilterSelect
          label="Hostname"
          value={value.hostname}
          options={hostnames}
          onChange={(next) => update("hostname", next)}
        />
        <FilterSelect
          label="Username"
          value={value.username}
          options={usernames}
          onChange={(next) => update("username", next)}
        />
        <label className="block">
          <span className="mb-1 block text-[10px] font-semibold uppercase tracking-[0.16em] text-arena-dim">
            From
          </span>
          <input
            type="datetime-local"
            className="field"
            value={value.from}
            onChange={(event) => update("from", event.target.value)}
          />
        </label>
        <label className="block">
          <span className="mb-1 block text-[10px] font-semibold uppercase tracking-[0.16em] text-arena-dim">
            To
          </span>
          <input
            type="datetime-local"
            className="field"
            value={value.to}
            onChange={(event) => update("to", event.target.value)}
          />
        </label>
      </div>

      <div className="flex flex-wrap items-center gap-2 text-[11px] text-arena-dim">
        <SlidersHorizontal className="h-3.5 w-3.5" />
        <span>
          <span className="font-semibold text-arena-text">{resultCount}</span> of{" "}
          <span className="font-semibold text-arena-text">{totalCount}</span> events
          match the current filters.
        </span>
        {hasFilters ? (
          <span className="rounded-full border border-arena-accent/25 bg-arena-accent/10 px-2 py-0.5 text-arena-accent">
            Filters active
          </span>
        ) : null}
      </div>
    </div>
  );
}
