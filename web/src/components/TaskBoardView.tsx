"use client";

import { useMemo } from "react";
import { SimulationEvent } from "@/lib/api";

interface TaskBoardStats {
  total_tasks: number;
  by_status: Record<string, number>;
  avg_completion_time: number;
  unique_creators: number;
  unique_assignees: number;
  completion_rate: number;
  total_events: number;
}

function extractStats(events: SimulationEvent[]): TaskBoardStats | null {
  for (let i = events.length - 1; i >= 0; i--) {
    const ev = events[i];
    if (
      (ev.event_type === "checkpoint" || ev.event_type === "simulation_end") &&
      ev.data.task_board_stats
    ) {
      return ev.data.task_board_stats as unknown as TaskBoardStats;
    }
  }
  return null;
}

const STATUS_CONFIG: Record<string, { label: string; color: string; bg: string }> = {
  open: { label: "Open", color: "text-blue-400", bg: "bg-blue-900/30 border-blue-800/50" },
  claimed: { label: "Claimed", color: "text-amber-400", bg: "bg-amber-900/30 border-amber-800/50" },
  in_progress: { label: "In Progress", color: "text-purple-400", bg: "bg-purple-900/30 border-purple-800/50" },
  completed: { label: "Completed", color: "text-emerald-400", bg: "bg-emerald-900/30 border-emerald-800/50" },
  failed: { label: "Failed", color: "text-red-400", bg: "bg-red-900/30 border-red-800/50" },
  blocked: { label: "Blocked", color: "text-zinc-500", bg: "bg-zinc-800/50 border-zinc-700/50" },
};

function KanbanColumn({ status, count }: { status: string; count: number }) {
  const config = STATUS_CONFIG[status] || {
    label: status,
    color: "text-zinc-400",
    bg: "bg-zinc-800/50 border-zinc-700/50",
  };

  return (
    <div className={`rounded-lg border ${config.bg} p-3 flex flex-col items-center`}>
      <div className={`text-2xl font-bold ${config.color}`}>{count}</div>
      <div className="text-[10px] text-zinc-500 uppercase tracking-wider mt-0.5">
        {config.label}
      </div>
    </div>
  );
}

export default function TaskBoardView({ events }: { events: SimulationEvent[] }) {
  const stats = useMemo(() => extractStats(events), [events]);

  const statuses = ["open", "claimed", "in_progress", "completed", "failed", "blocked"];

  return (
    <div className="rounded-xl border border-zinc-800 bg-zinc-900 flex flex-col">
      <div className="px-4 py-3 border-b border-zinc-800 flex items-center justify-between">
        <h3 className="text-sm font-semibold text-zinc-300 uppercase tracking-wider">
          Task Board
        </h3>
        {stats && (
          <span className="text-[10px] text-zinc-500">
            {stats.total_tasks} tasks &middot; {(stats.completion_rate * 100).toFixed(0)}% done
          </span>
        )}
      </div>

      {!stats || stats.total_tasks === 0 ? (
        <div className="flex items-center justify-center h-36 text-zinc-600 text-sm">
          No shared tasks yet...
        </div>
      ) : (
        <div className="p-4 space-y-4">
          {/* Kanban columns */}
          <div className="grid grid-cols-3 sm:grid-cols-6 gap-2">
            {statuses.map((s) => (
              <KanbanColumn key={s} status={s} count={stats.by_status[s] ?? 0} />
            ))}
          </div>

          {/* Summary stats */}
          <div className="grid grid-cols-4 gap-3 pt-2 border-t border-zinc-800">
            {[
              ["Creators", stats.unique_creators],
              ["Assignees", stats.unique_assignees],
              ["Avg Time", stats.avg_completion_time.toFixed(1) + "s"],
              ["Events", stats.total_events],
            ].map(([label, val]) => (
              <div key={label as string} className="text-center">
                <div className="text-sm font-medium text-zinc-200">{val}</div>
                <div className="text-[10px] text-zinc-600">{label}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
