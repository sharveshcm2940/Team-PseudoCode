import { useState, useEffect } from 'react';

/** Counts up a numeric KPI value over 450ms; respects prefers-reduced-motion. */
export default function CountUp({ value, duration = 450, suffix = '' }) {
  const numeric = typeof value === 'number' && Number.isFinite(value);
  const [display, setDisplay] = useState(numeric ? value : 0);

  useEffect(() => {
    if (!numeric) return undefined;
    const reduced =
      typeof window !== 'undefined' &&
      window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    if (reduced || value === 0) {
      setDisplay(value);
      return undefined;
    }

    let raf;
    const start = performance.now();
    const tick = (now) => {
      const p = Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - p, 3);
      setDisplay(Math.round(value * eased));
      if (p < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [value, duration, numeric]);

  if (!numeric) return value;
  return `${display}${suffix}`;
}
