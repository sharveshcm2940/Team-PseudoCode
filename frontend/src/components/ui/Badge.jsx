import React from 'react';
import StampBadge from './StampBadge';

export default function Badge({ children, variant = 'neutral', tilt = 'left', className = '' }) {
  return (
    <StampBadge variant={variant} tilt={tilt} className={className}>
      {children}
    </StampBadge>
  );
}
