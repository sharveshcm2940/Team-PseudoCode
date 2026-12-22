import React from 'react';
import SkeletonCard from './SkeletonCard';

export function Skeleton({ className = '' }) {
  return <div aria-hidden="true" className={`campus-skeleton ${className}`} />;
}

/** Loading placeholder that announces itself to screen readers. */
export function PageSkeleton({ label = 'Loading', cards = 4 }) {
  return (
    <div role="status" aria-live="polite" className="space-y-6">
      <span className="sr-only">{label}...</span>
      <Skeleton className="h-10 w-72" />
      <Skeleton className="h-5 w-96 max-w-full" />
      {cards > 0 && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          {Array.from({ length: cards }).map((_, i) => (
            <SkeletonCard key={i} lines={1} />
          ))}
        </div>
      )}
      <SkeletonCard lines={4} />
    </div>
  );
}
