"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { useParams } from "next/navigation";
import {
  SimulationEvent,
  SimulationRun,
  simulationsApi,
} from "@/lib/api";
import LiveFeed from "@/components/LiveFeed";
import MetricsPanel from "@/components/MetricsPanel";
import InteractionGraph from "@/components/InteractionGraph";

export default function ReplayPage() {
  const params = useParams();
  const runId = params.id as string;

  const [run, setRun] = useState<SimulationRun | null>(null);
  const [allEvents, setAllEvents] = useState<SimulationEvent[]>([]);
  const [currentStep, setCurrentStep] = useState(0);
  const [maxStep, setMaxStep] = useState(0);
  const [loading, setLoading] = useState(true);
  const [playing, setPlaying] = useState(false);

  useEffect(() => {
    const load = async () => {
      try {
        const [runData, eventsData] = await Promise.all([
          simulationsApi.get(runId),
          simulationsApi.events(runId, { limit: 5000 }),
        ]);
        setRun(runData);
        setAllEvents(eventsData);
        const maxS = Math.max(0, ...eventsData.map((e) => e.step));
        setMaxStep(maxS);
        setCurrentStep(maxS);
      } catch (err) {
        console.error("Failed to load replay:", err);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [runId]);

  const visibleEvents = useMemo(
    () => allEvents.filter((e) => e.step <= currentStep),
    [allEvents, currentStep],
  );

  // Auto-play
  useEffect(() => {
    if (!playing) return;
    if (currentStep >= maxStep) {
      setPlaying(false);
      return;
    }
    const timer = setTimeout(() => setCurrentStep((s) => s + 1), 200);
    return () => clearTimeout(timer);
  }, [playing, currentStep, maxStep]);

  const handlePlayPause = useCallback(() => {
    if (currentStep >= maxStep) {
      setCurrentStep(0);
      setPlaying(true);
    } else {
      setPlaying((p) => !p);
    }
  }, [currentStep, maxStep]);

  if (loading) {
    return (
      <div className="text-center py-24 text-[#8892b0]">Loading replay...</div>
    );
  }

  if (!run) {
    return (
      <div className="text-center py-24 text-[#8892b0]">Run not found.</div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight text-white">
          Replay: {run.university_type.replace(/_/g, " ")}
        </h1>
        <p className="mt-1 text-[#8892b0]">
          Provider: {run.provider} &middot; Status: {run.status} &middot;{" "}
          {allEvents.length} events
        </p>
      </div>

      {/* Timeline scrubber */}
      <div className="glass-panel p-4 space-y-3">
        <div className="flex items-center gap-4">
          <button
            onClick={handlePlayPause}
            className="rounded-lg border border-cyan-500/20 bg-gradient-to-r from-cyan-500 to-teal-500 px-4 py-2 text-sm text-white font-medium hover:shadow-[0_0_16px_rgba(0,229,255,0.3)] transition w-24"
          >
            {playing ? "Pause" : currentStep >= maxStep ? "Replay" : "Play"}
          </button>
          <button
            onClick={() => {
              setPlaying(false);
              setCurrentStep(0);
            }}
            className="rounded-lg border border-cyan-500/15 bg-cyan-500/5 px-4 py-2 text-sm text-[#ccd6f6] hover:border-cyan-500/30 transition"
          >
            Reset
          </button>
          <span className="text-sm text-[#8892b0] tabular-nums">
            Step {currentStep} / {maxStep}
          </span>
        </div>
        <input
          type="range"
          min={0}
          max={maxStep}
          value={currentStep}
          onChange={(e) => {
            setPlaying(false);
            setCurrentStep(Number(e.target.value));
          }}
          className="w-full"
        />
      </div>

      {/* Reused dashboard panels */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <LiveFeed events={visibleEvents} />
        <MetricsPanel events={visibleEvents} />
        <div className="lg:col-span-2">
          <InteractionGraph events={visibleEvents} />
        </div>
      </div>
    </div>
  );
}
