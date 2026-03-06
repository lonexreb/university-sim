"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { SimulationEvent } from "@/lib/api";

const WS_BASE = process.env.NEXT_PUBLIC_API_URL?.replace(/^http/, "ws") || "ws://localhost:8000";

interface UseSimulationSocketOptions {
  simId: string | null;
  eventTypes?: string[];
  maxEvents?: number;
}

export function useSimulationSocket({
  simId,
  eventTypes,
  maxEvents = 500,
}: UseSimulationSocketOptions) {
  const [events, setEvents] = useState<SimulationEvent[]>([]);
  const [connected, setConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);

  const connect = useCallback(() => {
    if (!simId) return;

    const params = eventTypes?.length
      ? `?event_types=${eventTypes.join(",")}`
      : "";
    const ws = new WebSocket(`${WS_BASE}/api/ws/simulation/${simId}${params}`);

    ws.onopen = () => setConnected(true);

    ws.onmessage = (msg) => {
      try {
        const event = JSON.parse(msg.data) as SimulationEvent;
        setEvents((prev) => {
          const next = [...prev, event];
          return next.length > maxEvents ? next.slice(-maxEvents) : next;
        });
      } catch {
        // ignore non-JSON messages (pong, etc.)
      }
    };

    ws.onclose = () => setConnected(false);
    ws.onerror = () => ws.close();

    wsRef.current = ws;
  }, [simId, eventTypes, maxEvents]);

  useEffect(() => {
    connect();
    return () => wsRef.current?.close();
  }, [connect]);

  const clear = () => setEvents([]);

  return { events, connected, clear };
}
