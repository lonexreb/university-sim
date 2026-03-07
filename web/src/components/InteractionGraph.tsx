"use client";

import { useEffect, useMemo, useRef } from "react";
import * as d3 from "d3";
import { SimulationEvent } from "@/lib/api";

interface GraphNode extends d3.SimulationNodeDatum {
  id: string;
  name: string;
  group: string; // action type or role
  actionCount: number; // total actions for core/periphery sizing
}

interface GraphLink extends d3.SimulationLinkDatum<GraphNode> {
  source: string;
  target: string;
  value: number;
  type: "action" | "message";
}

const ROLE_COLORS: Record<string, string> = {
  write_paper: "#00e5ff",     // cyan - research
  submit_grant: "#bb86fc",    // purple - funding
  teach_class: "#00ff88",     // green - teaching
  advise_student: "#ffd700",  // gold - advising
  collaborate: "#ff6b9d",     // pink - collaboration
  study: "#00bcd4",           // teal - student
  attend_class: "#00bcd4",
  do_research: "#00e5ff",
  network: "#ff6b9d",
  send_message: "#ff9800",    // orange - messaging
  broadcast: "#ff9800",
  post_task: "#bb86fc",       // purple - task board
  claim_task: "#bb86fc",
  continue_work: "#8892b0",   // muted blue-gray - default
};

export default function InteractionGraph({
  events,
}: {
  events: SimulationEvent[];
}) {
  const svgRef = useRef<SVGSVGElement>(null);

  const { nodes, links } = useMemo(() => {
    const nodeMap = new Map<string, GraphNode>();
    const linkMap = new Map<string, GraphLink>();
    const actionCounts = new Map<string, number>();

    for (const ev of events) {
      if (ev.event_type !== "gm_resolve") continue;
      const outcomes = (ev.data.outcomes as Array<{
        agent_id: string;
        action: string;
        success: boolean;
      }>) || [];

      for (const o of outcomes) {
        actionCounts.set(o.agent_id, (actionCounts.get(o.agent_id) ?? 0) + 1);

        if (!nodeMap.has(o.agent_id)) {
          nodeMap.set(o.agent_id, {
            id: o.agent_id,
            name: o.agent_id.slice(0, 8),
            group: o.action,
            actionCount: 0,
          });
        }
        // Update dominant action
        const node = nodeMap.get(o.agent_id)!;
        node.actionCount = actionCounts.get(o.agent_id) ?? 1;
      }

      // Links between agents acting in same step
      const agents = outcomes.map((o) => o.agent_id);
      for (let i = 0; i < agents.length; i++) {
        for (let j = i + 1; j < agents.length; j++) {
          const key = [agents[i], agents[j]].sort().join("-");
          const existing = linkMap.get(key);
          if (existing) {
            existing.value += 1;
          } else {
            linkMap.set(key, {
              source: agents[i],
              target: agents[j],
              value: 1,
              type: "action",
            });
          }
        }
      }
    }

    // Also extract message-based links from agent_act events
    for (const ev of events) {
      if (ev.event_type !== "agent_act") continue;
      const actions = ev.data.actions as Record<string, string> | undefined;
      if (!actions) continue;
      for (const [agentId, actionType] of Object.entries(actions)) {
        if (actionType === "send_message" || actionType === "collaborate") {
          // Ensure node exists
          if (!nodeMap.has(agentId)) {
            nodeMap.set(agentId, {
              id: agentId,
              name: agentId.slice(0, 8),
              group: actionType,
              actionCount: 1,
            });
          }
        }
      }
    }

    return {
      nodes: Array.from(nodeMap.values()),
      links: Array.from(linkMap.values()),
    };
  }, [events]);

  // Compute core threshold (top 20% by action count)
  const coreThreshold = useMemo(() => {
    if (nodes.length === 0) return 0;
    const sorted = [...nodes].sort((a, b) => b.actionCount - a.actionCount);
    const cutoff = Math.max(1, Math.floor(sorted.length * 0.2));
    return sorted[cutoff - 1]?.actionCount ?? 0;
  }, [nodes]);

  useEffect(() => {
    if (!svgRef.current || nodes.length === 0) return;

    const svg = d3.select(svgRef.current);
    svg.selectAll("*").remove();

    const width = svgRef.current.clientWidth;
    const height = svgRef.current.clientHeight;

    // Legend
    const legendGroup = svg.append("g").attr("transform", "translate(8, 12)");
    const legendItems = [
      { label: "Core", color: "#00ff88", r: 8 },
      { label: "Periphery", color: "rgba(136,146,176,0.3)", r: 4 },
    ];
    legendItems.forEach((item, i) => {
      const g = legendGroup.append("g").attr("transform", `translate(${i * 80}, 0)`);
      g.append("circle").attr("r", item.r).attr("fill", item.color).attr("cy", 0).attr("cx", item.r);
      g.append("text")
        .attr("x", item.r * 2 + 6)
        .attr("y", 4)
        .attr("fill", "#8892b0")
        .attr("font-size", 10)
        .text(item.label);
    });

    const simulation = d3
      .forceSimulation<GraphNode>(nodes)
      .force(
        "link",
        d3
          .forceLink<GraphNode, GraphLink>(links)
          .id((d) => d.id)
          .distance(60),
      )
      .force("charge", d3.forceManyBody().strength(-100))
      .force("center", d3.forceCenter(width / 2, height / 2));

    const link = svg
      .append("g")
      .selectAll("line")
      .data(links)
      .join("line")
      .attr("stroke", (d) => d.type === "message" ? "#ff9800" : "rgba(0,229,255,0.15)")
      .attr("stroke-width", (d) => Math.min(d.value, 5))
      .attr("stroke-opacity", 0.6);

    const node = svg
      .append("g")
      .selectAll("circle")
      .data(nodes)
      .join("circle")
      .attr("r", (d) => d.actionCount >= coreThreshold ? 8 : 4)
      .attr("fill", (d) => ROLE_COLORS[d.group] || "#8892b0")
      .attr("stroke", (d) =>
        d.actionCount >= coreThreshold ? "#00ff88" : "rgba(13,31,60,0.7)"
      )
      .attr("stroke-width", (d) => d.actionCount >= coreThreshold ? 2 : 1);

    node.append("title").text((d) => `${d.name} (${d.group}, ${d.actionCount} actions)`);

    simulation.on("tick", () => {
      link
        .attr("x1", (d) => ((d.source as unknown as GraphNode).x ?? 0))
        .attr("y1", (d) => ((d.source as unknown as GraphNode).y ?? 0))
        .attr("x2", (d) => ((d.target as unknown as GraphNode).x ?? 0))
        .attr("y2", (d) => ((d.target as unknown as GraphNode).y ?? 0));

      node
        .attr("cx", (d) => d.x ?? 0)
        .attr("cy", (d) => d.y ?? 0);
    });

    return () => {
      simulation.stop();
    };
  }, [nodes, links, coreThreshold]);

  return (
    <div className="rounded-2xl border border-cyan-500/10 bg-[rgba(13,31,60,0.7)] backdrop-blur-xl flex flex-col">
      <div className="px-4 py-3 border-b border-cyan-500/10 flex items-center justify-between">
        <h3 className="text-xs font-semibold text-cyan-400/80 uppercase tracking-[0.2em] font-mono">
          Interaction Graph
        </h3>
        {nodes.length > 0 && (
          <span className="text-[10px] text-[#8892b0]/70">
            {nodes.length} agents &middot; {links.length} edges &middot;{" "}
            {nodes.filter((n) => n.actionCount >= coreThreshold).length} core
          </span>
        )}
      </div>
      <div className="p-2 h-80">
        {nodes.length === 0 ? (
          <div className="flex items-center justify-center h-full text-[#8892b0]/50 text-sm">
            Waiting for agent interactions...
          </div>
        ) : (
          <svg ref={svgRef} className="w-full h-full" />
        )}
      </div>
    </div>
  );
}
