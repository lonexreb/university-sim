-- University Sim — Supabase Schema
-- Run this in your Supabase SQL Editor to set up tables.

-- 1. Moltbook Agent Registry
CREATE TABLE IF NOT EXISTS agents (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    name TEXT NOT NULL,
    persona TEXT NOT NULL,
    goals JSONB NOT NULL DEFAULT '[]',
    traits JSONB NOT NULL DEFAULT '[]',
    department TEXT,
    application_type TEXT NOT NULL DEFAULT 'student',  -- student, faculty, staff
    qualifications JSONB NOT NULL DEFAULT '{}',
    status TEXT NOT NULL DEFAULT 'registered',  -- registered, queued, injected, active, completed
    sim_agent_id TEXT,  -- maps to BaseAgent.id once injected
    simulation_run_id UUID REFERENCES simulation_runs(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- 2. Simulation Runs
CREATE TABLE IF NOT EXISTS simulation_runs (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    university_type TEXT NOT NULL,
    provider TEXT NOT NULL DEFAULT 'qwen',
    num_steps INTEGER NOT NULL DEFAULT 216,
    status TEXT NOT NULL DEFAULT 'pending',  -- pending, running, paused, completed, failed
    current_step INTEGER NOT NULL DEFAULT 0,
    config JSONB NOT NULL DEFAULT '{}',
    final_metrics JSONB,
    cost_summary JSONB,
    error_message TEXT,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Add FK to agents now that simulation_runs exists
-- (handles circular reference)
ALTER TABLE agents
    DROP CONSTRAINT IF EXISTS agents_simulation_run_id_fkey;
ALTER TABLE agents
    ADD CONSTRAINT agents_simulation_run_id_fkey
    FOREIGN KEY (simulation_run_id) REFERENCES simulation_runs(id) ON DELETE SET NULL;

-- 3. Simulation Events (enable Supabase Realtime on this table)
CREATE TABLE IF NOT EXISTS simulation_events (
    id BIGSERIAL PRIMARY KEY,
    simulation_run_id UUID NOT NULL REFERENCES simulation_runs(id) ON DELETE CASCADE,
    step INTEGER NOT NULL,
    event_type TEXT NOT NULL,
    agent_id TEXT,
    agent_name TEXT,
    data JSONB NOT NULL DEFAULT '{}',
    sequence_num INTEGER NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_events_run_step
    ON simulation_events(simulation_run_id, step);
CREATE INDEX IF NOT EXISTS idx_events_run_seq
    ON simulation_events(simulation_run_id, sequence_num);

-- 4. Agent State Snapshots (identity, relationships, role state)
CREATE TABLE IF NOT EXISTS agent_states (
    id BIGSERIAL PRIMARY KEY,
    simulation_run_id UUID NOT NULL REFERENCES simulation_runs(id) ON DELETE CASCADE,
    agent_id TEXT NOT NULL,
    agent_name TEXT,
    step INTEGER NOT NULL,
    current_plan JSONB DEFAULT '[]',
    relationships JSONB DEFAULT '{}',
    recent_memories JSONB DEFAULT '[]',
    role_state JSONB DEFAULT '{}',
    identity JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(simulation_run_id, agent_id)
);

CREATE INDEX IF NOT EXISTS idx_agent_states_run_step
    ON agent_states(simulation_run_id, step);
CREATE INDEX IF NOT EXISTS idx_agent_states_run_agent
    ON agent_states(simulation_run_id, agent_id);

-- 5. Agent Memory Stream (granular per-memory persistence)
CREATE TABLE IF NOT EXISTS agent_memory (
    id BIGSERIAL PRIMARY KEY,
    agent_id TEXT NOT NULL,
    simulation_run_id UUID NOT NULL REFERENCES simulation_runs(id) ON DELETE CASCADE,
    memory_id TEXT NOT NULL,
    content TEXT NOT NULL,
    importance REAL NOT NULL DEFAULT 5.0,
    memory_type TEXT NOT NULL DEFAULT 'observation',
    embedding JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(agent_id, memory_id)
);

CREATE INDEX IF NOT EXISTS idx_agent_memory_agent_run
    ON agent_memory(agent_id, simulation_run_id);
CREATE INDEX IF NOT EXISTS idx_agent_memory_type
    ON agent_memory(agent_id, memory_type);

-- Enable Realtime for simulation_events
ALTER PUBLICATION supabase_realtime ADD TABLE simulation_events;

-- Auto-update updated_at on agents
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS agents_updated_at ON agents;
CREATE TRIGGER agents_updated_at
    BEFORE UPDATE ON agents
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at();
