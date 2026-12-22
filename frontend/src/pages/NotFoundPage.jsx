import React from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft } from '@phosphor-icons/react';
import Button from '../components/ui/Button';
import StampBadge from '../components/ui/StampBadge';
import { CoffeeCupDoodle, HandCircle } from '../components/ui/Doodles';

export default function NotFoundPage() {
  return (
    <div className="py-16 flex justify-center">
      <div className="paper-slip p-8 sm:p-10 w-full max-w-md text-center space-y-5">
        <div className="flex items-center justify-center gap-3">
          <CoffeeCupDoodle size={56} />
          <StampBadge variant="danger" tilt="right">MISSING</StampBadge>
        </div>

        <p className="font-heading text-7xl font-bold text-ink leading-none">
          <HandCircle>404</HandCircle>
        </p>

        <h1 className="font-heading text-xl font-bold text-ink leading-snug">
          This page wandered off the notebook.
        </h1>

        <div className="pt-1">
          <Link to="/" className="inline-block">
            <Button variant="highlighter" icon={ArrowLeft}>
              Back to the course
            </Button>
          </Link>
        </div>
      </div>
    </div>
  );
}
