"use client";

import { useEffect, useRef } from "react";
import { SimulationEvent } from "@/lib/api";

const EVENT_COLORS: Record<string, string> = {
  simulation_start: "text-[#39ff14]",
  simulation_end: "text-[#ff5555]",
  step_start: "text-[#8892b0]/50",
  phase_change: "text-[#ffd700]",
  agent_observe: "text-[#00e5ff]",
  agent_plan: "text-[#00bcd4]",
  agent_act: "text-[#00e5ff]",
  gm_resolve: "text-[#bb86fc]",
  metrics_update: "text-[#00ff88]",
  agent_inject: "text-[#ff9800]",
  checkpoint: "text-[#ffd700]",
  error: "text-[#ff5555]",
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
    <div className="rounded-2xl border border-cyan-500/10 bg-[rgba(13,31,60,0.7)] backdrop-blur-xl flex flex-col h-full">
      <div className="px-4 py-3 border-b border-cyan-500/10">
        <h3 className="text-xs font-semibold text-cyan-400/80 uppercase tracking-[0.2em] font-mono">
          Live Feed
        </h3>
      </div>
      <div className="flex-1 overflow-y-auto p-4 space-y-1 text-xs font-mono max-h-[500px]">
        {events.length === 0 ? (
          <p className="text-[#8892b0]/50 text-center py-8">
            Waiting for events...
          </p>
        ) : (
          events.map((ev, i) => (
            <div key={i} className="flex gap-2 leading-relaxed">
              <span className="text-cyan-400/60 shrink-0 tabular-nums font-mono">
                {String(ev.step).padStart(3, "0")}
              </span>
              <span
                className={`shrink-0 w-28 ${EVENT_COLORS[ev.event_type] || "text-[#8892b0]"}`}
              >
                {ev.event_type}
              </span>
              <span className="text-cyan-100 truncate">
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
