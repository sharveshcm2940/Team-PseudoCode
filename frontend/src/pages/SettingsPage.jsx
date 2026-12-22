import React, { useState, useEffect } from 'react';
import { HardDrives } from '@phosphor-icons/react';
import { healthService } from '../services/healthService';
import PageHeader from '../components/ui/PageHeader';
import StampBadge from '../components/ui/StampBadge';
import Toast from '../components/ui/Toast';

const formatStatus = (raw) => {
  const s = String(raw || '').toLowerCase();
  if (s === 'online' || s === 'static_only') {
    return { label: 'ONLINE', dot: 'bg-margin-green', badge: 'success' };
  }
  if (s === 'offline') {
    return { label: 'OFFLINE', dot: 'bg-highlighter', badge: 'warning' };
  }
  return { label: s ? s.toUpperCase() : 'UNKNOWN', dot: 'bg-pen-red', badge: 'danger' };
};

function ServiceSlip({ name, label, dot, badge, detail, endpoint }) {
  return (
    <article className="paper-slip p-5 flex flex-col gap-3.5">
      <div className="flex items-start justify-between gap-2 pb-3 ink-rule-b">
        <h2 className="font-heading text-base font-bold text-ink leading-snug">{name}</h2>
        <span className="inline-flex items-center gap-1.5 shrink-0">
          <span className={`w-2.5 h-2.5 rounded-full border border-ink ${dot}`} aria-hidden="true" />
          <StampBadge variant={badge} tilt="right">{label}</StampBadge>
        </span>
      </div>

      <p className="text-sm text-ink-muted leading-relaxed flex-1">{detail}</p>

      {endpoint && (
        <div className="pt-2 hairline-t">
          <span className="block font-mono text-[10px] uppercase tracking-wider text-ink-muted mb-1">
            Endpoint
          </span>
          <code className="block font-mono text-xs text-ink bg-paper-muted border-[1.5px] border-hairline rounded-[4px] px-2.5 py-1.5 break-all">
            {endpoint}
          </code>
        </div>
      )}
    </article>
  );
}

export default function SettingsPage() {
  const [health, setHealth] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    healthService
      .getSystemHealth()
      .then((r) => setHealth(r.data))
      .catch((e) => setError(e.message));
  }, []);

  const apiBase = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

  return (
    <div className="space-y-8">
      <PageHeader
        icon={HardDrives}
        title="System status"
        meta="Runtime services"
        description="Optional services degrade gracefully: hints fall back to built-in templates, and HTML/CSS are validated statically."
      />

      {error && <Toast tone="error" message={`Backend unreachable: ${error}`} />}
      {!health && !error && (
        <p role="status" className="font-mono text-xs text-ink-muted">
          Checking services...
        </p>
      )}

      {health && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-5 items-stretch">
          <ServiceSlip
            name="Backend and database"
            label={health.database_connected ? 'CONNECTED' : 'OFFLINE'}
            dot={health.database_connected ? 'bg-margin-green' : 'bg-pen-red'}
            badge={health.database_connected ? 'success' : 'danger'}
            detail={`${health.app_name} running in ${health.environment} mode.`}
            endpoint={apiBase}
          />

          {Object.entries(health.services).map(([key, s]) => {
            const st = formatStatus(s.status);
            return (
              <ServiceSlip
                key={key}
                name={s.name}
                label={st.label}
                dot={st.dot}
                badge={st.badge}
                detail={s.message}
                endpoint={s.endpoint}
              />
            );
          })}
        </div>
      )}
    </div>
  );
}
