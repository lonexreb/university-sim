"use client";

import { useState } from "react";
import { simulationsApi, SimulationCreate } from "@/lib/api";

const UNIVERSITY_TYPES = [
  { value: "tech_school", label: "Tech School (Research)" },
  { value: "business_school", label: "Business School (Networking)" },
  { value: "legacy_school", label: "Legacy School (Prestige)" },
  { value: "commonwealth", label: "Commonwealth (Accessibility)" },
];

const PROVIDERS = [
  { value: "qwen", label: "Qwen" },
  { value: "kimi", label: "Kimi" },
  { value: "gemini", label: "Gemini" },
  { value: "claude", label: "Claude" },
];

export default function SimulationControls({
  onStarted,
}: {
  onStarted?: (id: string) => void;
}) {
  const [config, setConfig] = useState<SimulationCreate>({
    university_type: "tech_school",
    provider: "qwen",
    num_steps: 36,
    inject_agent_ids: [],
  });
  const [loading, setLoading] = useState(false);

  const handleStart = async () => {
    setLoading(true);
    try {
      const run = await simulationsApi.create(config);
      onStarted?.(run.id);
    } catch (err) {
      console.error("Failed to start simulation:", err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-5 space-y-4">
      <h3 className="text-sm font-semibold text-zinc-300 uppercase tracking-wider">
        New Simulation
      </h3>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div>
          <label className="block text-xs text-zinc-500 mb-1">
            University
          </label>
          <select
            value={config.university_type}
            onChange={(e) =>
              setConfig({ ...config, university_type: e.target.value })
            }
            className="w-full rounded-lg border border-zinc-700 bg-zinc-800 px-3 py-2 text-sm text-white focus:border-blue-500 focus:outline-none"
          >
            {UNIVERSITY_TYPES.map((u) => (
              <option key={u.value} value={u.value}>
                {u.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs text-zinc-500 mb-1">Provider</label>
          <select
            value={config.provider}
            onChange={(e) =>
              setConfig({ ...config, provider: e.target.value })
            }
            className="w-full rounded-lg border border-zinc-700 bg-zinc-800 px-3 py-2 text-sm text-white focus:border-blue-500 focus:outline-none"
          >
            {PROVIDERS.map((p) => (
              <option key={p.value} value={p.value}>
                {p.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs text-zinc-500 mb-1">Steps</label>
          <input
            type="number"
            min={1}
            max={216}
            value={config.num_steps}
            onChange={(e) =>
              setConfig({ ...config, num_steps: Number(e.target.value) })
            }
            className="w-full rounded-lg border border-zinc-700 bg-zinc-800 px-3 py-2 text-sm text-white focus:border-blue-500 focus:outline-none"
          />
        </div>
      </div>

      <button
        onClick={handleStart}
        disabled={loading}
        className="w-full rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-medium text-white transition hover:bg-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
      >
        {loading ? "Starting..." : "Start Simulation"}
      </button>
    </div>
  );
}
