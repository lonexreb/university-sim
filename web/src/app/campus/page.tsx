'use client';

import dynamic from 'next/dynamic';

const CampusCanvas = dynamic(
  () => import('@/components/campus/CampusCanvas'),
  { ssr: false }
);

export default function CampusPage() {
  return <CampusCanvas />;
}
