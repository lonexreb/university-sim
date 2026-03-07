"use client";

import { useEffect, useState } from "react";
import { Agent, agentsApi } from "@/lib/api";
import AgentCard from "@/components/AgentCard";

export default function AgentsPage() {
  const [agents, setAgents] = useState<Agent[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<string>("");

  const load = async () => {
    setLoading(true);
    try {
      const data = await agentsApi.list(
        filter ? { status: filter } : undefined,
      );
      setAgents(data);
    } catch (err) {
      console.error("Failed to load agents:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [filter]);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-white">
            Agent Directory
          </h1>
          <p className="mt-1 text-[#8892b0]">
            {agents.length} registered agent{agents.length !== 1 ? "s" : ""}
          </p>
        </div>

        <select
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          className="glass-panel rounded-lg px-3 py-2 text-sm text-white focus:border-cyan-500/40 focus:outline-none"
        >
          <option value="">All statuses</option>
          <option value="registered">Registered</option>
          <option value="queued">Queued</option>
          <option value="injected">Injected</option>
          <option value="active">Active</option>
          <option value="completed">Completed</option>
        </select>
      </div>

      {loading ? (
        <div className="text-center py-12 text-[#8892b0]">Loading agents...</div>
      ) : agents.length === 0 ? (
        <div className="text-center py-12 text-[#8892b0]">
          No agents found. Register one via{" "}
          <a href="/moltbook" className="text-cyan-400 hover:underline">
            Moltbook
          </a>
          .
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {agents.map((agent) => (
            <AgentCard key={agent.id} agent={agent} />
          ))}
        </div>
      )}
    </div>
  );
}
