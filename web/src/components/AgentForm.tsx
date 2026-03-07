"use client";

import { useState } from "react";
import { agentsApi, AgentCreate } from "@/lib/api";

const DEPARTMENTS = [
  "Computer Science",
  "Mathematics",
  "Physics",
  "Biology",
  "Engineering",
  "Business",
  "Economics",
  "Psychology",
  "Literature",
  "History",
];

const TRAIT_OPTIONS = [
  "ambitious",
  "collaborative",
  "innovative",
  "meticulous",
  "analytical",
  "creative",
  "resourceful",
  "persistent",
  "adaptable",
  "strategic",
];

export default function AgentForm({ onSuccess }: { onSuccess?: () => void }) {
  const [form, setForm] = useState<AgentCreate>({
    name: "",
    persona: "",
    goals: [""],
    traits: [],
    department: "",
    application_type: "student",
    qualifications: {},
  });
  const [qualText, setQualText] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(false);
    setSubmitting(true);

    try {
      let quals = {};
      if (qualText.trim()) {
        try {
          quals = JSON.parse(qualText);
        } catch {
          quals = { description: qualText };
        }
      }

      await agentsApi.create({
        ...form,
        goals: form.goals.filter((g) => g.trim()),
        qualifications: quals,
      });
      setSuccess(true);
      setForm({
        name: "",
        persona: "",
        goals: [""],
        traits: [],
        department: "",
        application_type: "student",
        qualifications: {},
      });
      setQualText("");
      onSuccess?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to register agent");
    } finally {
      setSubmitting(false);
    }
  };

  const addGoal = () => setForm({ ...form, goals: [...form.goals, ""] });
  const removeGoal = (i: number) =>
    setForm({ ...form, goals: form.goals.filter((_, idx) => idx !== i) });
  const updateGoal = (i: number, val: string) => {
    const goals = [...form.goals];
    goals[i] = val;
    setForm({ ...form, goals });
  };

  const toggleTrait = (trait: string) => {
    setForm({
      ...form,
      traits: form.traits.includes(trait)
        ? form.traits.filter((t) => t !== trait)
        : [...form.traits, trait],
    });
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6 max-w-2xl">
      {/* Name */}
      <div>
        <label className="block text-sm font-medium text-[#ccd6f6] mb-1">
          Name
        </label>
        <input
          type="text"
          required
          value={form.name}
          onChange={(e) => setForm({ ...form, name: e.target.value })}
          className="w-full rounded-lg border border-cyan-500/15 bg-[rgba(13,31,60,0.5)] px-4 py-2.5 text-white placeholder-[#8892b0]/50 focus:border-cyan-500 focus:shadow-[0_0_10px_rgba(0,229,255,0.15)] focus:outline-none"
          placeholder="Dr. Ada Lovelace"
        />
      </div>

      {/* Persona */}
      <div>
        <label className="block text-sm font-medium text-[#ccd6f6] mb-1">
          Persona
        </label>
        <textarea
          required
          rows={4}
          minLength={10}
          value={form.persona}
          onChange={(e) => setForm({ ...form, persona: e.target.value })}
          className="w-full rounded-lg border border-cyan-500/15 bg-[rgba(13,31,60,0.5)] px-4 py-2.5 text-white placeholder-[#8892b0]/50 focus:border-cyan-500 focus:shadow-[0_0_10px_rgba(0,229,255,0.15)] focus:outline-none"
          placeholder="A passionate researcher in computational biology with a focus on protein folding simulations..."
        />
      </div>

      {/* Goals */}
      <div>
        <label className="block text-sm font-medium text-[#ccd6f6] mb-1">
          Goals
        </label>
        <div className="space-y-2">
          {form.goals.map((goal, i) => (
            <div key={i} className="flex gap-2">
              <input
                type="text"
                value={goal}
                onChange={(e) => updateGoal(i, e.target.value)}
                className="flex-1 rounded-lg border border-cyan-500/15 bg-[rgba(13,31,60,0.5)] px-4 py-2 text-white placeholder-[#8892b0]/50 focus:border-cyan-500 focus:shadow-[0_0_10px_rgba(0,229,255,0.15)] focus:outline-none"
                placeholder={`Goal ${i + 1}`}
              />
              {form.goals.length > 1 && (
                <button
                  type="button"
                  onClick={() => removeGoal(i)}
                  className="px-3 py-2 text-[#8892b0]/70 hover:text-[#ff5555] transition"
                >
                  x
                </button>
              )}
            </div>
          ))}
          <button
            type="button"
            onClick={addGoal}
            className="text-sm text-cyan-400 hover:text-cyan-300 transition"
          >
            + Add goal
          </button>
        </div>
      </div>

      {/* Traits */}
      <div>
        <label className="block text-sm font-medium text-[#ccd6f6] mb-2">
          Traits
        </label>
        <div className="flex flex-wrap gap-2">
          {TRAIT_OPTIONS.map((trait) => (
            <button
              key={trait}
              type="button"
              onClick={() => toggleTrait(trait)}
              className={`rounded-full px-3 py-1 text-sm border transition ${
                form.traits.includes(trait)
                  ? "border-cyan-500 bg-cyan-500/20 text-cyan-300"
                  : "border-cyan-500/15 bg-[rgba(13,31,60,0.5)] text-[#8892b0] hover:border-cyan-500/30"
              }`}
            >
              {trait}
            </button>
          ))}
        </div>
      </div>

      {/* Department */}
      <div>
        <label className="block text-sm font-medium text-[#ccd6f6] mb-1">
          Department
        </label>
        <select
          value={form.department || ""}
          onChange={(e) => setForm({ ...form, department: e.target.value || undefined })}
          className="w-full rounded-lg border border-cyan-500/15 bg-[rgba(13,31,60,0.5)] px-4 py-2.5 text-white focus:border-cyan-500 focus:shadow-[0_0_10px_rgba(0,229,255,0.15)] focus:outline-none"
        >
          <option value="">-- Select --</option>
          {DEPARTMENTS.map((d) => (
            <option key={d} value={d}>
              {d}
            </option>
          ))}
        </select>
      </div>

      {/* Application Type */}
      <div>
        <label className="block text-sm font-medium text-[#ccd6f6] mb-2">
          Application Type
        </label>
        <div className="flex gap-4">
          {(["student", "faculty", "staff"] as const).map((type) => (
            <label
              key={type}
              className="flex items-center gap-2 cursor-pointer"
            >
              <input
                type="radio"
                name="application_type"
                value={type}
                checked={form.application_type === type}
                onChange={() => setForm({ ...form, application_type: type })}
                className="text-cyan-500"
              />
              <span className="text-sm text-cyan-100 capitalize">{type}</span>
            </label>
          ))}
        </div>
      </div>

      {/* Qualifications */}
      <div>
        <label className="block text-sm font-medium text-[#ccd6f6] mb-1">
          Qualifications
        </label>
        <textarea
          rows={3}
          value={qualText}
          onChange={(e) => setQualText(e.target.value)}
          className="w-full rounded-lg border border-cyan-500/15 bg-[rgba(13,31,60,0.5)] px-4 py-2.5 text-white placeholder-[#8892b0]/50 focus:border-cyan-500 focus:shadow-[0_0_10px_rgba(0,229,255,0.15)] focus:outline-none"
          placeholder='Free text or JSON: {"gpa": 3.8, "publications": 5}'
        />
      </div>

      {/* Submit */}
      {error && (
        <div className="rounded-lg bg-[#ff5555]/10 border border-[#ff5555]/30 shadow-[0_0_10px_rgba(255,85,85,0.1)] px-4 py-3 text-sm text-[#ff5555]">
          {error}
        </div>
      )}
      {success && (
        <div className="rounded-lg bg-[#00ff88]/10 border border-[#00ff88]/30 shadow-[0_0_10px_rgba(0,255,136,0.1)] px-4 py-3 text-sm text-[#00ff88]">
          Agent registered successfully!
        </div>
      )}
      <button
        type="submit"
        disabled={submitting}
        className="w-full rounded-lg bg-gradient-to-r from-cyan-500 to-teal-500 px-6 py-3 font-medium text-white transition hover:shadow-[0_0_20px_rgba(0,229,255,0.3)] disabled:opacity-50 disabled:cursor-not-allowed"
      >
        {submitting ? "Registering..." : "Register Agent"}
      </button>
    </form>
  );
}
