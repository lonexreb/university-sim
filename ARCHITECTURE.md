# Architecture

## System Overview

```
                         ┌─────────────────────────┐
                         │     Next.js Dashboard    │
                         │   (WebSocket + REST)     │
                         └────────┬────────────────┘
                                  │
                         ┌────────▼────────────────┐
                         │     FastAPI Backend      │
                         │  /api/simulations        │
                         │  /api/always-on          │
                         │  /api/agents             │
                         │  /ws/simulations/{id}    │
                         └────────┬────────────────┘
                                  │
              ┌───────────────────┼───────────────────┐
              │                   │                   │
    ┌─────────▼──────┐  ┌────────▼────────┐  ┌───────▼──────────┐
    │ SimulationSvc  │  │ AlwaysOnRunner  │  │  AgentService    │
    │ (one-shot runs)│  │ (continuous 24/7)│  │ (Moltbook CRUD) │
    └─────────┬──────┘  └────────┬────────┘  └──────────────────┘
              │                  │
              └──────────┬───────┘
                         │
              ┌──────────▼──────────┐
              │  SimulationEngine   │
              │  (per-cycle loop)   │
              └──┬──┬──┬──┬──┬─────┘
                 │  │  │  │  │
    ┌────────────┘  │  │  │  └────────────┐
    │     ┌─────────┘  │  └──────────┐    │
    ▼     ▼            ▼             ▼    ▼
 Agents  GameMaster  MessageRouter TaskBoard  Metrics
 (6 roles) (LLM)    (P2P+broadcast) (deps)  (5 subsystems)
    │                                        + MoltDynamics
    ▼
 LLMGateway (LiteLLM → Claude/Qwen/Kimi/Gemini)
```

## Core Components

### SimulationEngine (`src/core/simulation_engine.py`)
Central orchestrator. Per-step lifecycle:
1. Update environment for current academic phase
2. Inject applicants (during application period)
3. All agents observe (parallel)
4. All agents plan and act (parallel)
5. Game Master resolves actions (LLM)
6. Update memories and world state
7. Record metrics + save agent state

### Agents (`src/agents/`)
6 role subclasses of `BaseAgent`: Professor, Student, Staff, ITStaff, Management, Applicant. Each has:
- `observe()` → perceive environment + unread messages
- `plan()` → LLM decides next action
- `act()` → execute chosen action
- `MemorySystem` with stream, retrieval, reflection
- State serialization via `get_state()` / `restore_state()`

### Game Master (`src/core/game_master.py`)
LLM-based conflict resolver. When multiple agents act on shared resources, the GM adjudicates outcomes. Agents never directly modify world state.

### MessageRouter (`src/core/messaging.py`)
P2P direct messages + role/department broadcast. Unread messages injected into agent observations. Tracks communication graph for metrics.

### TaskBoard (`src/core/task_board.py`)
Shared task board where agents post, claim, and complete tasks. Supports priority ordering and dependency chains between tasks.

## Execution Modes

### One-Shot Mode (SimulationService)
- Triggered via `POST /api/simulations/`
- Runs N steps as a background task
- Results stored in Supabase `simulation_runs` table

### Always-On Mode (AlwaysOnRunner)
- Runs all 4 universities as parallel async loops
- Each loop: create run → restore agent state from previous run → run 216 steps → save → sleep → repeat
- Error isolation: one university crashing doesn't affect others
- Concurrency controlled by `asyncio.Semaphore(max_concurrent)`
- State persistence: `SupabaseMemoryStore` saves/restores agent memory and identity across cycles
- Control: `POST /api/always-on/start|stop`, `GET /api/always-on/status`, per-university pause/resume

### Benchmark Mode (ExperimentRunner)
- Runs identical scenarios across multiple LLM providers
- Parallel trials with semaphore-based throttling
- Statistical comparison of coordination metrics

## Data Flow

### State Persistence (Supabase)
```
simulation_runs    → run metadata, status, final metrics
simulation_events  → per-step events (streamed via WebSocket)
agent_states       → identity, relationships, role state snapshots
agent_memory       → individual memory entries (stream)
agents             → Moltbook agent profiles (CRUD)
```

### Cross-Cycle State Restoration
1. New cycle starts for university X
2. `SupabaseMemoryStore.get_latest_run_for_university(X)` finds last completed run
3. `load_all_agents(prev_run_id)` retrieves saved states
4. Agents matched by name (IDs differ between runs)
5. `agent.restore_state(saved)` restores memory, relationships, role-specific state

## Metrics Pipeline

5 metric subsystems + MoltDynamics emergence tracking:

| Subsystem | Measures | Used By |
|-----------|----------|---------|
| Research | Publications, citations, grants | tech_school |
| Network | Collaboration graph quality | business_school |
| Prestige | Rankings, reputation | legacy_school |
| Accessibility | Student access, equity | commonwealth |
| Coordination | Cross-role collaboration | All |
| MoltDynamics | Emergence score, specialization, core-periphery | All |

## Configuration

University archetypes defined in `config/universities/*.yaml`. Each specifies:
- Agent population (roles, counts, personas)
- Resource constraints (funding, labs, computing)
- Success metric (which metric subsystem to optimize)
- Academic calendar phases

Global simulation settings in `config/simulation.yaml`.

Always-on settings via environment variables:
- `ALWAYS_ON` — auto-start on boot
- `ALWAYS_ON_PROVIDER` — LLM provider (default: gemini)
- `ALWAYS_ON_INTERVAL` — seconds between cycles (default: 60)
- `ALWAYS_ON_MAX_CONCURRENT` — max parallel universities (default: 2)
