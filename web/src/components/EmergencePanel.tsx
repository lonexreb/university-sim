"use client";

import { useMemo } from "react";
import {
  RadialBarChart,
  RadialBar,
  ResponsiveContainer,
  PolarAngleAxis,
} from "recharts";
import { SimulationEvent } from "@/lib/api";

interface EmergenceData {
  emergence_score: number;
  specialization: {
    mean_specialization: number;
    clusters: number;
    cluster_sizes: Record<string, number>;
  };
  core_periphery: {
    core_count: number;
    periphery_count: number;
    core_activity_share: number;
    gini_coefficient: number;
  };
  communication: {
    total_messages: number;
    response_rate: number;
    reciprocity: number;
    comm_graph_density: number;
  };
  task_coordination: {
    tasks_posted: number;
    tasks_completed: number;
    completion_rate: number;
    cross_role_collaborations: number;
  };
}

function extractEmergenceData(events: SimulationEvent[]): EmergenceData | null {
  // Look for molt_dynamics in checkpoint or simulation_end events (latest first)
  for (let i = events.length - 1; i >= 0; i--) {
    const ev = events[i];
    if (
      (ev.event_type === "checkpoint" || ev.event_type === "simulation_end") &&
      ev.data.molt_dynamics
    ) {
      return ev.data.molt_dynamics as unknown as EmergenceData;
    }
    // Also check for emergence_score in checkpoint data
    if (ev.event_type === "checkpoint" && ev.data.emergence_score !== undefined) {
      return {
        emergence_score: ev.data.emergence_score as number,
        specialization: { mean_specialization: 0, clusters: 0, cluster_sizes: {} },
        core_periphery: { core_count: 0, periphery_count: 0, core_activity_share: 0, gini_coefficient: 0 },
        communication: { total_messages: 0, response_rate: 0, reciprocity: 0, comm_graph_density: 0 },
        task_coordination: { tasks_posted: 0, tasks_completed: 0, completion_rate: 0, cross_role_collaborations: 0 },
      };
    }
  }
  return null;
}

function ScoreGauge({ score }: { score: number }) {
  const data = [{ name: "score", value: score, fill: scoreColor(score) }];
  return (
    <div className="relative w-32 h-32">
      <ResponsiveContainer width="100%" height="100%">
        <RadialBarChart
          cx="50%"
          cy="50%"
          innerRadius="70%"
          outerRadius="100%"
          startAngle={180}
          endAngle={0}
          data={data}
          barSize={10}
        >
          <PolarAngleAxis type="number" domain={[0, 100]} tick={false} />
          <RadialBar dataKey="value" cornerRadius={5} background={{ fill: "#27272a" }} />
        </RadialBarChart>
      </ResponsiveContainer>
      <div className="absolute inset-0 flex flex-col items-center justify-center pt-4">
        <span className="text-2xl font-bold text-white">{score.toFixed(0)}</span>
        <span className="text-[10px] text-zinc-500 uppercase tracking-wider">Emergence</span>
      </div>
    </div>
  );
}

function scoreColor(score: number): string {
  if (score >= 70) return "#34d399";
  if (score >= 40) return "#fbbf24";
  return "#f87171";
}

function StatRow({ label, value, sub }: { label: string; value: string | number; sub?: string }) {
  return (
    <div className="flex items-center justify-between py-1.5">
      <span className="text-xs text-zinc-500">{label}</span>
      <div className="text-right">
        <span className="text-sm font-medium text-zinc-200">{value}</span>
        {sub && <span className="text-[10px] text-zinc-600 ml-1">{sub}</span>}
      </div>
    </div>
  );
}

export default function EmergencePanel({ events }: { events: SimulationEvent[] }) {
  const data = useMemo(() => extractEmergenceData(events), [events]);

  return (
    <div className="rounded-xl border border-zinc-800 bg-zinc-900 flex flex-col">
      <div className="px-4 py-3 border-b border-zinc-800">
        <h3 className="text-sm font-semibold text-zinc-300 uppercase tracking-wider">
          Molt Dynamics
        </h3>
      </div>

      {!data ? (
        <div className="flex items-center justify-center h-48 text-zinc-600 text-sm">
          Waiting for emergence data...
        </div>
      ) : (
        <div className="p-4 space-y-4">
          {/* Gauge */}
          <div className="flex justify-center">
            <ScoreGauge score={data.emergence_score} />
          </div>

          {/* Breakdown */}
          <div className="grid grid-cols-2 gap-4">
            {/* Specialization */}
            <div className="space-y-1">
              <div className="text-[10px] font-semibold text-zinc-400 uppercase tracking-wider">
                Specialization
              </div>
              <StatRow
                label="Mean Index"
                value={(data.specialization.mean_specialization * 100).toFixed(0) + "%"}
              />
              <StatRow
                label="Clusters"
                value={data.specialization.clusters}
              />
            </div>

            {/* Core-Periphery */}
            <div className="space-y-1">
              <div className="text-[10px] font-semibold text-zinc-400 uppercase tracking-wider">
                Core-Periphery
              </div>
              <StatRow
                label="Core Agents"
                value={data.core_periphery.core_count}
                sub={`/ ${data.core_periphery.core_count + data.core_periphery.periphery_count}`}
              />
              <StatRow
                label="Gini"
                value={data.core_periphery.gini_coefficient.toFixed(2)}
              />
            </div>

            {/* Communication */}
            <div className="space-y-1">
              <div className="text-[10px] font-semibold text-zinc-400 uppercase tracking-wider">
                Communication
              </div>
              <StatRow
                label="Messages"
                value={data.communication.total_messages}
              />
              <StatRow
                label="Reciprocity"
                value={(data.communication.reciprocity * 100).toFixed(0) + "%"}
              />
            </div>

            {/* Task Coordination */}
            <div className="space-y-1">
              <div className="text-[10px] font-semibold text-zinc-400 uppercase tracking-wider">
                Task Board
              </div>
              <StatRow
                label="Completed"
                value={data.task_coordination.tasks_completed}
                sub={`/ ${data.task_coordination.tasks_posted}`}
              />
              <StatRow
                label="Cross-Role"
                value={data.task_coordination.cross_role_collaborations}
              />
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
