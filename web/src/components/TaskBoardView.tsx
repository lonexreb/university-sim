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
  open: { label: "Open", color: "text-[#00e5ff]", bg: "bg-[#00e5ff]/10 border-[#00e5ff]/20 shadow-[0_0_8px_rgba(0,229,255,0.05)]" },
  claimed: { label: "Claimed", color: "text-[#ffd700]", bg: "bg-[#ffd700]/10 border-[#ffd700]/20 shadow-[0_0_8px_rgba(255,215,0,0.05)]" },
  in_progress: { label: "In Progress", color: "text-[#bb86fc]", bg: "bg-[#bb86fc]/10 border-[#bb86fc]/20 shadow-[0_0_8px_rgba(187,134,252,0.05)]" },
  completed: { label: "Completed", color: "text-[#00ff88]", bg: "bg-[#00ff88]/10 border-[#00ff88]/20 shadow-[0_0_8px_rgba(0,255,136,0.05)]" },
  failed: { label: "Failed", color: "text-[#ff5555]", bg: "bg-[#ff5555]/10 border-[#ff5555]/20 shadow-[0_0_8px_rgba(255,85,85,0.05)]" },
  blocked: { label: "Blocked", color: "text-[#8892b0]/60", bg: "bg-[#8892b0]/5 border-[#8892b0]/15 shadow-[0_0_8px_rgba(136,146,176,0.03)]" },
};

function KanbanColumn({ status, count }: { status: string; count: number }) {
  const config = STATUS_CONFIG[status] || {
    label: status,
    color: "text-[#8892b0]",
    bg: "bg-[#8892b0]/5 border-[#8892b0]/15",
  };

  return (
    <div className={`rounded-lg border ${config.bg} p-3 flex flex-col items-center`}>
      <div className={`text-2xl font-bold ${config.color}`}>{count}</div>
      <div className="text-[10px] text-[#8892b0]/70 uppercase tracking-wider mt-0.5">
        {config.label}
      </div>
    </div>
  );
}

export default function TaskBoardView({ events }: { events: SimulationEvent[] }) {
  const stats = useMemo(() => extractStats(events), [events]);

  const statuses = ["open", "claimed", "in_progress", "completed", "failed", "blocked"];

  return (
    <div className="rounded-2xl border border-cyan-500/10 bg-[rgba(13,31,60,0.7)] backdrop-blur-xl flex flex-col">
      <div className="px-4 py-3 border-b border-cyan-500/10 flex items-center justify-between">
        <h3 className="text-xs font-semibold text-cyan-400/80 uppercase tracking-[0.2em] font-mono">
          Task Board
        </h3>
        {stats && (
          <span className="text-[10px] text-[#8892b0]/70">
            {stats.total_tasks} tasks &middot; {(stats.completion_rate * 100).toFixed(0)}% done
          </span>
        )}
      </div>

      {!stats || stats.total_tasks === 0 ? (
        <div className="flex items-center justify-center h-36 text-[#8892b0]/50 text-sm">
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
          <div className="grid grid-cols-4 gap-3 pt-2 border-t border-cyan-500/10">
            {[
              ["Creators", stats.unique_creators],
              ["Assignees", stats.unique_assignees],
              ["Avg Time", stats.avg_completion_time.toFixed(1) + "s"],
              ["Events", stats.total_events],
            ].map(([label, val]) => (
              <div key={label as string} className="text-center">
                <div className="text-sm font-medium text-cyan-100">{val}</div>
                <div className="text-[10px] text-[#8892b0]/50">{label}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
