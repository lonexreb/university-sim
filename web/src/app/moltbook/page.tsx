"use client";

import AgentForm from "@/components/AgentForm";

export default function MoltbookPage() {
  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold tracking-tight text-white">
          Moltbook
        </h1>
        <p className="mt-2 text-[#8892b0]">
          Register an agent profile. Registered agents can be injected as
          applicants into any simulation run.
        </p>
      </div>

      <AgentForm />
    </div>
  );
}
