import React from 'react';

/** Consistent page title block: optional icon, title, description, and a right-aligned action slot. */
export default function PageHeader({ icon: Icon, title, description, meta, actions, className = '' }) {
  return (
    <header className={`flex flex-col sm:flex-row sm:items-end justify-between gap-4 ${className}`}>
      <div className="min-w-0">
        <div className="flex items-center gap-3">
          {Icon && (
            <span className="p-2 rounded-xl bg-brand-50 text-brand-700 ring-1 ring-inset ring-brand-100">
              <Icon className="w-5 h-5" aria-hidden="true" />
            </span>
          )}
          <h1 className="text-2xl font-semibold text-slate-900">{title}</h1>
        </div>
        {description && <p className="mt-2 text-sm text-slate-600 max-w-2xl leading-relaxed">{description}</p>}
        {meta && <p className="mt-1 text-2xs text-slate-500 font-mono">{meta}</p>}
      </div>
      {actions && <div className="flex items-center gap-2 shrink-0">{actions}</div>}
    </header>
  );
}
