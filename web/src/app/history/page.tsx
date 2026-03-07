"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { SimulationRun, simulationsApi } from "@/lib/api";

const STATUS_BADGE: Record<string, string> = {
  pending: "bg-[#8892b0]/10 text-[#8892b0] border-[#8892b0]/30",
  running: "bg-cyan-500/10 text-cyan-400 border-cyan-500/30 glow-cyan",
  paused: "bg-amber-500/10 text-amber-400 border-amber-500/30 glow-amber",
  completed: "bg-green-500/10 text-green-400 border-green-500/30 glow-green",
  failed: "bg-red-500/10 text-red-400 border-red-500/30 glow-red",
};

export default function HistoryPage() {
  const [runs, setRuns] = useState<SimulationRun[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    simulationsApi
      .list()
      .then(setRuns)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight text-white">
          Simulation History
        </h1>
        <p className="mt-1 text-[#8892b0]">
          Past runs. Click to view details or replay.
        </p>
      </div>

      {loading ? (
        <div className="text-center py-12 text-[#8892b0]">Loading...</div>
      ) : runs.length === 0 ? (
        <div className="text-center py-12 text-[#8892b0]">
          No simulation runs yet. Start one from the{" "}
          <Link href="/dashboard" className="text-cyan-400 hover:underline">
            Dashboard
          </Link>
          .
        </div>
      ) : (
        <div className="space-y-3">
          {runs.map((run) => (
            <Link
              key={run.id}
              href={`/history/${run.id}`}
              className="block glass-panel glass-panel-hover p-5 transition"
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-4">
                  <div>
                    <h3 className="font-semibold text-white">
                      {run.university_type.replace(/_/g, " ")}
                    </h3>
                    <p className="text-xs text-[#8892b0]">
                      Provider: {run.provider} &middot; Steps:{" "}
                      {run.current_step}/{run.num_steps} &middot;{" "}
                      {new Date(run.created_at).toLocaleDateString()}
                    </p>
                  </div>
                </div>

                <span
                  className={`inline-block rounded-full border px-3 py-1 text-xs font-medium ${STATUS_BADGE[run.status] || STATUS_BADGE.pending}`}
                >
                  {run.status}
                </span>
              </div>

              {run.final_metrics && (
                <div className="mt-3 flex gap-4 text-xs text-[#8892b0]">
                  <span>
                    Score:{" "}
                    <span className="text-white font-medium">
                      {(
                        run.final_metrics as { primary_score?: number }
                      ).primary_score?.toFixed(1) ?? "N/A"}
                    </span>
                  </span>
                  <span>
                    Steps:{" "}
                    <span className="text-white font-medium">
                      {(run.final_metrics as { total_steps?: number })
                        .total_steps ?? run.current_step}
                    </span>
                  </span>
                </div>
              )}
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
