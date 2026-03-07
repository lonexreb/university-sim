"use client";

import { Agent } from "@/lib/api";

const STATUS_COLORS: Record<string, string> = {
  registered: "border-[#8892b0]/40 text-[#8892b0]",
  queued: "border-[#ffd700]/50 text-[#ffd700]",
  injected: "border-[#00e5ff]/50 text-[#00e5ff]",
  active: "border-[#00ff88]/50 text-[#00ff88]",
  completed: "border-[#bb86fc]/50 text-[#bb86fc]",
};

export default function AgentCard({ agent }: { agent: Agent }) {
  const statusClass = STATUS_COLORS[agent.status] || STATUS_COLORS.registered;

  return (
    <div className="rounded-2xl border border-cyan-500/10 bg-[rgba(13,31,60,0.7)] backdrop-blur-xl p-5 space-y-3 hover:border-cyan-500/30 hover:shadow-[0_0_15px_rgba(0,229,255,0.08)] transition">
      <div className="flex items-start justify-between">
        <div>
          <h3 className="font-semibold text-white">{agent.name}</h3>
          <p className="text-xs text-[#8892b0]/70">
            {agent.application_type} &middot;{" "}
            {agent.department || "Undeclared"}
          </p>
        </div>
        <span
          className={`inline-block rounded-full border px-2.5 py-0.5 text-xs font-medium ${statusClass}`}
        >
          {agent.status}
        </span>
      </div>

      <p className="text-sm text-[#8892b0] line-clamp-3">{agent.persona}</p>

      {agent.goals.length > 0 && (
        <div className="space-y-1">
          <p className="text-xs font-medium text-[#8892b0]/70 uppercase tracking-wider">
            Goals
          </p>
          <ul className="text-xs text-[#8892b0] space-y-0.5">
            {agent.goals.slice(0, 3).map((g, i) => (
              <li key={i} className="truncate">
                &bull; {g}
              </li>
            ))}
          </ul>
        </div>
      )}

      {agent.traits.length > 0 && (
        <div className="flex flex-wrap gap-1">
          {agent.traits.map((t) => (
            <span
              key={t}
              className="rounded-full bg-[rgba(13,31,60,0.5)] border border-cyan-500/15 px-2 py-0.5 text-xs text-cyan-300/80"
            >
              {t}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}
