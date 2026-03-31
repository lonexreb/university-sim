'use client';

interface HUDProps {
  step: number;
  phase: string;
  simDate: string;
  agentCount: number;
  connected: boolean;
}

export default function HUD({ step, phase, simDate, agentCount, connected }: HUDProps) {
  return (
    <div style={{
      position: 'absolute',
      bottom: 0,
      left: 0,
      right: 0,
      height: '36px',
      background: 'rgba(10, 25, 47, 0.9)',
      borderTop: '1px solid rgba(0, 229, 255, 0.3)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      gap: '24px',
      fontFamily: 'monospace',
      fontSize: '12px',
      color: '#b0c4de',
      zIndex: 20,
    }}>
      <span>
        <span style={{ color: connected ? '#39ff14' : '#ff3232' }}>
          {connected ? '\u25CF' : '\u25CB'}
        </span>
        {' '}{connected ? 'LIVE' : 'OFFLINE'}
      </span>
      <span>Step <span style={{ color: '#00e5ff' }}>{step}</span></span>
      <span>Phase <span style={{ color: '#ffd700' }}>{phase.replace('_', ' ')}</span></span>
      {simDate && <span>Date <span style={{ color: '#00ff88' }}>{simDate.slice(0, 10)}</span></span>}
      <span>Agents <span style={{ color: '#bb86fc' }}>{agentCount}</span></span>
    </div>
  );
}
