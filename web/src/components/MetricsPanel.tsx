"use client";

import { useMemo } from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from "recharts";
import { SimulationEvent } from "@/lib/api";

interface MetricSnapshot {
  step: number;
  coordination: number;
  research: number;
  network: number;
  prestige: number;
  accessibility: number;
  emergence: number;
}

export default function MetricsPanel({
  events,
}: {
  events: SimulationEvent[];
}) {
  const data = useMemo(() => {
    // Build emergence score lookup from checkpoint events
    const emergenceByStep = new Map<number, number>();
    for (const e of events) {
      if (e.event_type === "checkpoint" && e.data.emergence_score !== undefined) {
        emergenceByStep.set(e.step, e.data.emergence_score as number);
      }
    }

    let lastEmergence = 0;
    return events
      .filter((e) => e.event_type === "metrics_update")
      .map((e): MetricSnapshot => {
        const d = e.data as Record<string, Record<string, number>>;
        // Use checkpoint emergence score if available, otherwise carry forward
        if (emergenceByStep.has(e.step)) {
          lastEmergence = emergenceByStep.get(e.step)!;
        }
        return {
          step: e.step,
          coordination: d.coordination?.coordination_score ?? 0,
          research: d.research?.total_quality_score ?? 0,
          network: d.network?.total_connections ?? 0,
          prestige: d.prestige?.prestige_score ?? 0,
          accessibility: d.accessibility?.accessibility_score ?? 0,
          emergence: lastEmergence,
        };
      });
  }, [events]);

  const latest = data[data.length - 1];

  return (
    <div className="rounded-xl border border-zinc-800 bg-zinc-900 flex flex-col">
      <div className="px-4 py-3 border-b border-zinc-800">
        <h3 className="text-sm font-semibold text-zinc-300 uppercase tracking-wider">
          Metrics
        </h3>
      </div>

      {/* Summary cards */}
      {latest && (
        <div className="grid grid-cols-5 gap-px bg-zinc-800 border-b border-zinc-800">
          {(
            [
              ["Coord.", latest.coordination, "text-emerald-400"],
              ["Research", latest.research, "text-blue-400"],
              ["Network", latest.network, "text-purple-400"],
              ["Emergence", latest.emergence, "text-rose-400"],
              ["Access.", latest.accessibility, "text-cyan-400"],
            ] as const
          ).map(([label, val, color]) => (
            <div key={label} className="bg-zinc-900 px-3 py-2 text-center">
              <div className={`text-lg font-bold ${color}`}>
                {typeof val === "number" ? val.toFixed(1) : val}
              </div>
              <div className="text-xs text-zinc-500">{label}</div>
            </div>
          ))}
        </div>
      )}

      {/* Chart */}
      <div className="p-4 h-64">
        {data.length < 2 ? (
          <div className="flex items-center justify-center h-full text-zinc-600 text-sm">
            Waiting for metrics data...
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data}>
              <CartesianGrid strokeDasharray="3 3" stroke="#27272a" />
              <XAxis
                dataKey="step"
                stroke="#52525b"
                tick={{ fontSize: 10 }}
              />
              <YAxis stroke="#52525b" tick={{ fontSize: 10 }} />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#18181b",
                  border: "1px solid #3f3f46",
                  borderRadius: "8px",
                  fontSize: 12,
                }}
              />
              <Line
                type="monotone"
                dataKey="coordination"
                stroke="#34d399"
                strokeWidth={2}
                dot={false}
              />
              <Line
                type="monotone"
                dataKey="research"
                stroke="#60a5fa"
                strokeWidth={2}
                dot={false}
              />
              <Line
                type="monotone"
                dataKey="network"
                stroke="#a78bfa"
                strokeWidth={2}
                dot={false}
              />
              <Line
                type="monotone"
                dataKey="emergence"
                stroke="#fb7185"
                strokeWidth={2}
                dot={false}
                strokeDasharray="4 2"
              />
            </LineChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  );
}
