import React, { useState } from 'react';
import { Navigate, useLocation, useNavigate } from 'react-router-dom';
import { LogIn, UserPlus, Code2, Target, ShieldCheck, Sparkles } from 'lucide-react';
import { authService } from '../services/authService';
import { useAuth } from '../components/auth/AuthContext';
import Button from '../components/ui/Button';

const POINTS = [
  { icon: Code2, text: 'Write HTML, CSS, JavaScript and SQL in a real editor with instant feedback.' },
  { icon: Sparkles, text: 'Get hints that nudge you toward the answer instead of handing it over.' },
  { icon: Target, text: 'See which concepts are solid and which need another look, backed by your own attempts.' },
  { icon: ShieldCheck, text: 'Your work and progress are private to you.' },
];

export default function LoginPage() {
  const { signedIn } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [mode, setMode] = useState('login');
  const [form, setForm] = useState({ studentId: '', fullName: '', email: '', password: '' });
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  if (signedIn) return <Navigate to={location.state?.from || '/'} replace />;

  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));
  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      if (mode === 'login') await authService.login(form);
      else await authService.register(form);
      navigate(location.state?.from || '/', { replace: true });
    } catch (err) {
      const detail = Array.isArray(err.details) ? 'Check the highlighted fields: student id (3+ letters/numbers), a valid email, password of 8+ characters.' : null;
      setError(detail || err.message || 'Could not sign in.');
    } finally {
      setBusy(false);
    }
  };

  const field = 'block w-full border border-slate-300 rounded-lg px-3 py-2.5 text-sm text-slate-900 mt-1';
  const label = 'block text-xs font-medium text-slate-700';
  return (
    <div className="min-h-screen grid lg:grid-cols-2">
      <aside className="hidden lg:flex flex-col justify-between p-12 text-white bg-gradient-to-br from-brand-800 via-brand-900 to-slate-950 relative overflow-hidden">
        <div aria-hidden="true" className="absolute -top-24 -right-24 w-96 h-96 rounded-full bg-brand-500/20 blur-3xl" />
        <div className="relative flex items-center gap-3">
          <span className="w-10 h-10 rounded-xl bg-white/10 ring-1 ring-white/20 flex items-center justify-center"><Code2 className="w-5 h-5" aria-hidden="true" /></span>
          <span className="font-semibold tracking-tight">Web &amp; Mobile Application Development</span>
        </div>
        <div className="relative space-y-8 max-w-md">
          <h2 className="text-4xl font-semibold leading-tight tracking-tight">Learn by building, with a tutor that knows where you are.</h2>
          <ul className="space-y-4">
            {POINTS.map((p) => (
              <li key={p.text} className="flex gap-3 text-sm text-brand-100 leading-relaxed">
                <p.icon className="w-5 h-5 shrink-0 text-brand-300 mt-0.5" aria-hidden="true" />{p.text}
              </li>
            ))}
          </ul>
        </div>
        <p className="relative text-2xs text-brand-200">One-to-one learning support</p>
      </aside>

      <main id="main" className="flex items-center justify-center p-6 sm:p-12">
        <div className="w-full max-w-sm space-y-6 page-enter">
          <div className="lg:hidden flex items-center gap-2.5">
            <span className="w-9 h-9 rounded-xl bg-gradient-to-br from-brand-600 to-brand-800 text-white flex items-center justify-center"><Code2 className="w-5 h-5" aria-hidden="true" /></span>
            <span className="font-semibold text-slate-900">Web &amp; Mobile</span>
          </div>
          <div>
            <h1 className="text-2xl font-semibold text-slate-900">{mode === 'login' ? 'Welcome back' : 'Create your account'}</h1>
            <p className="mt-1 text-sm text-slate-600">{mode === 'login' ? 'Sign in to continue where you left off.' : 'It takes under a minute.'}</p>
          </div>
          <form onSubmit={submit} className="space-y-4">
            <label className={label}>Student id
              <input className={field} value={form.studentId} onChange={set('studentId')} autoComplete="username" required minLength={mode === 'login' ? 1 : 3} maxLength={30} />
            </label>
            {mode === 'register' && (
              <>
                <label className={label}>Full name
                  <input className={field} value={form.fullName} onChange={set('fullName')} autoComplete="name" required maxLength={120} />
                </label>
                <label className={label}>Email
                  <input type="email" className={field} value={form.email} onChange={set('email')} autoComplete="email" required />
                </label>
              </>
            )}
            <label className={label}>Password {mode === 'register' && <span className="font-normal text-slate-500">(8+ characters)</span>}
              <input type="password" className={field} value={form.password} onChange={set('password')} autoComplete={mode === 'login' ? 'current-password' : 'new-password'} required minLength={mode === 'login' ? 1 : 8} />
            </label>
            {error && <p role="alert" className="text-xs text-rose-800 bg-rose-50 border border-rose-200 rounded-lg p-3">{error}</p>}
            <Button type="submit" loading={busy} icon={mode === 'login' ? LogIn : UserPlus} size="lg" className="w-full">
              {busy ? 'Please wait' : mode === 'login' ? 'Sign in' : 'Create account'}
            </Button>
          </form>
          <button type="button" className="text-sm text-brand-700 font-medium hover:text-brand-900 cursor-pointer" onClick={() => { setMode(mode === 'login' ? 'register' : 'login'); setError(null); }}>
            {mode === 'login' ? 'New here? Create an account' : 'Have an account? Sign in'}
          </button>
        </div>
      </main>
    </div>
  );
}
