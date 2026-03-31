'use client';

import { Html } from '@react-three/drei';
import type { BuildingDef } from './constants';

interface BuildingProps {
  building: BuildingDef;
}

export default function Building({ building }: BuildingProps) {
  const { pos, size, color, label } = building;
  const [w, h, d] = size;

  return (
    <group position={[pos[0], pos[1] + h / 2, pos[2]]}>
      {/* Main structure */}
      <mesh castShadow receiveShadow>
        <boxGeometry args={[w, h, d]} />
        <meshStandardMaterial color={color} />
      </mesh>

      {/* Roof (slightly darker, slightly larger) */}
      <mesh position={[0, h / 2 + 0.15, 0]} castShadow>
        <boxGeometry args={[w + 0.3, 0.3, d + 0.3]} />
        <meshStandardMaterial color={color} toneMapped={false} />
      </mesh>

      {/* Door */}
      <mesh position={[0, -h / 2 + 0.75, d / 2 + 0.01]}>
        <boxGeometry args={[1.2, 1.5, 0.05]} />
        <meshStandardMaterial color="#4a3728" />
      </mesh>

      {/* Windows (front face) */}
      {Array.from({ length: Math.floor(w / 3) }).map((_, i) => (
        <mesh key={`win-${i}`} position={[-w / 2 + 1.5 + i * 3, 0.3, d / 2 + 0.01]}>
          <boxGeometry args={[1, 0.8, 0.05]} />
          <meshStandardMaterial color="#87ceeb" emissive="#87ceeb" emissiveIntensity={0.2} />
        </mesh>
      ))}

      {/* Label */}
      <Html
        position={[0, h / 2 + 1.5, 0]}
        center
        distanceFactor={40}
        style={{ pointerEvents: 'none' }}
      >
        <div style={{
          background: 'rgba(10, 25, 47, 0.85)',
          color: '#00e5ff',
          padding: '2px 8px',
          borderRadius: '4px',
          fontSize: '11px',
          fontFamily: 'monospace',
          whiteSpace: 'nowrap',
          border: '1px solid rgba(0, 229, 255, 0.3)',
        }}>
          {label}
        </div>
      </Html>
    </group>
  );
}
