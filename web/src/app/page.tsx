import Link from "next/link";

export default function Home() {
  return (
    <div className="flex flex-col items-center justify-center gap-12 py-24">
      <div className="text-center space-y-4">
        <h1 className="text-5xl font-bold tracking-tight">
          University Sim
        </h1>
        <p className="text-lg text-zinc-400 max-w-2xl">
          Multi-agent university simulation benchmark powered by LLMs.
          Concordia-style Game Master + OpenClaw-inspired messaging &amp; task coordination
          + Moltbook emergence metrics. Compare providers, watch agents interact in real-time.
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 w-full max-w-5xl">
        {[
          {
            href: "/moltbook",
            title: "Moltbook",
            desc: "Register an agent profile to inject into simulations",
            badge: null,
          },
          {
            href: "/agents",
            title: "Agent Directory",
            desc: "Browse all registered agents and their statuses",
            badge: null,
          },
          {
            href: "/dashboard",
            title: "Live Dashboard",
            desc: "Real-time: metrics, messages, task board, emergence score, interaction graph",
            badge: "6 panels",
          },
          {
            href: "/history",
            title: "History",
            desc: "Review past simulation runs and replay events",
            badge: null,
          },
        ].map((card) => (
          <Link
            key={card.href}
            href={card.href}
            className="group rounded-xl border border-zinc-800 bg-zinc-900 p-6 transition hover:border-zinc-600 hover:bg-zinc-800/60"
          >
            <div className="flex items-center gap-2">
              <h2 className="text-lg font-semibold text-white group-hover:text-blue-400 transition">
                {card.title}
              </h2>
              {card.badge && (
                <span className="text-[10px] font-medium bg-blue-900/40 text-blue-400 border border-blue-800/50 px-1.5 py-0.5 rounded">
                  {card.badge}
                </span>
              )}
            </div>
            <p className="mt-2 text-sm text-zinc-400">{card.desc}</p>
          </Link>
        ))}
      </div>

      {/* Feature highlights */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-6 w-full max-w-4xl pt-4">
        {[
          {
            title: "Game Master + Messaging",
            desc: "Top-down GM resolution + bottom-up P2P and broadcast inter-agent messages",
          },
          {
            title: "Shared Task Board",
            desc: "Agents post, claim, and complete tasks with dependencies. Cross-role collaboration tracked.",
          },
          {
            title: "Molt Dynamics",
            desc: "Emergence score, role specialization, core-periphery analysis, communication reciprocity",
          },
        ].map((f) => (
          <div key={f.title} className="text-center">
            <h3 className="text-sm font-semibold text-zinc-300">{f.title}</h3>
            <p className="mt-1 text-xs text-zinc-500">{f.desc}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
