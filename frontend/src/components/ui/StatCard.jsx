import React from 'react';

export default function StatCard({ title, value, subtitle, icon: Icon, trend, className = '' }) {
  return (
    <div className={`p-5 rounded-2xl border border-slate-200/80 bg-white shadow-card ${className}`}>
      <div className="flex items-center gap-3">
        {Icon && (
          <div className="p-2 rounded-xl bg-brand-50 text-brand-700 ring-1 ring-inset ring-brand-100">
            <Icon className="w-4 h-4" aria-hidden="true" />
          </div>
        )}
        <p className="text-xs font-medium text-slate-600">{title}</p>
      </div>
      <div className="mt-3 flex items-baseline gap-2">
        <p className="text-3xl font-semibold tracking-tight text-slate-900 tabular-nums">{value}</p>
        {trend && <span className="text-xs font-medium text-emerald-700">{trend}</span>}
      </div>
      {subtitle && <p className="mt-1 text-xs text-slate-500">{subtitle}</p>}
    </div>
  );
}
