'use client';

import { CAMPUS_BUILDINGS } from './constants';
import Building from './Building';

export default function Buildings() {
  return (
    <group>
      {CAMPUS_BUILDINGS.map((b) => (
        <Building key={b.id} building={b} />
      ))}
    </group>
  );
}
