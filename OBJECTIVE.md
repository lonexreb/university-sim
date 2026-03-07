# Project Objective

## Goal

Build a comprehensive multi-agent simulation benchmark that tests how well different LLM providers handle complex, sustained coordination in a realistic institutional environment -- a university.

## Why a University?

Universities are ideal testbeds for multi-agent coordination because they feature:
- **Diverse roles** with different objectives (professors want publications, students want grades, management wants prestige)
- **Temporal dynamics** (semesters, deadlines, application cycles)
- **Resource constraints** (funding pools, lab space, computing clusters)
- **Natural collaboration patterns** (advising, co-authoring, committee work)
- **Measurable outcomes** across multiple dimensions (research output, network quality, accessibility)

## Research Questions

1. **Provider Comparison**: Do different LLMs produce meaningfully different coordination patterns when powering the same agent population?
2. **Emergence vs Structure**: How much emergent coordination arises organically (bottom-up via messaging/tasks) vs is imposed by the Game Master (top-down)?
3. **Institutional Fit**: Do agents adapt their strategies to different university archetypes and success metrics?
4. **Scaling Behavior**: How do coordination metrics change as agent populations grow?

## Design Philosophy

### Best of All Worlds
We cherry-pick proven ideas from three major multi-agent paradigms:

- **Concordia (Google DeepMind)**: The Game Master pattern gives us structured, fair conflict resolution. Agents don't directly modify world state -- they propose actions, and the GM adjudicates.

- **OpenClaw Agent Teams**: P2P messaging and a shared task board with dependencies enable bottom-up coordination. Agents can self-organize without waiting for the GM.

- **Moltbook / Molt Dynamics**: The emergence metrics framework lets us quantify how much organic coordination is actually happening. Without measurement, we can't compare providers or configurations.

### Simulation, Not Chat
This is not a chatbot arena. Agents don't converse -- they observe, plan, and act within a structured environment with real constraints. The LLM is the "brain" but the simulation provides the "body" and "world."

## Success Criteria

1. A simulation run produces meaningful, differentiated outcomes across university archetypes
2. Different LLM providers produce statistically distinguishable coordination patterns
3. The emergence score captures real differences in agent self-organization
4. The live dashboard makes it viscerally clear what's happening inside the simulation
5. Benchmark results are reproducible across trials
6. All 4 universities can run continuously 24/7, with agents accumulating memory and improving coordination across cycles

## Non-Goals

- This is not a production university management tool
- We don't aim for photorealistic agent behavior -- believable is sufficient
- We don't optimize for minimum LLM cost (benchmarking requires thorough testing)
- We don't simulate specific real universities
