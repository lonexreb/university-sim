'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import { ROLE_COLORS, getActionPosition } from './constants';
import type { CharacterProps } from './VoxelCharacter';

export interface SimulationEvent {
  event_type: string;
  step?: number;
  data?: Record<string, unknown>;
}

interface CharacterManagerResult {
  characters: CharacterProps[];
  simInfo: {
    step: number;
    phase: string;
    simDate: string;
    agentCount: number;
  };
}

export function useCharacterManager(events: SimulationEvent[]): CharacterManagerResult {
  const agentsRef = useRef<Map<string, CharacterProps>>(new Map());
  const [characters, setCharacters] = useState<CharacterProps[]>([]);
  const [simInfo, setSimInfo] = useState({
    step: 0,
    phase: 'waiting',
    simDate: '',
    agentCount: 0,
  });

  const processEvent = useCallback((event: SimulationEvent) => {
    const agents = agentsRef.current;

    switch (event.event_type) {
      case 'simulation_start': {
        agents.clear();
        const numAgents = (event.data?.num_agents as number) || 0;
        // Initial agents will be populated by agent_act events
        setSimInfo(prev => ({
          ...prev,
          agentCount: numAgents,
          phase: 'starting',
        }));
        break;
      }

      case 'step_start': {
        const step = event.step ?? 0;
        const phase = (event.data?.phase as string) || 'unknown';
        const simDate = (event.data?.sim_date as string) || '';
        setSimInfo(prev => ({ ...prev, step, phase, simDate }));

        // Clear speech bubbles on new step
        for (const [id, agent] of agents) {
          agents.set(id, { ...agent, lastMessage: null, state: 'idle' });
        }
        break;
      }

      case 'agent_act': {
        const actions = (event.data?.actions as Record<string, string>) || {};
        for (const [agentId, action] of Object.entries(actions)) {
          const existing = agents.get(agentId);
          const pos = getActionPosition(action);
          if (existing) {
            agents.set(agentId, {
              ...existing,
              targetPosition: pos,
              currentAction: action,
              state: 'walking',
            });
          } else {
            // First time seeing this agent — infer role from action
            const role = inferRole(action);
            agents.set(agentId, {
              id: agentId,
              name: agentId.slice(0, 12),
              role,
              color: ROLE_COLORS[role] || '#888',
              position: getActionPosition('continue_work'),
              targetPosition: pos,
              currentAction: action,
              lastMessage: null,
              state: 'walking',
            });
          }
        }
        setSimInfo(prev => ({ ...prev, agentCount: agents.size }));
        break;
      }

      case 'gm_resolve': {
        const outcomes = (event.data?.outcomes as Array<{
          agent_id: string;
          action: string;
          success: boolean;
          narrative: string;
        }>) || [];

        for (const outcome of outcomes) {
          const existing = agents.get(outcome.agent_id);
          if (existing) {
            agents.set(outcome.agent_id, {
              ...existing,
              state: 'working',
              lastMessage: outcome.narrative,
            });
          }
        }
        break;
      }

      case 'agent_inject': {
        const agentId = (event.data?.agent_id as string) || '';
        const name = (event.data?.name as string) || agentId.slice(0, 12);
        const role = (event.data?.role as string) || 'applicant';
        if (agentId) {
          agents.set(agentId, {
            id: agentId,
            name,
            role,
            color: ROLE_COLORS[role] || ROLE_COLORS.applicant,
            position: [0, 0.5, -30], // Start at gate
            targetPosition: getActionPosition('visit_campus'),
            currentAction: 'visit_campus',
            lastMessage: 'Arriving on campus...',
            state: 'walking',
          });
          setSimInfo(prev => ({ ...prev, agentCount: agents.size }));
        }
        break;
      }

      case 'admission_decision': {
        const applicantId = (event.data?.applicant_id as string) || '';
        const decision = (event.data?.decision as string) || '';
        const existing = agents.get(applicantId);
        if (existing) {
          if (decision === 'admitted') {
            agents.set(applicantId, {
              ...existing,
              color: ROLE_COLORS[existing.role === 'applicant' ? 'student' : existing.role],
              lastMessage: 'Admitted!',
              targetPosition: getActionPosition('socialize'),
              state: 'walking',
            });
          } else {
            agents.set(applicantId, {
              ...existing,
              lastMessage: 'Application rejected',
              targetPosition: [0, 0.5, -35], // Walk away from gate
              state: 'walking',
            });
            // Remove after delay
            setTimeout(() => {
              agents.delete(applicantId);
              setCharacters(Array.from(agents.values()));
            }, 5000);
          }
        }
        break;
      }
    }

    setCharacters(Array.from(agents.values()));
  }, []);

  // Process new events
  const processedCount = useRef(0);
  useEffect(() => {
    const newEvents = events.slice(processedCount.current);
    for (const event of newEvents) {
      processEvent(event);
    }
    processedCount.current = events.length;
  }, [events, processEvent]);

  return { characters, simInfo };
}

function inferRole(action: string): string {
  const professorActions = new Set([
    'write_paper', 'submit_grant', 'teach_class', 'advise_student',
    'review_paper', 'attend_conference', 'recruit_student', 'file_patent',
  ]);
  const studentActions = new Set([
    'attend_class', 'study', 'do_research', 'meet_advisor', 'join_club',
    'submit_assignment', 'write_thesis', 'apply_for_internship', 'attend_seminar',
  ]);
  const staffActions = new Set([
    'process_paperwork', 'coordinate_event', 'manage_lab', 'assist_faculty',
    'manage_grants', 'order_supplies', 'handle_student_inquiry',
  ]);
  const itActions = new Set([
    'resolve_ticket', 'maintain_systems', 'deploy_software',
    'manage_hpc_cluster', 'security_audit', 'backup_data',
  ]);
  const mgmtActions = new Set([
    'allocate_budget', 'hire_faculty', 'approve_program', 'set_policy',
    'fundraise', 'strategic_planning', 'handle_crisis', 'review_application',
  ]);

  if (professorActions.has(action)) return 'professor';
  if (studentActions.has(action)) return 'student';
  if (staffActions.has(action)) return 'staff';
  if (itActions.has(action)) return 'it_staff';
  if (mgmtActions.has(action)) return 'management';
  return 'student'; // default
}
