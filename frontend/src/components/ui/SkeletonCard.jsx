import React from 'react';

export default function SkeletonCard({ className = '', lines = 2 }) {
  return (
    <div aria-hidden="true" className={`paper-slip-muted p-5 space-y-3 ${className}`}>
      <div className="h-3.5 w-24 campus-skeleton bg-paper-card" />
      <div className="h-7 w-2/3 campus-skeleton bg-paper-card" />
      {Array.from({ length: lines }).map((_, i) => (
        <div
          key={i}
          className={`h-3 campus-skeleton bg-paper-card ${i === lines - 1 ? 'w-4/5' : 'w-full'}`}
        />
      ))}
    </div>
  );
}
