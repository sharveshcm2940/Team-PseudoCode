import React, { useState, useEffect } from 'react';
import { Server, CheckCircle2, AlertCircle } from 'lucide-react';
import { healthService } from '../services/healthService';
import Badge from '../components/ui/Badge';

export default function SettingsPage() {
  const [health, setHealth] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    healthService.getSystemHealth().then((r) => setHealth(r.data)).catch((e) => setError(e.message));
  }, []);

  return (
    <div className="space-y-6 max-w-3xl">
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs">
        <div className="flex items-center space-x-2">
          <Server className="w-5 h-5 text-indigo-700" />
          <h1 className="text-xl font-bold text-slate-900">System status</h1>
        </div>
        <p className="text-xs text-slate-600 mt-1">
          The tutor keeps working without optional services: hints fall back to built-in templates, and HTML/CSS are
          checked statically. JavaScript execution needs an isolated runner to be configured on the server.
        </p>
      </div>

      {error && (
        <div role="alert" className="flex items-center gap-2 text-xs text-rose-700 bg-rose-50 border border-rose-200 rounded-lg p-3">
          <AlertCircle className="w-4 h-4" /> Backend unreachable: {error}
        </div>
      )}
      {!health && !error && <p role="status" className="text-xs text-slate-500">Checking services...</p>}

      {health && (
        <div className="space-y-3">
          <div className="bg-white rounded-xl border border-slate-200 p-4 flex items-center justify-between">
            <div>
              <h2 className="text-sm font-bold text-slate-900">Backend and database</h2>
              <p className="text-2xs text-slate-500 font-mono">{health.app_name} • {health.environment}</p>
            </div>
            <Badge variant={health.database_connected ? 'success' : 'danger'}>
              {health.database_connected ? 'Database connected' : 'Database down'}
            </Badge>
          </div>
          {Object.entries(health.services).map(([key, s]) => (
            <div key={key} className="bg-white rounded-xl border border-slate-200 p-4 space-y-1">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-bold text-slate-900 flex items-center gap-1.5">
                  {s.is_healthy && <CheckCircle2 className="w-4 h-4 text-emerald-600" />}{s.name}
                </h2>
                <Badge variant={s.is_healthy ? 'success' : 'warning'}>{s.status}</Badge>
              </div>
              <p className="text-xs text-slate-600">{s.message}</p>
              {s.endpoint && <p className="text-2xs text-slate-400 font-mono">{s.endpoint}</p>}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
