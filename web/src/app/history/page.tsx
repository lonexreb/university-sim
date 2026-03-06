"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { SimulationRun, simulationsApi } from "@/lib/api";

const STATUS_BADGE: Record<string, string> = {
  pending: "bg-zinc-800 text-zinc-400",
  running: "bg-blue-900/40 text-blue-300 border-blue-700",
  paused: "bg-yellow-900/40 text-yellow-300 border-yellow-700",
  completed: "bg-green-900/40 text-green-300 border-green-700",
  failed: "bg-red-900/40 text-red-300 border-red-700",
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
        <p className="mt-1 text-zinc-400">
          Past runs. Click to view details or replay.
        </p>
      </div>

      {loading ? (
        <div className="text-center py-12 text-zinc-500">Loading...</div>
      ) : runs.length === 0 ? (
        <div className="text-center py-12 text-zinc-500">
          No simulation runs yet. Start one from the{" "}
          <Link href="/dashboard" className="text-blue-400 hover:underline">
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
              className="block rounded-xl border border-zinc-800 bg-zinc-900 p-5 hover:border-zinc-600 transition"
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-4">
                  <div>
                    <h3 className="font-semibold text-white">
                      {run.university_type.replace(/_/g, " ")}
                    </h3>
                    <p className="text-xs text-zinc-500">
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
                <div className="mt-3 flex gap-4 text-xs text-zinc-400">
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
