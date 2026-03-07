"use client";

import { useMemo, useEffect, useRef } from "react";
import { SimulationEvent } from "@/lib/api";

interface MessageItem {
  step: number;
  sender: string;
  type: "direct" | "broadcast";
  content: string;
  target?: string;
}

interface MessagingStats {
  total_messages: number;
  by_type: Record<string, number>;
  unique_senders: number;
  busiest_sender: string | null;
  avg_inbox_size: number;
}

function extractMessages(events: SimulationEvent[]): MessageItem[] {
  const messages: MessageItem[] = [];
  for (const ev of events) {
    if (ev.event_type !== "agent_act") continue;
    const actions = ev.data.actions as Record<string, string> | undefined;
    if (!actions) continue;
    for (const [agentId, actionType] of Object.entries(actions)) {
      if (actionType === "send_message") {
        messages.push({
          step: ev.step,
          sender: agentId.slice(0, 8),
          type: "direct",
          content: "Direct message sent",
          target: undefined,
        });
      }
      if (actionType === "broadcast") {
        messages.push({
          step: ev.step,
          sender: agentId.slice(0, 8),
          type: "broadcast",
          content: "Broadcast message",
        });
      }
    }
  }
  return messages;
}

function extractStats(events: SimulationEvent[]): MessagingStats | null {
  for (let i = events.length - 1; i >= 0; i--) {
    const ev = events[i];
    if (
      (ev.event_type === "checkpoint" || ev.event_type === "simulation_end") &&
      ev.data.messaging_stats
    ) {
      return ev.data.messaging_stats as unknown as MessagingStats;
    }
  }
  return null;
}

export default function MessageFeed({ events }: { events: SimulationEvent[] }) {
  const messages = useMemo(() => extractMessages(events), [events]);
  const stats = useMemo(() => extractStats(events), [events]);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length]);

  return (
    <div className="rounded-2xl border border-cyan-500/10 bg-[rgba(13,31,60,0.7)] backdrop-blur-xl flex flex-col">
      <div className="px-4 py-3 border-b border-cyan-500/10 flex items-center justify-between">
        <h3 className="text-xs font-semibold text-cyan-400/80 uppercase tracking-[0.2em] font-mono">
          Agent Messages
        </h3>
        {stats && (
          <div className="flex gap-3 text-[10px] text-[#8892b0]/70">
            <span>{stats.total_messages} total</span>
            <span>{stats.unique_senders} senders</span>
          </div>
        )}
      </div>

      {/* Stats bar */}
      {stats && stats.total_messages > 0 && (
        <div className="grid grid-cols-4 gap-px bg-cyan-500/5 border-b border-cyan-500/10">
          {[
            ["Total", stats.total_messages],
            ["Direct", stats.by_type?.direct ?? 0],
            ["Broadcast", stats.by_type?.broadcast ?? 0],
            ["Avg Inbox", stats.avg_inbox_size.toFixed(1)],
          ].map(([label, val]) => (
            <div key={label as string} className="bg-[rgba(13,31,60,0.7)] px-2 py-1.5 text-center">
              <div className="text-sm font-semibold text-cyan-100">{val}</div>
              <div className="text-[10px] text-[#8892b0]/50">{label}</div>
            </div>
          ))}
        </div>
      )}

      {/* Message list */}
      <div className="flex-1 overflow-y-auto p-3 space-y-1 text-xs font-mono max-h-[300px]">
        {messages.length === 0 ? (
          <p className="text-[#8892b0]/50 text-center py-8">
            No agent messages yet...
          </p>
        ) : (
          messages.slice(-100).map((msg, i) => (
            <div key={i} className="flex gap-2 leading-relaxed">
              <span className="text-[#8892b0]/50 shrink-0 tabular-nums">
                {String(msg.step).padStart(3, "0")}
              </span>
              <span
                className={`shrink-0 px-1.5 py-0.5 rounded text-[10px] font-medium ${
                  msg.type === "broadcast"
                    ? "bg-[#39ff14]/20 text-[#39ff14]"
                    : "bg-cyan-500/20 text-cyan-400"
                }`}
              >
                {msg.type === "broadcast" ? "BCAST" : "DM"}
              </span>
              <span className="text-[#00e5ff] shrink-0">{msg.sender}</span>
              <span className="text-[#8892b0]">{msg.content}</span>
            </div>
          ))
        )}
        <div ref={bottomRef} />
      </div>
    </div>
  );
}
