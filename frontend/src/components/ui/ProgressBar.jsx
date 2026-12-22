import React from 'react';

export default function ProgressBar({ value = 0, label, showPercentage = true, height = 'h-2', className = '' }) {
  const v = Math.min(100, Math.max(0, value));
  const fill = v >= 80 ? 'bg-margin-green' : 'bg-highlighter';
  return (
    <div className={`space-y-1.5 ${className}`}>
      {(label || showPercentage) && (
        <div className="flex items-baseline justify-between gap-3 text-xs">
          {label && <span className="font-medium text-ink">{label}</span>}
          {showPercentage && (
            <span className="font-mono font-medium text-ink tabular-nums">{v.toFixed(0)}%</span>
          )}
        </div>
      )}
      <div
        role="progressbar"
        aria-valuenow={Math.round(v)}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label={label || 'Progress'}
        className={`w-full bg-paper-muted border-[1.5px] border-ink rounded-[3px] overflow-hidden ${height}`}
      >
        <div
          className={`h-full ${fill} transition-all duration-[var(--duration-normal)] ease-out`}
          style={{ width: `${v}%` }}
        />
      </div>
    </div>
  );
}
