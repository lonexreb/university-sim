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
    <div className="rounded-2xl border border-cyan-500/10 bg-[rgba(13,31,60,0.7)] backdrop-blur-xl p-5 space-y-4">
      <h3 className="text-xs font-semibold text-cyan-400/80 uppercase tracking-[0.2em] font-mono">
        New Simulation
      </h3>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div>
          <label className="block text-xs text-[#8892b0]/70 mb-1">
            University
          </label>
          <select
            value={config.university_type}
            onChange={(e) =>
              setConfig({ ...config, university_type: e.target.value })
            }
            className="w-full rounded-lg border border-cyan-500/15 bg-[rgba(13,31,60,0.5)] px-3 py-2 text-sm text-white focus:border-cyan-500 focus:shadow-[0_0_10px_rgba(0,229,255,0.15)] focus:outline-none"
          >
            {UNIVERSITY_TYPES.map((u) => (
              <option key={u.value} value={u.value}>
                {u.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs text-[#8892b0]/70 mb-1">Provider</label>
          <select
            value={config.provider}
            onChange={(e) =>
              setConfig({ ...config, provider: e.target.value })
            }
            className="w-full rounded-lg border border-cyan-500/15 bg-[rgba(13,31,60,0.5)] px-3 py-2 text-sm text-white focus:border-cyan-500 focus:shadow-[0_0_10px_rgba(0,229,255,0.15)] focus:outline-none"
          >
            {PROVIDERS.map((p) => (
              <option key={p.value} value={p.value}>
                {p.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs text-[#8892b0]/70 mb-1">Steps</label>
          <input
            type="number"
            min={1}
            max={216}
            value={config.num_steps}
            onChange={(e) =>
              setConfig({ ...config, num_steps: Number(e.target.value) })
            }
            className="w-full rounded-lg border border-cyan-500/15 bg-[rgba(13,31,60,0.5)] px-3 py-2 text-sm text-white focus:border-cyan-500 focus:shadow-[0_0_10px_rgba(0,229,255,0.15)] focus:outline-none"
          />
        </div>
      </div>

      <button
        onClick={handleStart}
        disabled={loading}
        className="w-full rounded-lg bg-gradient-to-r from-cyan-500 to-teal-500 px-4 py-2.5 text-sm font-medium text-white transition hover:shadow-[0_0_20px_rgba(0,229,255,0.3)] disabled:opacity-50 disabled:cursor-not-allowed"
      >
        {loading ? "Starting..." : "Start Simulation"}
      </button>
    </div>
  );
}
