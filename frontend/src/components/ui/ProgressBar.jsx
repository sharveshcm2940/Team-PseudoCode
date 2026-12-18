import React from 'react';

export default function ProgressBar({ value = 0, label, showPercentage = true, height = 'h-2', className = '' }) {
  const v = Math.min(100, Math.max(0, value));
  const color = v >= 80 ? 'from-emerald-500 to-emerald-600' : v >= 50 ? 'from-brand-500 to-brand-700' : v >= 25 ? 'from-amber-400 to-amber-500' : 'from-slate-400 to-slate-500';
  return (
    <div className={`space-y-1.5 ${className}`}>
      {(label || showPercentage) && (
        <div className="flex items-center justify-between gap-3 text-xs">
          {label && <span className="font-medium text-slate-700">{label}</span>}
          {showPercentage && <span className="font-mono text-slate-600 tabular-nums">{v.toFixed(0)}%</span>}
        </div>
      )}
      <div
        role="progressbar"
        aria-valuenow={Math.round(v)}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label={label || 'Progress'}
        className={`w-full bg-slate-200/70 rounded-full overflow-hidden ${height}`}
      >
        <div className={`${height} bg-gradient-to-r ${color} rounded-full transition-all duration-700 ease-out`} style={{ width: `${v}%` }} />
      </div>
    </div>
  );
}
