import React from 'react';

/* Hand-drawn campus notebook doodles: navy ink stroke + single highlighter fill.
   All strokes and fills strictly reference tokens.css CSS variables. */

export function LogoMark({ size = 32, className = '' }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" fill="none" aria-hidden="true" className={`shrink-0 ${className}`}>
      <rect x="4" y="4" width="24" height="24" rx="5" fill="var(--color-highlighter)" stroke="var(--color-ink)" strokeWidth="2" />
      <path d="M9.5 11H22.5M16 11V22.5" stroke="var(--color-ink)" strokeWidth="3.2" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function NotebookDoodle({ size = 56, className = '' }) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" fill="none" aria-hidden="true" className={className}>
      <path d="M14 10C14 8.5 15.5 7 17.5 7H48C50 7 51 8.5 51 10.5V54C51 56 49.5 57 47.5 57H17C15 57 14 55.5 14 54V10Z" fill="var(--color-paper-card)" stroke="var(--color-ink)" strokeWidth="2.2" strokeLinejoin="round" />
      <rect x="21" y="15" width="23" height="8" rx="1.5" fill="var(--color-highlighter)" />
      <path d="M22 30H43M22 37H40M22 44H35" stroke="var(--color-ink)" strokeWidth="2" strokeLinecap="round" />
      <path d="M10 16H17M10 25H17M10 34H17M10 43H17M10 51H17" stroke="var(--color-ink)" strokeWidth="2.2" strokeLinecap="round" />
    </svg>
  );
}

export function PencilDoodle({ size = 48, className = '' }) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" fill="none" aria-hidden="true" className={className}>
      <path d="M14 48L18 35L45 8L55 18L28 45L14 48Z" fill="var(--color-highlighter)" stroke="var(--color-ink)" strokeWidth="2.2" strokeLinejoin="round" />
      <path d="M40 13L50 23" stroke="var(--color-ink)" strokeWidth="2.2" strokeLinecap="round" />
      <path d="M18 35L28 45" stroke="var(--color-ink)" strokeWidth="2" strokeLinecap="round" />
      <path d="M14 48L10 54L19 50" stroke="var(--color-ink)" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function CoffeeCupDoodle({ size = 48, className = '' }) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" fill="none" aria-hidden="true" className={className}>
      <path d="M22 14C20 18 24 20 22 24M31 12C29 16 33 18 31 22M40 14C38 18 42 20 40 24" stroke="var(--color-ink)" strokeWidth="2" strokeLinecap="round" />
      <path d="M14 29H44V44C44 51 39 56 29 56C19 56 14 51 14 44V29Z" fill="var(--color-paper-card)" stroke="var(--color-ink)" strokeWidth="2.2" strokeLinejoin="round" />
      <rect x="19" y="34" width="20" height="8" rx="1" fill="var(--color-highlighter)" />
      <path d="M44 33H49C53 33 55 36 55 40C55 44 53 47 48 47H44" stroke="var(--color-ink)" strokeWidth="2.2" strokeLinecap="round" />
    </svg>
  );
}

export function BookStackDoodle({ size = 60, className = '' }) {
  return (
    <svg width={size} height={size} viewBox="0 0 68 56" fill="none" aria-hidden="true" className={className}>
      <rect x="8" y="34" width="52" height="14" rx="2" fill="var(--color-paper-card)" stroke="var(--color-ink)" strokeWidth="2.2" />
      <rect x="12" y="20" width="44" height="14" rx="2" fill="var(--color-highlighter)" stroke="var(--color-ink)" strokeWidth="2.2" />
      <rect x="16" y="7" width="38" height="13" rx="2" fill="var(--color-paper-card)" stroke="var(--color-ink)" strokeWidth="2.2" />
      <path d="M15 41H52M19 27H49M23 13.5H46" stroke="var(--color-ink)" strokeWidth="1.6" strokeLinecap="round" />
    </svg>
  );
}

export function HighlighterMark({ children, className = '' }) {
  return (
    <span className={`relative inline-block z-0 px-1 ${className}`}>
      <span
        aria-hidden="true"
        className="absolute inset-x-0 bottom-[0.06em] h-[0.44em] bg-highlighter -z-10 rounded-[2px]"
        style={{ transform: 'rotate(-0.6deg)' }}
      />
      {children}
    </span>
  );
}

export function HandUnderline({ children, className = '' }) {
  return (
    <span className={`relative inline-block pb-1 ${className}`}>
      {children}
      <svg
        viewBox="0 0 120 8"
        preserveAspectRatio="none"
        aria-hidden="true"
        className="absolute left-0 right-0 -bottom-0.5 w-full h-[6px]"
      >
        <path
          d="M2 5.5 C 24 2, 46 6.8, 68 4 C 90 1.8, 108 5.2, 118 3.5"
          fill="none"
          stroke="var(--color-pen-red)"
          strokeWidth="2.2"
          strokeLinecap="round"
        />
      </svg>
    </span>
  );
}

export function HandCircle({ children, className = '' }) {
  return (
    <span className={`relative inline-block px-2 py-0.5 ${className}`}>
      <span className="relative z-10">{children}</span>
      <svg
        viewBox="0 0 120 44"
        preserveAspectRatio="none"
        aria-hidden="true"
        className="pointer-events-none absolute -inset-x-1 -inset-y-0.5 w-[calc(100%+8px)] h-[calc(100%+4px)]"
      >
        <path
          d="M14 9 C 38 1, 96 1, 112 14 C 122 26, 98 41, 56 41 C 18 41, 2 31, 7 18 C 10 11, 22 6, 36 5"
          fill="none"
          stroke="var(--color-pen-red)"
          strokeWidth="2"
          strokeLinecap="round"
        />
      </svg>
    </span>
  );
}
