import React from 'react';
import { NotebookDoodle } from './Doodles';

export default function EmptyState({ icon: Icon, title, children, action }) {
  return (
    <div className="paper-slip-muted p-8 text-left space-y-3">
      {Icon ? (
        <Icon size={28} weight="regular" className="text-ink" aria-hidden="true" />
      ) : (
        <NotebookDoodle size={52} />
      )}
      <h2 className="font-heading text-xl font-semibold text-ink">{title}</h2>
      {children && <p className="text-base text-ink-muted max-w-md leading-relaxed">{children}</p>}
      {action && <div className="pt-2">{action}</div>}
    </div>
  );
}
