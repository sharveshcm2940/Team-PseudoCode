import React from 'react';

export default function Card({ children, className = '', header, footer, interactive = false, ...props }) {
  return (
    <div
      className={`bg-white rounded-2xl border border-slate-200/80 shadow-card overflow-hidden ${interactive ? 'transition-all duration-200 hover:shadow-lift hover:-translate-y-0.5 hover:border-slate-300' : ''} ${className}`}
      {...props}
    >
      {header && <div className="px-5 py-4 border-b border-slate-100 bg-slate-50/60">{header}</div>}
      <div className="p-5">{children}</div>
      {footer && <div className="px-5 py-3 border-t border-slate-100 bg-slate-50/80">{footer}</div>}
    </div>
  );
}
