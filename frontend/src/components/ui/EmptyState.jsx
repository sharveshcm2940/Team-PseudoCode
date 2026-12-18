import React from 'react';

export default function EmptyState({ icon: Icon, title, children, action }) {
  return (
    <div className="text-center py-12 px-6 rounded-2xl border border-dashed border-slate-300 bg-white/60">
      {Icon && <Icon className="w-8 h-8 mx-auto text-slate-400" aria-hidden="true" />}
      <h2 className="mt-3 text-sm font-semibold text-slate-800">{title}</h2>
      {children && <p className="mt-1 text-xs text-slate-600 max-w-sm mx-auto">{children}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}
