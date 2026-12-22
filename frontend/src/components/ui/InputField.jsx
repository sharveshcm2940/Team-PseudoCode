import React from 'react';
import { WarningCircle } from '@phosphor-icons/react';

export default function InputField({
  label,
  hint,
  error,
  id,
  className = '',
  inputClassName = '',
  rightSlot = null,
  ...props
}) {
  const errorId = error && id ? `${id}-error` : undefined;
  return (
    <div className={`space-y-1.5 ${className}`}>
      {label && (
        <label htmlFor={id} className="block text-sm font-medium text-ink">
          {label}
          {hint && <span className="font-normal text-ink-muted ml-1.5">{hint}</span>}
        </label>
      )}
      <div className="relative">
        <input
          id={id}
          aria-invalid={error ? 'true' : undefined}
          aria-describedby={errorId}
          className={`block w-full px-3.5 py-2.5 text-[15px] text-ink bg-paper-card rounded-[var(--radius-card)] border-[1.5px] ${
            rightSlot ? 'pr-11' : ''
          } ${
            error ? 'border-pen-red bg-pen-red-tint' : 'border-ink'
          } ${inputClassName}`}
          {...props}
        />
        {rightSlot && (
          <div className="absolute inset-y-0 right-0 flex items-center pr-2.5">
            {rightSlot}
          </div>
        )}
      </div>
      {error && (
        <p id={errorId} role="alert" className="flex items-center gap-1.5 text-xs font-medium text-pen-red-text">
          <WarningCircle size={14} weight="regular" aria-hidden="true" className="shrink-0" />
          <span>{error}</span>
        </p>
      )}
    </div>
  );
}
