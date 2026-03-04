# University Simulation - Development Guide

## Project Overview
Multi-agent university simulation benchmark. LLM-powered agents (professors, students, staff, IT, management, applicants) interact within configurable university archetypes. Compares LLM providers (Claude, Qwen, Kimi, Gemini) via benchmarking.

## Architecture
- **Concordia-inspired Game Master pattern**: agents observe → plan → act → GM resolves
- **Generative Agents memory**: stream + retrieval + reflection (Park et al., 2023)
- **Time compression**: 6 months → 6 sim days, 36 steps/day, 216 total steps

## Project Structure
```
src/
  agents/         # BaseAgent + 6 role subclasses + MemorySystem + factory
  core/           # SimulationEngine, GameMaster, CampusEnvironment
  llm/            # LLMGateway (LiteLLM), TokenTracker
  metrics/        # Research, Network, Prestige, Accessibility, Coordination + MetricsTracker
  benchmarking/   # ExperimentRunner, StatisticalAnalysis, ReportGenerator
config/
  universities/   # tech_school, business_school, legacy_school, commonwealth (YAML)
  agents/         # professor/student/staff/applicant templates (YAML, not yet wired in)
  simulation.yaml # global sim settings
scripts/          # run_simulation.py, run_benchmark.py, analyze_results.py
tests/            # pytest suite (41 tests, all passing)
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
```

## Key Patterns
- All agents inherit `BaseAgent` with observe/plan/act abstract methods
- LLM calls go through `LLMGateway` which uses LiteLLM + tenacity retries + fallback
- Agents return JSON actions; GM resolves conflicts via LLM
- `MetricsTracker` aggregates 5 metric subsystems keyed by university `success_metric`
- Factory: `create_agents_from_config()` in `src/agents/__init__.py`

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
- Pydantic, aiohttp, tenacity (retries), PyYAML
- pytest + pytest-asyncio

## Known Issues / TODOs
- `config/agents/*.yaml` templates exist but are NOT consumed by factory — only university config `agents` section is used
- `src/llm/providers/` directory is empty (providers handled inline in gateway)
- `commonwealth.yaml` internal `type: commonwealth_school` vs filename mismatch
- Statistical analysis uses z-critical values instead of t-distribution (imprecise for small samples)
- Benchmark runner is sequential (no parallelism across trials)
- No git repo initialized yet
