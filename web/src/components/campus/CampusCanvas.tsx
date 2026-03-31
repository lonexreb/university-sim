'use client';

import { useState, useCallback } from 'react';
import { Canvas } from '@react-three/fiber';
import CampusScene from './CampusScene';
import SidePanel from './SidePanel';
import HUD from './HUD';
import { useCharacterManager } from './CharacterManager';
import { useSimulationSocket } from '@/hooks/useSimulationSocket';
import { simulationsApi } from '@/lib/api';
import type { AdmissionData } from './SidePanel';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export default function CampusCanvas() {
  const [simId, setSimId] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const { events, connected } = useSimulationSocket({
    simId,
    maxEvents: 2000,
  });

  const { characters, simInfo } = useCharacterManager(
    events as Array<{ event_type: string; step?: number; data?: Record<string, unknown> }>
  );

  const selectedCharacter = characters.find(c => c.id === selectedId) || null;

  const handleStartSimulation = useCallback(async (
    universityType: string,
    provider: string,
    numSteps: number,
  ) => {
    try {
      const run = await simulationsApi.create({
        university_type: universityType,
        provider,
        num_steps: numSteps,
        inject_agent_ids: [],
      });
      setSimId(run.id);
    } catch (err) {
      console.error('Failed to start simulation:', err);
    }
  }, []);

  const handleAdmit = useCallback(async (data: AdmissionData) => {
    if (!simId) return;
    try {
      await fetch(`${API_URL}/api/simulations/${simId}/admit`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data),
      });
    } catch (err) {
      console.error('Failed to submit admission:', err);
    }
  }, [simId]);

  return (
    <div style={{ position: 'relative', width: '100vw', height: '100vh', overflow: 'hidden' }}>
      {/* 3D Canvas */}
      <Canvas
        shadows
        camera={{
          position: [0, 50, 40],
          fov: 45,
          near: 0.1,
          far: 200,
        }}
        style={{ background: '#0a192f' }}
        onClick={() => setSelectedId(null)}
      >
        <CampusScene
          characters={characters}
          selectedId={selectedId}
          onSelectCharacter={setSelectedId}
        />
      </Canvas>

      {/* Side Panel */}
      <SidePanel
        selectedCharacter={selectedCharacter}
        characters={characters}
        simId={simId}
        onStartSimulation={handleStartSimulation}
        onAdmit={handleAdmit}
      />

      {/* Bottom HUD */}
      <HUD
        step={simInfo.step}
        phase={simInfo.phase}
        simDate={simInfo.simDate}
        agentCount={simInfo.agentCount}
        connected={connected}
      />
    </div>
  );
}
