"use client";

import { useState } from "react";
import SimulationControls from "@/components/SimulationControls";
import LiveFeed from "@/components/LiveFeed";
import MetricsPanel from "@/components/MetricsPanel";
import InteractionGraph from "@/components/InteractionGraph";
import EmergencePanel from "@/components/EmergencePanel";
import MessageFeed from "@/components/MessageFeed";
import TaskBoardView from "@/components/TaskBoardView";
import { useSimulationSocket } from "@/hooks/useSimulationSocket";
import { simulationsApi } from "@/lib/api";

export default function DashboardPage() {
  const [simId, setSimId] = useState<string | null>(null);
  const [status, setStatus] = useState<string>("idle");
  const { events, connected } = useSimulationSocket({ simId });

  const handleStarted = (id: string) => {
    setSimId(id);
    setStatus("running");
  };

  const handlePause = async () => {
    if (!simId) return;
    await simulationsApi.pause(simId);
    setStatus("paused");
  };

  const handleResume = async () => {
    if (!simId) return;
    await simulationsApi.resume(simId);
    setStatus("running");
  };

  const handleStop = async () => {
    if (!simId) return;
    await simulationsApi.stop(simId);
    setStatus("stopped");
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-white">
            Live Dashboard
          </h1>
          <p className="mt-1 text-zinc-400">
            {simId ? (
              <>
                Run: <code className="text-zinc-300">{simId.slice(0, 8)}</code>{" "}
                &middot;{" "}
                <span
                  className={
                    connected ? "text-green-400" : "text-zinc-500"
                  }
                >
                  {connected ? "Connected" : "Disconnected"}
                </span>
                {" "}&middot;{" "}
                <span className="text-zinc-500">{events.length} events</span>
              </>
            ) : (
              "Start a simulation to see live events"
            )}
          </p>
        </div>

        {simId && (
          <div className="flex gap-2">
            {status === "running" && (
              <button
                onClick={handlePause}
                className="rounded-lg border border-zinc-700 bg-zinc-800 px-4 py-2 text-sm text-zinc-300 hover:bg-zinc-700 transition"
              >
                Pause
              </button>
            )}
            {status === "paused" && (
              <button
                onClick={handleResume}
                className="rounded-lg border border-blue-700 bg-blue-900/40 px-4 py-2 text-sm text-blue-300 hover:bg-blue-800/40 transition"
              >
                Resume
              </button>
            )}
            {(status === "running" || status === "paused") && (
              <button
                onClick={handleStop}
                className="rounded-lg border border-red-700 bg-red-900/40 px-4 py-2 text-sm text-red-300 hover:bg-red-800/40 transition"
              >
                Stop
              </button>
            )}
          </div>
        )}
      </div>

      {/* Simulation controls */}
      {!simId && <SimulationControls onStarted={handleStarted} />}

      {/* 6-panel layout */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* Row 1: Live Feed + Metrics + Emergence */}
        <LiveFeed events={events} />
        <MetricsPanel events={events} />
        <EmergencePanel events={events} />

        {/* Row 2: Messages + Task Board */}
        <MessageFeed events={events} />
        <TaskBoardView events={events} />

        {/* Row 2 cont: placeholder for future panels */}
        <div className="rounded-xl border border-zinc-800 bg-zinc-900 flex flex-col">
          <div className="px-4 py-3 border-b border-zinc-800">
            <h3 className="text-sm font-semibold text-zinc-300 uppercase tracking-wider">
              Agent Roster
            </h3>
          </div>
          <div className="p-4 flex-1 overflow-y-auto max-h-[300px]">
            {events.filter((e) => e.event_type === "simulation_start").length === 0 ? (
              <p className="text-zinc-600 text-sm text-center py-8">
                Waiting for simulation...
              </p>
            ) : (
              <div className="space-y-1 text-xs">
                {(() => {
                  const startEvent = events.find((e) => e.event_type === "simulation_start");
                  const actEvents = events.filter((e) => e.event_type === "gm_resolve");
                  const agentActions = new Map<string, { count: number; lastAction: string }>();

                  for (const ev of actEvents) {
                    const outcomes = (ev.data.outcomes as Array<{
                      agent_id: string;
                      action: string;
                      success: boolean;
                    }>) || [];
                    for (const o of outcomes) {
                      const existing = agentActions.get(o.agent_id);
                      agentActions.set(o.agent_id, {
                        count: (existing?.count ?? 0) + 1,
                        lastAction: o.action,
                      });
                    }
                  }

                  const sorted = [...agentActions.entries()].sort(
                    (a, b) => b[1].count - a[1].count
                  );

                  return (
                    <>
                      <div className="text-zinc-500 mb-2">
                        {String(startEvent?.data.num_agents ?? "?")} agents &middot;{" "}
                        {agentActions.size} active
                      </div>
                      {sorted.slice(0, 20).map(([id, info]) => (
                        <div key={id} className="flex items-center justify-between py-0.5">
                          <span className="text-zinc-400 font-mono">{id.slice(0, 8)}</span>
                          <div className="flex items-center gap-2">
                            <span className="text-zinc-600">{info.lastAction}</span>
                            <span className="text-zinc-500 tabular-nums w-8 text-right">
                              {info.count}
                            </span>
                          </div>
                        </div>
                      ))}
                    </>
                  );
                })()}
              </div>
            )}
          </div>
        </div>

        {/* Row 3: Full-width interaction graph */}
        <div className="lg:col-span-3">
          <InteractionGraph events={events} />
        </div>
      </div>
    </div>
  );
}
