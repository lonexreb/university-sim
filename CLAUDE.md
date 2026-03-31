# University Simulation - Development Guide

## Project Overview
Multi-agent university simulation benchmark. LLM-powered agents (professors, students, staff, IT, management, applicants) interact within configurable university archetypes. Compares LLM providers (Claude, Qwen, Kimi, Gemini) via benchmarking.

## Architecture
- **Concordia-inspired Game Master pattern**: agents observe → plan → act → GM resolves
- **Generative Agents memory**: stream + retrieval + reflection (Park et al., 2023)
- **Time compression**: 6 months → 6 sim days, 36 steps/day, 216 total steps
- **OpenClaw-inspired inter-agent messaging**: P2P + broadcast via MessageRouter
- **OpenClaw Agent Teams-inspired task board**: shared tasks with dependencies
- **Moltbook/Molt Dynamics-inspired metrics**: emergence score, role specialization, core-periphery
- **Per-agent workspace persistence**: save/load agent state to disk (OpenClaw workspaces)
- **Parallel benchmark runner**: semaphore-based concurrent trials
- **Always-on runner**: continuous 24/7 simulation loops with cross-cycle state restoration

## Project Structure
```
src/
  agents/         # BaseAgent + 6 role subclasses + MemorySystem + factory + WorkspaceManager
  core/           # SimulationEngine, GameMaster, CampusEnvironment, MessageRouter, TaskBoard, EventBus
  llm/            # LLMGateway (LiteLLM), TokenTracker
  metrics/        # Research, Network, Prestige, Accessibility, Coordination, MoltDynamics + MetricsTracker
  benchmarking/   # ExperimentRunner (parallel), StatisticalAnalysis, ReportGenerator
  api/
    routers/      # simulations, agents, events_ws, always_on
    services/     # simulation_service, always_on_runner, agent_service, event_broadcaster
    models/       # database (Supabase client), schemas (Pydantic)
config/
  universities/   # tech_school, business_school, legacy_school, commonwealth (YAML)
  agents/         # professor/student/staff/it_staff/management/applicant templates (YAML, wired into factory)
  simulation.yaml # global sim settings
scripts/          # run_simulation.py, run_benchmark.py, analyze_results.py
tests/            # pytest suite (108 tests, all passing)
```

## Commands
```bash
# Activate venv
source .venv/bin/activate

# Run tests
python -m pytest tests/ -q

# Run single simulation
python scripts/run_simulation.py --university tech_school --provider qwen --steps 36

# Run full benchmark
python scripts/run_benchmark.py --providers qwen kimi gemini --trials 3

# Analyze results
python scripts/analyze_results.py results/benchmark_report.json --format summary

# Always-on mode (auto-start)
ALWAYS_ON=true python scripts/run_api.py

# Always-on mode (API-triggered)
curl -X POST localhost:8000/api/always-on/start
curl localhost:8000/api/always-on/status
curl -X POST localhost:8000/api/always-on/stop
```

## Key Patterns
- All agents inherit `BaseAgent` with observe/plan/act abstract methods
- LLM calls go through `LLMGateway` which uses LiteLLM + tenacity retries + fallback
- Agents return JSON actions; GM resolves conflicts via LLM
- `MetricsTracker` aggregates 5 metric subsystems keyed by university `success_metric`
- Factory: `create_agents_from_config()` in `src/agents/__init__.py`, enriched by `config/agents/*.yaml` templates
- Agent config templates provide per-archetype traits, goals, seniority/GPA ranges (professors, students, staff, IT, management)
- `MessageRouter` delivers P2P/broadcast messages; unread messages injected into agent observations
- `TaskBoard` enables agents to post/claim/complete shared tasks with dependency chains
- Coordination actions (send_message, broadcast, post_task, claim_task, complete_task) are role-gated via `BaseAgent._allowed_coordination_actions()`
- `MemorySystem._embed()` uses `litellm.aembedding()` for real semantic embeddings with hash-based fallback
- `MoltDynamicsMetrics` tracks emergence score, specialization, core-periphery, comm dynamics
- `WorkspaceManager` persists agent state to disk at checkpoints for resume and analysis
- `BenchmarkRunner` runs trials concurrently per-provider with `max_concurrent` semaphore
- `AlwaysOnRunner` runs 4 universities as parallel async loops; restores agent state across cycles via `SupabaseMemoryStore`
- Always-on config via env vars: `ALWAYS_ON`, `ALWAYS_ON_PROVIDER`, `ALWAYS_ON_INTERVAL`, `ALWAYS_ON_MAX_CONCURRENT`

## University Archetypes & Success Metrics
| Config | Type | Success Metric |
|--------|------|---------------|
| tech_school | research_university | research_output |
| business_school | business_school | network_quality |
| legacy_school | legacy_institution | prestige_maintenance |
| commonwealth | commonwealth_school | accessibility |

## LLM Providers
| Provider | Model | Key Env Var |
|----------|-------|-------------|
| qwen | openai/qwen-plus | DASHSCOPE_API_KEY |
| kimi | openai/kimi-k2-0711-preview | MOONSHOT_API_KEY |
| gemini | gemini/gemini-2.5-flash | GOOGLE_API_KEY |
| claude | anthropic/claude-sonnet-4-5-20250929 | ANTHROPIC_API_KEY |

## Tech Stack
- Python 3.10+, LiteLLM, Anthropic/OpenAI/Google SDKs
- NetworkX (collaboration/social graphs), NumPy (stats)
- FastAPI + Supabase + WebSocket (API backend)
- Pydantic, aiohttp, tenacity (retries), PyYAML
- pytest + pytest-asyncio
- Next.js 16 + React 19 + Tailwind 4 + D3 + Recharts (dashboard)
- React Three Fiber (R3F v9) + @react-three/drei + Three.js (3D campus)

## Web Dashboard
- `web/` directory: Next.js App Router with 6 routes (Home, Campus, Moltbook, Agents, Dashboard, History)
- Dashboard has 6 live panels: LiveFeed, MetricsPanel, EmergencePanel, MessageFeed, TaskBoardView, AgentRoster
- InteractionGraph: D3 force-directed with core/periphery highlighting
- WebSocket hook (`useSimulationSocket`) streams events from FastAPI
- API client (`lib/api.ts`) wraps all REST endpoints
- To run: `cd web && npm run dev` (port 3000) + `python scripts/run_api.py` (port 8000)

## 3D Campus Visualization (`/campus` route)
- **Voxel 3D campus** with React Three Fiber — Minecraft-style blocky characters on a top-down campus
- **12 buildings**: classrooms, library, admin, lab, cafeteria, lounge, HPC center, conference hall, incubator, grant office, campus gate
- **Agent characters**: role-colored voxel figures (head+body+arms+legs) with walk/idle animations
- **Action→location mapping**: each agent action maps to a building; characters move between buildings
- **Real-time admission**: users submit applications mid-simulation via side panel; management agents review and decide via LLM
- **WebSocket-driven**: characters update positions based on `agent_act` events; speech bubbles show GM resolve narratives
- **Side panel**: Controls (start sim), Inspector (click agent to view), Admission (submit applications)
- **HUD**: step counter, phase, sim date, agent count, connection status
- Components: `web/src/components/campus/` — CampusCanvas, CampusScene, VoxelCharacter, Buildings, Ground, SidePanel, HUD, CharacterManager

## Progress
- [x] Git repo initialized (initial commit: 44715fc)
- [x] Parallelize benchmark runner (semaphore-based, configurable max_concurrent)
- [x] Inter-agent messaging system (OpenClaw-inspired MessageRouter)
- [x] Shared task board with dependencies (OpenClaw Agent Teams-inspired)
- [x] Molt Dynamics metrics (Moltbook research-inspired emergence tracking)
- [x] Per-agent workspace persistence (OpenClaw workspaces-inspired)
- [x] 78 tests passing
- [x] Next.js live dashboard with 6 panels (emergence, messages, task board, metrics, graph, roster)
- [x] FastAPI backend wired with MoltDynamics + WorkspaceManager
- [x] GitHub repo on lonexreb account
- [x] Always-on simulation runner (continuous 24/7, cross-cycle state restore, API control)
- [x] 104 tests passing
- [x] Wire in agent config templates (factory reads config/agents/*.yaml for traits, goals, seniority/GPA ranges)
- [x] Add messaging/task_board actions to agent AVAILABLE_ACTIONS (role-specific coordination actions)
- [x] Real embeddings for memory retrieval (litellm.aembedding with hash-based fallback)
- [x] End-to-end smoke test (mock-based integration test + optional real-LLM test)
- [x] 108 tests passing
- [x] 3D Voxel campus visualization (R3F + Three.js, /campus route)
- [x] Real-time mid-simulation admission system (API + frontend + engine injection)
- [ ] Fix commonwealth type mismatch
- [ ] End-to-end smoke test with real LLM API (test exists, needs DASHSCOPE_API_KEY to run)

## Known Issues / TODOs
- `src/llm/providers/` directory is empty (providers handled inline in gateway)
- `commonwealth.yaml` internal `type: commonwealth_school` vs filename mismatch
- Statistical analysis uses z-critical values instead of t-distribution (imprecise for small samples)
- Real embeddings require `OPENAI_API_KEY` for `text-embedding-3-small`; falls back to hash-based without it
