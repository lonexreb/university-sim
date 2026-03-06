"use client";

import { Agent } from "@/lib/api";

const STATUS_COLORS: Record<string, string> = {
  registered: "border-zinc-600 text-zinc-300",
  queued: "border-yellow-600 text-yellow-300",
  injected: "border-blue-600 text-blue-300",
  active: "border-green-600 text-green-300",
  completed: "border-purple-600 text-purple-300",
};

export default function AgentCard({ agent }: { agent: Agent }) {
  const statusClass = STATUS_COLORS[agent.status] || STATUS_COLORS.registered;

  return (
    <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-5 space-y-3 hover:border-zinc-600 transition">
      <div className="flex items-start justify-between">
        <div>
          <h3 className="font-semibold text-white">{agent.name}</h3>
          <p className="text-xs text-zinc-500">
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

      <p className="text-sm text-zinc-400 line-clamp-3">{agent.persona}</p>

      {agent.goals.length > 0 && (
        <div className="space-y-1">
          <p className="text-xs font-medium text-zinc-500 uppercase tracking-wider">
            Goals
          </p>
          <ul className="text-xs text-zinc-400 space-y-0.5">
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
              className="rounded-full bg-zinc-800 border border-zinc-700 px-2 py-0.5 text-xs text-zinc-400"
            >
              {t}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}
