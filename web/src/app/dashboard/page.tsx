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
          <p className="mt-1 text-[#8892b0]">
            {simId ? (
              <>
                Run: <code className="text-[#ccd6f6]">{simId.slice(0, 8)}</code>{" "}
                &middot;{" "}
                <span
                  className={
                    connected ? "text-green-400 pulse-green" : "text-red-400 pulse-red"
                  }
                >
                  {connected ? "Connected" : "Disconnected"}
                </span>
                {" "}&middot;{" "}
                <span className="text-[#8892b0]">{events.length} events</span>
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
                className="rounded-lg border border-cyan-500/15 bg-cyan-500/5 px-4 py-2 text-sm text-[#ccd6f6] hover:border-cyan-500/30 transition"
              >
                Pause
              </button>
            )}
            {status === "paused" && (
              <button
                onClick={handleResume}
                className="rounded-lg border border-cyan-500/20 bg-gradient-to-r from-cyan-500 to-teal-500 px-4 py-2 text-sm text-white font-medium hover:shadow-[0_0_16px_rgba(0,229,255,0.3)] transition"
              >
                Resume
              </button>
            )}
            {(status === "running" || status === "paused") && (
              <button
                onClick={handleStop}
                className="rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-2 text-sm text-red-400 hover:shadow-[0_0_16px_rgba(255,50,50,0.2)] transition"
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

        {/* Row 2 cont: Agent Roster */}
        <div className="glass-panel flex flex-col">
          <div className="px-4 py-3 border-b border-cyan-500/10">
            <h3 className="text-sm font-semibold text-[#ccd6f6] uppercase tracking-wider">
              Agent Roster
            </h3>
          </div>
          <div className="p-4 flex-1 overflow-y-auto max-h-[300px]">
            {events.filter((e) => e.event_type === "simulation_start").length === 0 ? (
              <p className="text-[#8892b0]/50 text-sm text-center py-8">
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
                      <div className="text-[#8892b0] mb-2">
                        {String(startEvent?.data.num_agents ?? "?")} agents &middot;{" "}
                        {agentActions.size} active
                      </div>
                      {sorted.slice(0, 20).map(([id, info]) => (
                        <div key={id} className="flex items-center justify-between py-0.5">
                          <span className="text-cyan-400/70 font-mono">{id.slice(0, 8)}</span>
                          <div className="flex items-center gap-2">
                            <span className="text-[#8892b0]/60">{info.lastAction}</span>
                            <span className="text-[#8892b0] tabular-nums w-8 text-right">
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
