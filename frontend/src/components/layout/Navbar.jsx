import React, { useState, useEffect, useRef } from 'react';
import { NavLink, Link, useLocation } from 'react-router-dom';
import {
  BookOpen,
  Code,
  ListChecks,
  FileText,
  ChartBar,
  Users,
  Gear,
  SignOut,
  ArrowsClockwise,
} from '@phosphor-icons/react';
import { healthService } from '../../services/healthService';
import { authService } from '../../services/authService';
import { useAuth } from '../auth/AuthContext';
import { LogoMark } from '../ui/Doodles';

const PRIMARY = [
  { to: '/', label: 'Course', icon: BookOpen, end: true },
  { to: '/workspace/1', label: 'Code Lab', icon: Code, match: '/workspace' },
  { to: '/quiz', label: 'Quick Check', icon: ListChecks },
  { to: '/report', label: 'Report', icon: FileText },
  { to: '/analytics', label: 'Progress', icon: ChartBar },
];

function UserMenu({ user, health, onRefresh }) {
  const [open, setOpen] = useState(false);
  const ref = useRef(null);
  const { pathname } = useLocation();

  useEffect(() => setOpen(false), [pathname]);
  useEffect(() => {
    if (!open) return undefined;
    const onDown = (e) => {
      if (ref.current && !ref.current.contains(e.target)) setOpen(false);
    };
    const onKey = (e) => {
      if (e.key === 'Escape') setOpen(false);
    };
    document.addEventListener('mousedown', onDown);
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('mousedown', onDown);
      document.removeEventListener('keydown', onKey);
    };
  }, [open]);

  const dot = health.loading
    ? 'bg-highlighter'
    : health.online
      ? 'bg-margin-green'
      : 'bg-pen-red';
  const initials = (user.fullName || user.studentId || '?')
    .split(/\s+/)
    .map((w) => w[0])
    .slice(0, 2)
    .join('')
    .toUpperCase();
  const item =
    'flex items-center gap-2.5 w-full px-3 py-2 text-sm text-ink hover:bg-paper-muted rounded-[4px] transition-colors duration-[var(--duration-fast)]';

  return (
    <div className="relative" ref={ref}>
      <button
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
        aria-haspopup="true"
        aria-label={`Account menu for ${user.studentId}`}
        className="relative w-9 h-9 rounded-full border-[1.5px] border-ink bg-paper-card text-ink font-heading text-xs font-bold flex items-center justify-center shadow-[var(--shadow-slip-sm)] hover:bg-paper-muted active:scale-[0.97] transition-transform duration-[var(--duration-fast)] cursor-pointer"
      >
        {initials}
        <span
          className={`absolute -bottom-0.5 -right-0.5 h-3 w-3 rounded-full border-[1.5px] border-ink ${dot}`}
          aria-hidden="true"
        />
      </button>
      {open && (
        <div className="absolute right-0 mt-2 w-60 paper-slip p-2 page-enter z-50">
          <div className="px-3 py-2 hairline-b">
            <p className="font-heading text-sm font-semibold text-ink truncate">{user.fullName}</p>
            <p className="font-mono text-xs text-ink-muted">{user.studentId}</p>
          </div>
          <div className="flex items-center justify-between px-3 py-2 my-1 hairline-b text-xs text-ink-muted">
            <span className="flex items-center gap-2">
              <span className={`h-2.5 w-2.5 rounded-full border border-ink ${dot}`} aria-hidden="true" />
              {health.loading ? 'Connecting' : health.online ? 'Backend online' : 'Backend offline'}
            </span>
            <button
              onClick={onRefresh}
              disabled={health.loading}
              aria-label="Refresh connection status"
              className="p-0.5 text-ink-muted hover:text-ink cursor-pointer"
            >
              <ArrowsClockwise size={14} weight="regular" className={health.loading ? 'animate-spin' : ''} />
            </button>
          </div>
          <Link to="/faculty" className={item}>
            <Users size={16} weight="regular" aria-hidden="true" />
            <span>Instructor view</span>
          </Link>
          <Link to="/settings" className={item}>
            <Gear size={16} weight="regular" aria-hidden="true" />
            <span>System status</span>
          </Link>
          <button onClick={() => authService.logout()} className={`${item} cursor-pointer mt-1 hairline-t pt-2`}>
            <SignOut size={16} weight="regular" aria-hidden="true" />
            <span>Sign out</span>
          </button>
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
  useEffect(() => {
    checkStatus();
  }, []);

  const isActive = (i) =>
    i.match ? pathname.startsWith(i.match) : i.end ? pathname === i.to : pathname.startsWith(i.to);

  return (
    <>
      <header className="w-full sticky top-0 z-40 bg-paper-card ink-rule-b">
        <div className="max-w-[1120px] mx-auto px-5 sm:px-8 lg:px-10 h-16 flex items-center justify-between gap-6">
          <div className="flex items-center gap-8 min-w-0">
            <Link to="/" className="flex items-center gap-2.5 shrink-0" aria-label="Tandem home">
              <LogoMark size={32} />
              <span className="flex flex-col leading-none">
                <span className="font-heading text-xl font-bold text-ink leading-none tracking-tight">
                  Tandem
                </span>
                <span className="font-hand text-[15px] font-semibold text-ink-muted leading-none mt-0.5">
                  campus notebook
                </span>
              </span>
            </Link>

            <nav aria-label="Main" className="hidden md:flex items-center gap-1.5">
              {PRIMARY.map((item) => {
                const active = isActive(item);
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    aria-current={active ? 'page' : undefined}
                    className={`flex items-center gap-1.5 px-3.5 py-1.5 rounded-full text-sm font-medium border-[1.5px] transition-colors duration-[var(--duration-fast)] whitespace-nowrap ${
                      active
                        ? 'bg-highlighter text-ink border-ink shadow-[var(--shadow-slip-sm)]'
                        : 'bg-transparent text-ink-muted border-transparent hover:text-ink hover:bg-paper-muted'
                    }`}
                  >
                    <Icon size={16} weight="regular" aria-hidden="true" />
                    <span>{item.label}</span>
                  </NavLink>
                );
              })}
            </nav>
          </div>

          {user && <UserMenu user={user} health={health} onRefresh={checkStatus} />}
        </div>
      </header>

      {/* Mobile bottom notebook tab bar */}
      <nav
        aria-label="Main (mobile)"
        className="md:hidden fixed bottom-0 inset-x-0 z-40 bg-paper-card ink-rule-t grid grid-cols-5 pb-[env(safe-area-inset-bottom)]"
      >
        {PRIMARY.map((item) => {
          const active = isActive(item);
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              aria-current={active ? 'page' : undefined}
              className={`flex flex-col items-center gap-0.5 py-2 text-[11px] font-medium transition-colors duration-[var(--duration-fast)] ${
                active ? 'text-ink' : 'text-ink-muted'
              }`}
            >
              <span
                className={`inline-flex items-center justify-center rounded-full px-3 py-0.5 transition-colors duration-[var(--duration-fast)] ${
                  active ? 'bg-highlighter border-[1.5px] border-ink' : ''
                }`}
              >
                <Icon size={18} weight="regular" aria-hidden="true" />
              </span>
              <span>{item.label}</span>
            </NavLink>
          );
        })}
      </nav>
    </>
  );
}
