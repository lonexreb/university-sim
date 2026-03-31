'use client';

import { useState } from 'react';
import type { CharacterProps } from './VoxelCharacter';
import { ROLE_COLORS } from './constants';

interface SidePanelProps {
  selectedCharacter: CharacterProps | null;
  characters: CharacterProps[];
  simId: string | null;
  onStartSimulation: (universityType: string, provider: string, numSteps: number) => void;
  onAdmit: (data: AdmissionData) => void;
}

export interface AdmissionData {
  name: string;
  persona: string;
  goals: string[];
  traits: string[];
  department: string;
  application_type: string;
}

export default function SidePanel({
  selectedCharacter,
  characters,
  simId,
  onStartSimulation,
  onAdmit,
}: SidePanelProps) {
  const [tab, setTab] = useState<'inspector' | 'admission' | 'controls'>('controls');

  return (
    <div style={{
      position: 'absolute',
      top: 0,
      right: 0,
      width: '300px',
      height: 'calc(100% - 36px)',
      background: 'rgba(10, 25, 47, 0.92)',
      borderLeft: '1px solid rgba(0, 229, 255, 0.2)',
      display: 'flex',
      flexDirection: 'column',
      fontFamily: 'monospace',
      fontSize: '12px',
      color: '#b0c4de',
      zIndex: 10,
      overflow: 'hidden',
    }}>
      {/* Tab bar */}
      <div style={{
        display: 'flex',
        borderBottom: '1px solid rgba(0, 229, 255, 0.2)',
      }}>
        {(['controls', 'inspector', 'admission'] as const).map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            style={{
              flex: 1,
              padding: '8px',
              background: tab === t ? 'rgba(0, 229, 255, 0.1)' : 'transparent',
              border: 'none',
              borderBottom: tab === t ? '2px solid #00e5ff' : '2px solid transparent',
              color: tab === t ? '#00e5ff' : '#6b8aab',
              cursor: 'pointer',
              fontFamily: 'monospace',
              fontSize: '11px',
              textTransform: 'uppercase',
            }}
          >
            {t}
          </button>
        ))}
      </div>

      <div style={{ flex: 1, overflow: 'auto', padding: '12px' }}>
        {tab === 'controls' && (
          <ControlsTab simId={simId} onStart={onStartSimulation} characters={characters} />
        )}
        {tab === 'inspector' && (
          <InspectorTab character={selectedCharacter} />
        )}
        {tab === 'admission' && (
          <AdmissionTab simId={simId} onAdmit={onAdmit} />
        )}
      </div>
    </div>
  );
}

function ControlsTab({
  simId,
  onStart,
  characters,
}: {
  simId: string | null;
  onStart: (u: string, p: string, n: number) => void;
  characters: CharacterProps[];
}) {
  const [university, setUniversity] = useState('tech_school');
  const [provider, setProvider] = useState('qwen');
  const [steps, setSteps] = useState(36);

  const roleCounts = characters.reduce((acc, c) => {
    acc[c.role] = (acc[c.role] || 0) + 1;
    return acc;
  }, {} as Record<string, number>);

  return (
    <div>
      {!simId ? (
        <>
          <h3 style={{ color: '#00e5ff', margin: '0 0 12px' }}>Start Simulation</h3>
          <label style={labelStyle}>University</label>
          <select value={university} onChange={e => setUniversity(e.target.value)} style={inputStyle}>
            <option value="tech_school">Tech School</option>
            <option value="business_school">Business School</option>
            <option value="legacy_school">Legacy School</option>
            <option value="commonwealth">Commonwealth</option>
          </select>
          <label style={labelStyle}>Provider</label>
          <select value={provider} onChange={e => setProvider(e.target.value)} style={inputStyle}>
            <option value="qwen">Qwen</option>
            <option value="kimi">Kimi</option>
            <option value="gemini">Gemini</option>
            <option value="claude">Claude</option>
          </select>
          <label style={labelStyle}>Steps</label>
          <input
            type="number"
            value={steps}
            onChange={e => setSteps(Number(e.target.value))}
            min={1}
            max={216}
            style={inputStyle}
          />
          <button
            onClick={() => onStart(university, provider, steps)}
            style={{
              width: '100%',
              padding: '10px',
              marginTop: '12px',
              background: 'rgba(0, 229, 255, 0.15)',
              border: '1px solid #00e5ff',
              color: '#00e5ff',
              cursor: 'pointer',
              fontFamily: 'monospace',
              fontSize: '13px',
              borderRadius: '4px',
            }}
          >
            Launch Simulation
          </button>
        </>
      ) : (
        <>
          <h3 style={{ color: '#00e5ff', margin: '0 0 12px' }}>Simulation Running</h3>
          <p style={{ color: '#6b8aab', fontSize: '10px' }}>ID: {simId.slice(0, 8)}...</p>
        </>
      )}

      {characters.length > 0 && (
        <>
          <h3 style={{ color: '#00e5ff', margin: '16px 0 8px' }}>Agent Roster</h3>
          {Object.entries(roleCounts).map(([role, count]) => (
            <div key={role} style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
              <span style={{
                width: '10px',
                height: '10px',
                borderRadius: '2px',
                background: ROLE_COLORS[role] || '#888',
                display: 'inline-block',
              }} />
              <span>{role.replace('_', ' ')}</span>
              <span style={{ color: '#00e5ff', marginLeft: 'auto' }}>{count}</span>
            </div>
          ))}
        </>
      )}
    </div>
  );
}

function InspectorTab({ character }: { character: CharacterProps | null }) {
  if (!character) {
    return (
      <div style={{ color: '#6b8aab', textAlign: 'center', paddingTop: '40px' }}>
        Click an agent on the campus to inspect
      </div>
    );
  }

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '12px' }}>
        <span style={{
          width: '14px',
          height: '14px',
          borderRadius: '3px',
          background: character.color,
          display: 'inline-block',
        }} />
        <h3 style={{ color: '#fff', margin: 0 }}>{character.name}</h3>
      </div>

      <div style={fieldStyle}>
        <span style={fieldLabel}>Role</span>
        <span style={{ color: character.color }}>{character.role.replace('_', ' ')}</span>
      </div>
      <div style={fieldStyle}>
        <span style={fieldLabel}>Action</span>
        <span style={{ color: '#00ff88' }}>{character.currentAction.replace('_', ' ')}</span>
      </div>
      <div style={fieldStyle}>
        <span style={fieldLabel}>State</span>
        <span>{character.state}</span>
      </div>
      {character.lastMessage && (
        <div style={{ marginTop: '12px' }}>
          <span style={fieldLabel}>Last Update</span>
          <p style={{ color: '#e0f7fa', fontSize: '11px', margin: '4px 0', lineHeight: '1.4' }}>
            {character.lastMessage}
          </p>
        </div>
      )}
    </div>
  );
}

function AdmissionTab({
  simId,
  onAdmit,
}: {
  simId: string | null;
  onAdmit: (data: AdmissionData) => void;
}) {
  const [name, setName] = useState('');
  const [persona, setPersona] = useState('');
  const [type, setType] = useState('student');
  const [dept, setDept] = useState('CS');
  const [submitted, setSubmitted] = useState(false);

  if (!simId) {
    return (
      <div style={{ color: '#6b8aab', textAlign: 'center', paddingTop: '40px' }}>
        Start a simulation first to submit applications
      </div>
    );
  }

  const handleSubmit = () => {
    if (!name.trim()) return;
    onAdmit({
      name: name.trim(),
      persona: persona.trim() || `A new ${type} applicant to the university.`,
      goals: [`Gain admission as ${type}`, 'Contribute to the university community'],
      traits: ['motivated', 'eager'],
      department: dept,
      application_type: type,
    });
    setSubmitted(true);
    setName('');
    setPersona('');
    setTimeout(() => setSubmitted(false), 3000);
  };

  return (
    <div>
      <h3 style={{ color: '#00e5ff', margin: '0 0 12px' }}>Submit Application</h3>

      {submitted && (
        <div style={{
          background: 'rgba(0, 255, 136, 0.1)',
          border: '1px solid #00ff88',
          color: '#00ff88',
          padding: '8px',
          borderRadius: '4px',
          marginBottom: '12px',
          textAlign: 'center',
        }}>
          Application submitted! Watch the gate...
        </div>
      )}

      <label style={labelStyle}>Name</label>
      <input
        value={name}
        onChange={e => setName(e.target.value)}
        placeholder="Applicant name"
        style={inputStyle}
      />

      <label style={labelStyle}>Persona (optional)</label>
      <textarea
        value={persona}
        onChange={e => setPersona(e.target.value)}
        placeholder="Brief description..."
        rows={2}
        style={{ ...inputStyle, resize: 'vertical' }}
      />

      <label style={labelStyle}>Application Type</label>
      <select value={type} onChange={e => setType(e.target.value)} style={inputStyle}>
        <option value="student">Student</option>
        <option value="faculty">Faculty</option>
        <option value="staff">Staff</option>
      </select>

      <label style={labelStyle}>Department</label>
      <select value={dept} onChange={e => setDept(e.target.value)} style={inputStyle}>
        <option value="CS">Computer Science</option>
        <option value="Math">Mathematics</option>
        <option value="Physics">Physics</option>
        <option value="Engineering">Engineering</option>
        <option value="Biology">Biology</option>
      </select>

      <button onClick={handleSubmit} style={{
        width: '100%',
        padding: '10px',
        marginTop: '12px',
        background: 'rgba(187, 134, 252, 0.15)',
        border: '1px solid #bb86fc',
        color: '#bb86fc',
        cursor: 'pointer',
        fontFamily: 'monospace',
        fontSize: '13px',
        borderRadius: '4px',
      }}>
        Submit Application
      </button>
    </div>
  );
}

const labelStyle: React.CSSProperties = {
  display: 'block',
  color: '#6b8aab',
  fontSize: '10px',
  textTransform: 'uppercase',
  marginTop: '10px',
  marginBottom: '4px',
};

const inputStyle: React.CSSProperties = {
  width: '100%',
  padding: '6px 8px',
  background: 'rgba(255, 255, 255, 0.05)',
  border: '1px solid rgba(0, 229, 255, 0.2)',
  borderRadius: '3px',
  color: '#fff',
  fontFamily: 'monospace',
  fontSize: '12px',
  boxSizing: 'border-box',
};

const fieldStyle: React.CSSProperties = {
  display: 'flex',
  justifyContent: 'space-between',
  padding: '4px 0',
  borderBottom: '1px solid rgba(255, 255, 255, 0.05)',
};

const fieldLabel: React.CSSProperties = {
  color: '#6b8aab',
  fontSize: '11px',
};
