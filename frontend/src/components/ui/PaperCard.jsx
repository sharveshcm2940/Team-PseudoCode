import React from 'react';

export default function PaperCard({
  children,
  muted = false,
  className = '',
  header,
  footer,
  ...props
}) {
  return (
    <div
      className={`${muted ? 'paper-slip-muted' : 'paper-slip'} overflow-hidden ${className}`}
      {...props}
    >
      {header && <div className="px-5 py-3 ink-rule-b bg-paper-muted">{header}</div>}
      <div className="p-5">{children}</div>
      {footer && <div className="px-5 py-3 ink-rule-t bg-paper-muted">{footer}</div>}
    </div>
  );
}
