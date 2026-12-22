import React from 'react';
import CountUp from './CountUp';

export default function StatCard({
  title,
  value,
  suffix = '',
  subtitle,
  icon: Icon,
  doodle = null,
  className = '',
}) {
  const isNum = typeof value === 'number';
  return (
    <div className={`paper-slip p-5 space-y-2 ${className}`}>
      <div className="flex items-start justify-between gap-2">
        <p className="font-mono text-[11px] uppercase tracking-wider text-ink-muted leading-snug">{title}</p>
        {doodle ? (
          <div className="shrink-0 -mt-1 -mr-1" aria-hidden="true">{doodle}</div>
        ) : (
          Icon && <Icon size={18} weight="regular" className="text-ink-muted shrink-0" aria-hidden="true" />
        )}
      </div>
      <p className="font-heading text-4xl font-bold text-ink tabular-nums leading-none">
        {isNum ? <CountUp value={value} suffix={suffix} /> : value}
      </p>
      {subtitle && <p className="text-xs text-ink-muted">{subtitle}</p>}
    </div>
  );
}
