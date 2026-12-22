import React from 'react';

export default function PenCheckbox({
  checked,
  onChange,
  disabled = false,
  label,
  className = '',
  name,
  id,
  ...inputProps
}) {
  return (
    <label
      className={`inline-flex items-start gap-2.5 text-sm text-ink cursor-pointer select-none ${
        disabled ? 'opacity-50 cursor-not-allowed' : ''
      } ${className}`}
    >
      <span className="relative inline-flex items-center justify-center w-[18px] h-[18px] mt-0.5 shrink-0">
        <input
          id={id}
          name={name}
          type="checkbox"
          checked={checked}
          disabled={disabled}
          onChange={onChange}
          className="sr-only peer"
          {...inputProps}
        />
        <span
          aria-hidden="true"
          className={`w-[18px] h-[18px] rounded-[4px] border-[1.5px] border-ink flex items-center justify-center transition-colors duration-[var(--duration-fast)] peer-focus-visible:outline-2 peer-focus-visible:outline-offset-2 peer-focus-visible:outline-sky-blue ${
            checked ? 'bg-highlighter' : 'bg-paper-card'
          }`}
        >
          {checked && (
            <svg width="13" height="13" viewBox="0 0 14 14" fill="none" aria-hidden="true">
              <path
                d="M2.5 7.5 L5.8 10.6 L11.5 3.6"
                stroke="var(--color-ink)"
                strokeWidth="2.1"
                strokeLinecap="round"
                strokeLinejoin="round"
                className="pen-tick-path"
              />
            </svg>
          )}
        </span>
      </span>
      {label && <span className="leading-snug">{label}</span>}
    </label>
  );
}
