"""Agent module with all university agent types and factory function."""

from typing import Dict, List

from .base_agent import BaseAgent, AgentIdentity
from .memory import Memory, MemorySystem
from .professor import ProfessorAgent
from .student import StudentAgent
from .staff import StaffAgent
from .it_staff import ITStaffAgent
from .management import ManagementAgent
from .applicant import ApplicantAgent
from .workspace import AgentWorkspace, WorkspaceManager
from .supabase_store import SupabaseMemoryStore

__all__ = [
    "BaseAgent",
    "AgentIdentity",
    "Memory",
    "MemorySystem",
    "ProfessorAgent",
    "StudentAgent",
    "StaffAgent",
    "ITStaffAgent",
    "ManagementAgent",
    "ApplicantAgent",
    "AgentWorkspace",
    "WorkspaceManager",
    "SupabaseMemoryStore",
    "create_agents_from_config",
]


def create_agents_from_config(
    university_config: Dict,
    llm_gateway,
) -> List[BaseAgent]:
    """Factory: create all agents from a university YAML config.

    Reads the 'agents' section of the config and instantiates the
    appropriate agent types with generated identities.
    """
    agents: List[BaseAgent] = []
    agents_config = university_config.get("agents", {})
    uni_name = university_config.get("name", "University")
    uni_type = university_config.get("type", "generic")

    # Professors
    prof_cfg = agents_config.get("professors", {})
    prof_count = prof_cfg.get("count", 0)
    prof_traits = prof_cfg.get("traits", [])
    departments = university_config.get("departments", ["CS", "Math", "Physics", "Biology", "Engineering"])

    for i in range(prof_count):
        dept = departments[i % len(departments)]
        dist = prof_cfg.get("distribution", {})
        # Determine professor type based on distribution
        prof_types = list(dist.keys()) if dist else ["tenured"]
        prof_type = prof_types[i % len(prof_types)] if prof_types else "tenured"
        seniority = 15 if prof_type == "tenured" else 5

        identity = AgentIdentity(
            name=f"Prof_{dept}_{i}",
            role="professor",
            persona=(
                f"A {prof_type} professor in the {dept} department at {uni_name}. "
                f"Known for being {', '.join(prof_traits[:3]) if prof_traits else 'dedicated'}. "
                f"Has {seniority} years of academic experience."
            ),
            goals=[
                "Produce high-quality research publications",
                "Secure research funding",
                "Mentor graduate students",
                f"Contribute to {dept} department goals",
            ],
            traits=prof_traits,
            department=dept,
            seniority=seniority,
        )
        agent = ProfessorAgent(
            identity=identity,
            llm_gateway=llm_gateway,
            research_focus=[dept.lower()],
            initial_memories=[
                f"I am a {prof_type} professor in {dept} at {uni_name}.",
                f"The university values {university_config.get('success_metric', 'excellence')}.",
            ],
        )
        agents.append(agent)

    # Students
    stu_cfg = agents_config.get("students", {})
    stu_count = stu_cfg.get("count", 0)
    stu_traits = stu_cfg.get("traits", [])
    stu_dist = stu_cfg.get("distribution", {"undergraduate": 0.5, "masters": 0.3, "phd": 0.2})

    level_counts = {level: int(frac * stu_count) for level, frac in stu_dist.items()}
    # Distribute rounding remainder to the first level
    remainder = stu_count - sum(level_counts.values())
    if remainder > 0 and level_counts:
        first_level = next(iter(level_counts))
        level_counts[first_level] += remainder
    idx = 0
    for level, count in level_counts.items():
        for j in range(count):
            dept = departments[idx % len(departments)]
            identity = AgentIdentity(
                name=f"Student_{level}_{idx}",
                role="student",
                persona=(
                    f"A {level} student in {dept} at {uni_name}. "
                    f"Characterized as {', '.join(stu_traits[:3]) if stu_traits else 'motivated'}."
                ),
                goals=[
                    "Maintain strong academic performance",
                    "Build professional skills and network",
                    f"Complete {level} program successfully",
                ],
                traits=stu_traits,
                department=dept,
            )
            agent = StudentAgent(
                identity=identity,
                llm_gateway=llm_gateway,
                level=level,
                gpa=3.0 + (idx % 10) / 10,
                initial_memories=[
                    f"I am a {level} student in {dept} at {uni_name}.",
                ],
            )
            agents.append(agent)
            idx += 1

    # Staff
    staff_cfg = agents_config.get("staff", {})
    staff_count = staff_cfg.get("count", 0)
    staff_types = staff_cfg.get("types", ["general"])

    for i in range(staff_count):
        stype = staff_types[i % len(staff_types)]
        identity = AgentIdentity(
            name=f"Staff_{stype}_{i}",
            role="staff",
            persona=f"A {stype.replace('_', ' ')} at {uni_name}.",
            goals=["Support university operations efficiently"],
            traits=["organized", "helpful"],
        )
        agent = StaffAgent(
            identity=identity,
            llm_gateway=llm_gateway,
            staff_type=stype,
            initial_memories=[f"I work as {stype.replace('_', ' ')} at {uni_name}."],
        )
        agents.append(agent)

    # IT Staff
    it_cfg = agents_config.get("it_staff", {})
    it_count = it_cfg.get("count", 0)
    it_specs = it_cfg.get("specializations", ["general"])

    for i in range(it_count):
        spec = it_specs[i % len(it_specs)]
        identity = AgentIdentity(
            name=f"IT_{spec}_{i}",
            role="it_staff",
            persona=f"An IT specialist ({spec.replace('_', ' ')}) at {uni_name}.",
            goals=["Maintain reliable IT infrastructure", "Support research computing"],
            traits=["technical", "responsive"],
        )
        agent = ITStaffAgent(
            identity=identity,
            llm_gateway=llm_gateway,
            specialization=spec,
            initial_memories=[f"I manage {spec.replace('_', ' ')} systems at {uni_name}."],
        )
        agents.append(agent)

    # Management
    mgmt_cfg = agents_config.get("management", {})
    mgmt_count = mgmt_cfg.get("count", 0)
    mgmt_roles = mgmt_cfg.get("roles", ["department_head"])
    budget_pool = university_config.get("resources", {}).get("research_funding_pool", 10000000)

    for i in range(mgmt_count):
        role = mgmt_roles[i % len(mgmt_roles)]
        budget = budget_pool / max(mgmt_count, 1)
        identity = AgentIdentity(
            name=f"Mgmt_{role}_{i}",
            role="management",
            persona=(
                f"A {role.replace('_', ' ')} at {uni_name}. "
                f"Responsible for strategic decisions and resource allocation."
            ),
            goals=[
                f"Optimize university {university_config.get('success_metric', 'performance')}",
                "Attract and retain top talent",
                "Manage resources effectively",
            ],
            traits=["strategic", "decisive"],
            seniority=20,
        )
        agent = ManagementAgent(
            identity=identity,
            llm_gateway=llm_gateway,
            management_role=role,
            budget_authority=budget,
            initial_memories=[
                f"I serve as {role.replace('_', ' ')} at {uni_name}.",
                f"Our primary success metric is {university_config.get('success_metric', 'excellence')}.",
            ],
        )
        agents.append(agent)

    return agents
