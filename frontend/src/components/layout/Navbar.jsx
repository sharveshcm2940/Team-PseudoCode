import React, { useState, useEffect, useRef } from 'react';
import { NavLink, Link, useLocation } from 'react-router-dom';
import { Terminal, BarChart2, BookOpen, Settings as SettingsIcon, RefreshCw, FileText, ListChecks, Users, LogOut, Code2, ChevronDown } from 'lucide-react';
import { healthService } from '../../services/healthService';
import { authService } from '../../services/authService';
import { useAuth } from '../auth/AuthContext';

const PRIMARY = [
  { to: '/', label: 'Course', icon: BookOpen, end: true },
  { to: '/workspace/1', label: 'Code Lab', icon: Terminal, match: '/workspace' },
  { to: '/quiz', label: 'Quick Check', icon: ListChecks },
  { to: '/report', label: 'Report', icon: FileText },
  { to: '/analytics', label: 'Progress', icon: BarChart2 },
];

function UserMenu({ user, health, onRefresh }) {
  const [open, setOpen] = useState(false);
  const ref = useRef(null);
  const { pathname } = useLocation();

  useEffect(() => setOpen(false), [pathname]);
  useEffect(() => {
    if (!open) return undefined;
    const onDown = (e) => { if (ref.current && !ref.current.contains(e.target)) setOpen(false); };
    const onKey = (e) => { if (e.key === 'Escape') setOpen(false); };
    document.addEventListener('mousedown', onDown);
    document.addEventListener('keydown', onKey);
    return () => { document.removeEventListener('mousedown', onDown); document.removeEventListener('keydown', onKey); };
  }, [open]);

  const dot = health.loading ? 'bg-amber-400' : health.online ? 'bg-emerald-500' : 'bg-rose-500';
  const initials = (user.fullName || user.studentId || '?').split(/\s+/).map((w) => w[0]).slice(0, 2).join('').toUpperCase();
  const item = 'flex items-center gap-2.5 w-full px-3 py-2 text-xs text-slate-700 hover:bg-slate-50 rounded-lg';

  return (
    <div className="relative" ref={ref}>
      <button
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
        aria-haspopup="true"
        aria-label={`Account menu for ${user.studentId}`}
        className="flex items-center gap-2 pl-1 pr-2 py-1 rounded-full border border-slate-200 bg-white hover:bg-slate-50 transition-colors cursor-pointer"
      >
        <span className="relative w-7 h-7 rounded-full bg-brand-700 text-white text-2xs font-semibold flex items-center justify-center">
          {initials}
          <span className={`absolute -bottom-0.5 -right-0.5 h-2.5 w-2.5 rounded-full ring-2 ring-white ${dot}`} />
        </span>
        <ChevronDown className={`w-3.5 h-3.5 text-slate-500 transition-transform ${open ? 'rotate-180' : ''}`} aria-hidden="true" />
      </button>
      {open && (
        <div className="absolute right-0 mt-2 w-64 rounded-xl border border-slate-200 bg-white shadow-lift p-2 page-enter z-50">
          <div className="px-3 py-2">
            <p className="text-sm font-semibold text-slate-900 truncate">{user.fullName}</p>
            <p className="text-2xs font-mono text-slate-500">{user.studentId}</p>
          </div>
          <div className="flex items-center justify-between px-3 py-2 mx-1 mb-1 rounded-lg bg-slate-50 text-2xs text-slate-600">
            <span className="flex items-center gap-2"><span className={`h-2 w-2 rounded-full ${dot}`} />{health.loading ? 'Connecting' : health.online ? 'Backend online' : 'Backend offline'}</span>
            <button onClick={onRefresh} disabled={health.loading} aria-label="Refresh connection status" className="p-0.5 text-slate-500 hover:text-slate-800 cursor-pointer">
              <RefreshCw className={`w-3 h-3 ${health.loading ? 'animate-spin' : ''}`} />
            </button>
          </div>
          <Link to="/faculty" className={item}><Users className="w-4 h-4" aria-hidden="true" />Instructor view</Link>
          <Link to="/settings" className={item}><SettingsIcon className="w-4 h-4" aria-hidden="true" />System status</Link>
          <button onClick={() => authService.logout()} className={`${item} cursor-pointer`}><LogOut className="w-4 h-4" aria-hidden="true" />Sign out</button>
        </div>
      )}
    </div>
  );
}

export default function Navbar() {
  const { user } = useAuth();
  const { pathname } = useLocation();
  const [health, setHealth] = useState({ online: false, loading: true });

  const checkStatus = async () => {
    setHealth((prev) => ({ ...prev, loading: true }));
    try {
      const res = await healthService.getSystemHealth();
      setHealth({ online: res.success && res.data.database_connected, loading: false });
    } catch {
      setHealth({ online: false, loading: false });
    }
  };
  useEffect(() => { checkStatus(); }, []);

  const isActive = (i) => (i.match ? pathname.startsWith(i.match) : i.end ? pathname === i.to : pathname.startsWith(i.to));

  return (
    <>
      <header className="sticky top-0 z-40 bg-white/85 backdrop-blur-md border-b border-slate-200/80">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-14 flex items-center justify-between gap-4">
          <Link to="/" className="flex items-center gap-2.5 shrink-0" aria-label="Web and Mobile Application Development home">
            <span className="w-8 h-8 rounded-lg bg-gradient-to-br from-brand-600 to-brand-800 flex items-center justify-center text-white shadow-card">
              <Code2 className="w-4.5 h-4.5" aria-hidden="true" />
            </span>
            <span className="leading-tight">
              <span className="block text-sm font-semibold text-slate-900 tracking-tight">Web &amp; Mobile</span>
              <span className="block text-2xs text-slate-500">Learning support</span>
            </span>
          </Link>

          <nav aria-label="Main" className="hidden md:flex items-center gap-1 p-1 rounded-full bg-slate-100/80">
            {PRIMARY.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={() =>
                  `flex items-center gap-2 px-3.5 py-1.5 rounded-full text-xs font-medium transition-all ${
                    isActive(item) ? 'bg-white text-brand-800 shadow-card' : 'text-slate-600 hover:text-slate-900'
                  }`
                }
                aria-current={isActive(item) ? 'page' : undefined}
              >
                <item.icon className="w-3.5 h-3.5" aria-hidden="true" />
                <span>{item.label}</span>
              </NavLink>
            ))}
          </nav>

          {user && <UserMenu user={user} health={health} onRefresh={checkStatus} />}
        </div>
      </header>

      {/* Mobile: thumb-reach bottom bar */}
      <nav aria-label="Main (mobile)" className="md:hidden fixed bottom-0 inset-x-0 z-40 bg-white/95 backdrop-blur border-t border-slate-200 grid grid-cols-5 pb-[env(safe-area-inset-bottom)]">
        {PRIMARY.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            aria-current={isActive(item) ? 'page' : undefined}
            className={() => `flex flex-col items-center gap-0.5 py-2 text-2xs font-medium ${isActive(item) ? 'text-brand-700' : 'text-slate-600'}`}
          >
            <item.icon className="w-5 h-5" aria-hidden="true" />
            <span>{item.label}</span>
          </NavLink>
        ))}
      </nav>
    </>
  );
}
