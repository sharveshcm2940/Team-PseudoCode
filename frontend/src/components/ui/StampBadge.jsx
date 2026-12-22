import React from 'react';

const VARIANTS = {
  neutral: 'text-ink bg-paper-muted',
  info: 'text-sky-blue bg-sky-blue-tint',
  primary: 'text-ink bg-highlighter',
  success: 'text-margin-green-text bg-margin-green-tint',
  warning: 'text-ink bg-highlighter',
  danger: 'text-pen-red-text bg-pen-red-tint',
};

export default function StampBadge({
  children,
  variant = 'neutral',
  tilt = 'left',
  className = '',
}) {
  const tiltClass =
    tilt === 'right' ? 'stamp-tilt-right' : tilt === 'none' ? '' : 'stamp-tilt-left';
  return (
    <span className={`stamp ${tiltClass} ${VARIANTS[variant] || VARIANTS.neutral} ${className}`}>
      {children}
    </span>
  );
}
