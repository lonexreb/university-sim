"use client";

import { useEffect, useRef } from "react";
import { SimulationEvent } from "@/lib/api";

const EVENT_COLORS: Record<string, string> = {
  simulation_start: "text-green-400",
  simulation_end: "text-red-400",
  step_start: "text-zinc-500",
  phase_change: "text-yellow-400",
  agent_observe: "text-cyan-400",
  agent_plan: "text-sky-400",
  agent_act: "text-blue-400",
  gm_resolve: "text-purple-400",
  metrics_update: "text-emerald-400",
  agent_inject: "text-orange-400",
  checkpoint: "text-amber-400",
  error: "text-red-500",
};

function formatEvent(event: SimulationEvent): string {
  const data = event.data;

  switch (event.event_type) {
    case "simulation_start":
      return `Simulation started: ${data.university || "?"} (${data.num_agents} agents, ${data.num_steps} steps)`;
    case "simulation_end":
      return `Simulation ended at step ${data.final_step}${data.stopped ? " (stopped)" : ""}`;
    case "step_start":
      return `Step ${event.step} — ${data.phase}`;
    case "phase_change":
      return `Phase: ${data.from} -> ${data.to}`;
    case "agent_act":
      return `${data.action_count} agents acted`;
    case "gm_resolve": {
      const outcomes = (data.outcomes as Array<{
        agent_id: string;
        action: string;
        success: boolean;
        narrative: string;
      }>) || [];
      const success = outcomes.filter((o) => o.success).length;
      return `GM resolved ${outcomes.length} actions (${success} succeeded)`;
    }
    case "metrics_update":
      return `Metrics: coordination=${(data as Record<string, Record<string, number>>).coordination?.coordination_score ?? "?"}`;
    case "agent_inject":
      return `Injected: ${event.agent_name || event.agent_id}`;
    case "checkpoint":
      return `Checkpoint: Day ${data.day} complete`;
    default:
      return JSON.stringify(data).slice(0, 120);
  }
}

export default function LiveFeed({ events }: { events: SimulationEvent[] }) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [events.length]);

  return (
    <div className="rounded-xl border border-zinc-800 bg-zinc-900 flex flex-col h-full">
      <div className="px-4 py-3 border-b border-zinc-800">
        <h3 className="text-sm font-semibold text-zinc-300 uppercase tracking-wider">
          Live Feed
        </h3>
      </div>
      <div className="flex-1 overflow-y-auto p-4 space-y-1 text-xs font-mono max-h-[500px]">
        {events.length === 0 ? (
          <p className="text-zinc-600 text-center py-8">
            Waiting for events...
          </p>
        ) : (
          events.map((ev, i) => (
            <div key={i} className="flex gap-2 leading-relaxed">
              <span className="text-zinc-600 shrink-0 tabular-nums">
                {String(ev.step).padStart(3, "0")}
              </span>
              <span
                className={`shrink-0 w-28 ${EVENT_COLORS[ev.event_type] || "text-zinc-400"}`}
              >
                {ev.event_type}
              </span>
              <span className="text-zinc-300 truncate">
                {formatEvent(ev)}
              </span>
            </div>
          ))
        )}
        <div ref={bottomRef} />
      </div>
    </div>
  );
}
