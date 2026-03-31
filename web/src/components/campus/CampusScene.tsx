'use client';

import { OrbitControls } from '@react-three/drei';
import Ground from './Ground';
import Buildings from './Buildings';
import VoxelCharacter from './VoxelCharacter';
import type { CharacterProps } from './VoxelCharacter';

interface CampusSceneProps {
  characters: CharacterProps[];
  selectedId: string | null;
  onSelectCharacter: (id: string | null) => void;
}

export default function CampusScene({ characters, selectedId, onSelectCharacter }: CampusSceneProps) {
  return (
    <>
      {/* Lighting */}
      <ambientLight intensity={0.4} />
      <directionalLight
        position={[30, 40, 20]}
        intensity={1.2}
        castShadow
        shadow-mapSize-width={2048}
        shadow-mapSize-height={2048}
        shadow-camera-left={-50}
        shadow-camera-right={50}
        shadow-camera-top={50}
        shadow-camera-bottom={-50}
      />
      <directionalLight position={[-20, 20, -10]} intensity={0.3} />

      {/* Sky color */}
      <color attach="background" args={['#1a2a3a']} />
      <fog attach="fog" args={['#1a2a3a', 60, 120]} />

      {/* Camera controls */}
      <OrbitControls
        makeDefault
        enablePan
        enableZoom
        enableRotate
        minPolarAngle={0.2}
        maxPolarAngle={Math.PI / 2.5}
        minDistance={15}
        maxDistance={80}
        target={[0, 0, 0]}
      />

      {/* World */}
      <Ground />
      <Buildings />

      {/* Paths (simple lines between key buildings) */}
      <PathLines />

      {/* Characters */}
      {characters.map((char) => (
        <VoxelCharacter
          key={char.id}
          {...char}
          selected={char.id === selectedId}
          onClick={() => onSelectCharacter(char.id === selectedId ? null : char.id)}
        />
      ))}
    </>
  );
}

function PathLines() {
  // Simple path network as flat rectangles
  const paths: Array<{ from: [number, number]; to: [number, number] }> = [
    // Main vertical path
    { from: [0, -28], to: [0, 22] },
    // Horizontal paths
    { from: [-20, -20], to: [20, -20] },
    { from: [-20, -5], to: [20, -5] },
    { from: [-20, 0], to: [20, 0] },
    { from: [-20, 10], to: [20, 10] },
    { from: [-20, 20], to: [20, 20] },
    // Cross paths
    { from: [-15, -28], to: [-15, 22] },
    { from: [10, -28], to: [10, 22] },
  ];

  return (
    <group>
      {paths.map((p, i) => {
        const dx = p.to[0] - p.from[0];
        const dz = p.to[1] - p.from[1];
        const length = Math.sqrt(dx * dx + dz * dz);
        const cx = (p.from[0] + p.to[0]) / 2;
        const cz = (p.from[1] + p.to[1]) / 2;
        const angle = Math.atan2(dx, dz);

        return (
          <mesh key={i} position={[cx, 0.01, cz]} rotation={[-Math.PI / 2, 0, angle]}>
            <planeGeometry args={[1.2, length]} />
            <meshStandardMaterial color="#8b8070" />
          </mesh>
        );
      })}
    </group>
  );
}
