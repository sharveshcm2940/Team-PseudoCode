import React from 'react';

export default function PageHeader({ icon: Icon, title, description, meta, actions, className = '' }) {
  return (
    <header className={`flex flex-col sm:flex-row sm:items-end justify-between gap-5 pb-6 ink-rule-b ${className}`}>
      <div className="min-w-0 space-y-1.5">
        {meta && <p className="font-mono text-xs text-ink-muted tracking-wide">{meta}</p>}
        <div className="flex items-center gap-2.5">
          {Icon && <Icon size={22} weight="regular" className="text-ink shrink-0" aria-hidden="true" />}
          <h1 className="font-heading text-3xl sm:text-4xl font-bold text-ink leading-tight">
            {title}
          </h1>
        </div>
        {description && (
          <p className="text-base text-ink-muted max-w-2xl leading-relaxed pt-1">{description}</p>
        )}
      </div>
      {actions && <div className="flex items-center gap-2 shrink-0">{actions}</div>}
    </header>
  );
}
