import React from 'react';
import { CircleNotch } from '@phosphor-icons/react';

const SIZES = {
  sm: 'text-[13px] px-3 py-1.5 gap-1.5',
  md: 'text-[15px] px-4 py-2 gap-2',
  lg: 'text-base px-5 py-2.5 gap-2',
};

const VARIANTS = {
  primary: 'bg-ink text-paper-card border-[1.5px] border-ink shadow-[var(--shadow-slip-sm)] hover:bg-ink-muted',
  highlighter: 'bg-highlighter text-ink border-[1.5px] border-ink shadow-[var(--shadow-slip-sm)] hover:brightness-95',
  secondary: 'bg-paper-card text-ink border-[1.5px] border-ink shadow-[var(--shadow-slip-sm)] hover:bg-paper-muted',
  outline: 'bg-paper-card text-ink border-[1.5px] border-ink shadow-[var(--shadow-slip-sm)] hover:bg-paper-muted',
  danger: 'bg-pen-red-tint text-pen-red-text border-[1.5px] border-pen-red shadow-[var(--shadow-slip-sm)] hover:brightness-95',
  ghost: 'bg-transparent text-ink border-[1.5px] border-dashed border-ink hover:bg-paper-muted',
};

export default function Button({
  children,
  onClick,
  type = 'button',
  variant = 'primary',
  size = 'md',
  disabled = false,
  loading = false,
  className = '',
  icon: Icon = null,
  ...props
}) {
  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      className={`inline-flex items-center justify-center font-medium rounded-[var(--radius-card)] transition-transform transition-colors duration-[var(--duration-fast)] ease-out active:scale-[0.97] disabled:opacity-45 disabled:cursor-not-allowed disabled:active:scale-100 cursor-pointer whitespace-nowrap ${SIZES[size] || SIZES.md} ${VARIANTS[variant] || VARIANTS.primary} ${className}`}
      {...props}
    >
      {loading ? (
        <CircleNotch size={16} weight="regular" className="shrink-0 animate-spin" aria-hidden="true" />
      ) : (
        Icon && <Icon size={16} weight="regular" className="shrink-0" aria-hidden="true" />
      )}
      <span>{children}</span>
    </button>
  );
}
