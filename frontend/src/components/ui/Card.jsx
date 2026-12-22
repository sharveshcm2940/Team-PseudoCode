import React from 'react';
import PaperCard from './PaperCard';

export default function Card({ children, className = '', header, footer, interactive = false, ...props }) {
  return (
    <PaperCard
      header={header}
      footer={footer}
      className={`${
        interactive
          ? 'transition-transform duration-[var(--duration-fast)] ease-out hover:-translate-x-0.5 hover:-translate-y-0.5'
          : ''
      } ${className}`}
      {...props}
    >
      {children}
    </PaperCard>
  );
}
