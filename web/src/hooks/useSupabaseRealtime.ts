"use client";

import { useEffect, useState } from "react";
import { supabase } from "@/lib/supabase";
import { SimulationEvent } from "@/lib/api";

export function useSupabaseRealtime(simId: string | null) {
  const [events, setEvents] = useState<SimulationEvent[]>([]);

  useEffect(() => {
    if (!simId) return;

    const channel = supabase
      .channel(`sim-events-${simId}`)
      .on(
        "postgres_changes",
        {
          event: "INSERT",
          schema: "public",
          table: "simulation_events",
          filter: `simulation_run_id=eq.${simId}`,
        },
        (payload) => {
          const row = payload.new as SimulationEvent;
          setEvents((prev) => [...prev, row]);
        },
      )
      .subscribe();

    return () => {
      supabase.removeChannel(channel);
    };
  }, [simId]);

  const clear = () => setEvents([]);

  return { events, clear };
}
