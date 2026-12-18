import React from 'react';

const SIZES = { sm: 'text-2xs px-2 py-0.5', md: 'text-xs px-2.5 py-1' };
const VARIANTS = {
  neutral: 'bg-slate-100 text-slate-700 ring-slate-200',
  primary: 'bg-brand-50 text-brand-700 ring-brand-200',
  success: 'bg-emerald-50 text-emerald-800 ring-emerald-200',
  warning: 'bg-amber-50 text-amber-800 ring-amber-200',
  danger: 'bg-rose-50 text-rose-700 ring-rose-200',
};

export default function Badge({ children, variant = 'neutral', size = 'md', className = '' }) {
  return (
    <span className={`inline-flex items-center gap-1 font-medium rounded-full ring-1 ring-inset whitespace-nowrap ${SIZES[size]} ${VARIANTS[variant]} ${className}`}>
      {children}
    </span>
  );
}
