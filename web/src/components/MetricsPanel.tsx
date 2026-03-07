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
    <div className="rounded-2xl border border-cyan-500/10 bg-[rgba(13,31,60,0.7)] backdrop-blur-xl flex flex-col">
      <div className="px-4 py-3 border-b border-cyan-500/10">
        <h3 className="text-xs font-semibold text-cyan-400/80 uppercase tracking-[0.2em] font-mono">
          Metrics
        </h3>
      </div>

      {/* Summary cards */}
      {latest && (
        <div className="grid grid-cols-5 gap-px bg-cyan-500/5 border-b border-cyan-500/10">
          {(
            [
              ["Coord.", latest.coordination, "text-[#00ff88]"],
              ["Research", latest.research, "text-[#00e5ff]"],
              ["Network", latest.network, "text-[#bb86fc]"],
              ["Emergence", latest.emergence, "text-[#ff6b9d]"],
              ["Access.", latest.accessibility, "text-cyan-400"],
            ] as const
          ).map(([label, val, color]) => (
            <div key={label} className="bg-[rgba(13,31,60,0.7)] px-3 py-2 text-center">
              <div className={`text-lg font-bold ${color}`}>
                {typeof val === "number" ? val.toFixed(1) : val}
              </div>
              <div className="text-xs text-[#8892b0]/70">{label}</div>
            </div>
          ))}
        </div>
      )}

      {/* Chart */}
      <div className="p-4 h-64">
        {data.length < 2 ? (
          <div className="flex items-center justify-center h-full text-[#8892b0]/50 text-sm">
            Waiting for metrics data...
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(0,229,255,0.08)" />
              <XAxis
                dataKey="step"
                stroke="#8892b0"
                tick={{ fontSize: 10 }}
              />
              <YAxis stroke="#8892b0" tick={{ fontSize: 10 }} />
              <Tooltip
                contentStyle={{
                  backgroundColor: "rgba(13,31,60,0.9)",
                  border: "1px solid rgba(0,229,255,0.2)",
                  borderRadius: "8px",
                  fontSize: 12,
                  backdropFilter: "blur(12px)",
                }}
              />
              <Line
                type="monotone"
                dataKey="coordination"
                stroke="#00ff88"
                strokeWidth={2}
                dot={false}
              />
              <Line
                type="monotone"
                dataKey="research"
                stroke="#00e5ff"
                strokeWidth={2}
                dot={false}
              />
              <Line
                type="monotone"
                dataKey="network"
                stroke="#bb86fc"
                strokeWidth={2}
                dot={false}
              />
              <Line
                type="monotone"
                dataKey="emergence"
                stroke="#ff6b9d"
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
