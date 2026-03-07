-- Migration: Add agent_memory table and update agent_states
-- Run this if you already have the base schema applied.

-- Add new columns to agent_states (if not present)
ALTER TABLE agent_states ADD COLUMN IF NOT EXISTS role_state JSONB DEFAULT '{}';
ALTER TABLE agent_states ADD COLUMN IF NOT EXISTS identity JSONB DEFAULT '{}';

-- Add unique constraint for upsert support
ALTER TABLE agent_states DROP CONSTRAINT IF EXISTS agent_states_simulation_run_id_agent_id_key;
ALTER TABLE agent_states ADD CONSTRAINT agent_states_simulation_run_id_agent_id_key
    UNIQUE(simulation_run_id, agent_id);

CREATE INDEX IF NOT EXISTS idx_agent_states_run_agent
    ON agent_states(simulation_run_id, agent_id);

-- Create agent_memory table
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
