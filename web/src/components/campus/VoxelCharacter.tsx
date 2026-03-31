'use client';

import { useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import { Html } from '@react-three/drei';
import * as THREE from 'three';

export interface CharacterProps {
  id: string;
  name: string;
  role: string;
  color: string;
  position: [number, number, number];
  targetPosition: [number, number, number];
  currentAction: string;
  lastMessage: string | null;
  state: 'idle' | 'walking' | 'talking' | 'working';
  selected?: boolean;
  onClick?: () => void;
}

const MOVE_SPEED = 5;

export default function VoxelCharacter({
  name,
  role,
  color,
  position,
  targetPosition,
  currentAction,
  lastMessage,
  state,
  selected,
  onClick,
}: CharacterProps) {
  const groupRef = useRef<THREE.Group>(null!);
  const leftLegRef = useRef<THREE.Mesh>(null!);
  const rightLegRef = useRef<THREE.Mesh>(null!);
  const leftArmRef = useRef<THREE.Mesh>(null!);
  const rightArmRef = useRef<THREE.Mesh>(null!);

  useFrame((_, delta) => {
    if (!groupRef.current) return;

    const pos = groupRef.current.position;
    const [tx, ty, tz] = targetPosition;
    const dx = tx - pos.x;
    const dz = tz - pos.z;
    const dist = Math.sqrt(dx * dx + dz * dz);

    if (dist > 0.3) {
      // Move toward target
      const step = Math.min(MOVE_SPEED * delta, dist);
      pos.x += (dx / dist) * step;
      pos.z += (dz / dist) * step;

      // Face direction of movement
      groupRef.current.rotation.y = Math.atan2(dx, dz);

      // Animate legs and arms (walking)
      const swing = Math.sin(Date.now() * 0.01) * 0.6;
      if (leftLegRef.current) leftLegRef.current.rotation.x = swing;
      if (rightLegRef.current) rightLegRef.current.rotation.x = -swing;
      if (leftArmRef.current) leftArmRef.current.rotation.x = -swing;
      if (rightArmRef.current) rightArmRef.current.rotation.x = swing;
    } else {
      // Idle bob
      pos.y = position[1] + Math.sin(Date.now() * 0.002) * 0.05;

      // Reset limbs
      if (leftLegRef.current) leftLegRef.current.rotation.x = 0;
      if (rightLegRef.current) rightLegRef.current.rotation.x = 0;
      if (leftArmRef.current) leftArmRef.current.rotation.x = 0;
      if (rightArmRef.current) rightArmRef.current.rotation.x = 0;
    }
  });

  return (
    <group
      ref={groupRef}
      position={position}
      onClick={(e) => {
        e.stopPropagation();
        onClick?.();
      }}
    >
      {/* Head */}
      <mesh position={[0, 2.2, 0]} castShadow>
        <boxGeometry args={[0.8, 0.8, 0.8]} />
        <meshStandardMaterial color={color} />
      </mesh>

      {/* Eyes (front face) */}
      <mesh position={[-0.15, 2.25, 0.41]}>
        <boxGeometry args={[0.15, 0.1, 0.02]} />
        <meshStandardMaterial color="#111111" />
      </mesh>
      <mesh position={[0.15, 2.25, 0.41]}>
        <boxGeometry args={[0.15, 0.1, 0.02]} />
        <meshStandardMaterial color="#111111" />
      </mesh>

      {/* Body */}
      <mesh position={[0, 1.35, 0]} castShadow>
        <boxGeometry args={[0.7, 1, 0.5]} />
        <meshStandardMaterial color={color} />
      </mesh>

      {/* Left Arm */}
      <mesh ref={leftArmRef} position={[-0.55, 1.5, 0]} castShadow>
        <boxGeometry args={[0.25, 0.9, 0.25]} />
        <meshStandardMaterial color={color} />
      </mesh>

      {/* Right Arm */}
      <mesh ref={rightArmRef} position={[0.55, 1.5, 0]} castShadow>
        <boxGeometry args={[0.25, 0.9, 0.25]} />
        <meshStandardMaterial color={color} />
      </mesh>

      {/* Left Leg */}
      <mesh ref={leftLegRef} position={[-0.2, 0.45, 0]} castShadow>
        <boxGeometry args={[0.3, 0.8, 0.3]} />
        <meshStandardMaterial color={darken(color, 0.3)} />
      </mesh>

      {/* Right Leg */}
      <mesh ref={rightLegRef} position={[0.2, 0.45, 0]} castShadow>
        <boxGeometry args={[0.3, 0.8, 0.3]} />
        <meshStandardMaterial color={darken(color, 0.3)} />
      </mesh>

      {/* Selection ring */}
      {selected && (
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.05, 0]}>
          <ringGeometry args={[0.8, 1, 16]} />
          <meshBasicMaterial color="#00e5ff" transparent opacity={0.7} side={THREE.DoubleSide} />
        </mesh>
      )}

      {/* Name label */}
      <Html position={[0, 3, 0]} center distanceFactor={30} style={{ pointerEvents: 'none' }}>
        <div style={{
          background: 'rgba(10, 25, 47, 0.8)',
          color: '#fff',
          padding: '1px 6px',
          borderRadius: '3px',
          fontSize: '9px',
          fontFamily: 'monospace',
          whiteSpace: 'nowrap',
          border: selected ? '1px solid #00e5ff' : '1px solid rgba(255,255,255,0.2)',
        }}>
          {name}
        </div>
      </Html>

      {/* Speech bubble */}
      {lastMessage && (
        <Html position={[0, 3.8, 0]} center distanceFactor={25} style={{ pointerEvents: 'none' }}>
          <div style={{
            background: 'rgba(0, 229, 255, 0.15)',
            color: '#e0f7fa',
            padding: '4px 8px',
            borderRadius: '6px',
            fontSize: '9px',
            fontFamily: 'monospace',
            maxWidth: '120px',
            textAlign: 'center',
            border: '1px solid rgba(0, 229, 255, 0.4)',
            backdropFilter: 'blur(4px)',
          }}>
            {lastMessage.length > 60 ? lastMessage.slice(0, 57) + '...' : lastMessage}
          </div>
        </Html>
      )}
    </group>
  );
}

function darken(hex: string, amount: number): string {
  const num = parseInt(hex.replace('#', ''), 16);
  const r = Math.max(0, ((num >> 16) & 0xff) * (1 - amount));
  const g = Math.max(0, ((num >> 8) & 0xff) * (1 - amount));
  const b = Math.max(0, (num & 0xff) * (1 - amount));
  return `#${((r << 16) | (g << 8) | b).toString(16).padStart(6, '0')}`;
}
