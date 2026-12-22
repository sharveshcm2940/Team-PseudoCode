import React from 'react';
import { CheckCircle, WarningCircle, Info, X } from '@phosphor-icons/react';

const TONES = {
  info: { cls: 'bg-sky-blue-tint text-ink border-ink', Icon: Info, iconCls: 'text-sky-blue' },
  success: { cls: 'bg-margin-green-tint text-margin-green-text border-ink', Icon: CheckCircle, iconCls: 'text-margin-green' },
  error: { cls: 'bg-pen-red-tint text-pen-red-text border-pen-red', Icon: WarningCircle, iconCls: 'text-pen-red' },
  warning: { cls: 'bg-highlighter text-ink border-ink', Icon: WarningCircle, iconCls: 'text-ink' },
};

export default function Toast({ message, tone = 'info', onDismiss, className = '' }) {
  if (!message) return null;
  const { cls, Icon, iconCls } = TONES[tone] || TONES.info;
  return (
    <div
      role={tone === 'error' ? 'alert' : 'status'}
      aria-live={tone === 'error' ? 'assertive' : 'polite'}
      className={`flex items-start gap-2.5 px-4 py-3 text-sm border-[1.5px] rounded-[var(--radius-card)] shadow-[var(--shadow-slip-sm)] page-enter ${cls} ${className}`}
    >
      <Icon size={18} weight="regular" className={`shrink-0 mt-0.5 ${iconCls}`} aria-hidden="true" />
      <span className="flex-1 leading-snug">{message}</span>
      {onDismiss && (
        <button
          type="button"
          onClick={onDismiss}
          aria-label="Dismiss notification"
          className="p-0.5 text-ink-muted hover:text-ink cursor-pointer"
        >
          <X size={16} weight="regular" />
        </button>
      )}
    </div>
  );
}
