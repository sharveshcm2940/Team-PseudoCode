import React, { useState } from 'react';
import { Navigate, useLocation, useNavigate } from 'react-router-dom';
import { LogIn, UserPlus } from 'lucide-react';
import { authService } from '../services/authService';
import { useAuth } from '../components/auth/AuthContext';
import Button from '../components/ui/Button';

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

  const field = 'block w-full border border-slate-300 rounded-lg px-3 py-2 text-sm';
  return (
    <div className="max-w-sm mx-auto mt-10 bg-white rounded-2xl border border-slate-200 p-6 shadow-xs space-y-4">
      <h1 className="text-lg font-bold text-slate-900">{mode === 'login' ? 'Sign in' : 'Create your account'}</h1>
      <form onSubmit={submit} className="space-y-3">
        <label className="block text-xs text-slate-600 space-y-1">Student id
          <input className={field} value={form.studentId} onChange={set('studentId')} autoComplete="username" required minLength={mode === 'login' ? 1 : 3} maxLength={30} />
        </label>
        {mode === 'register' && (
          <>
            <label className="block text-xs text-slate-600 space-y-1">Full name
              <input className={field} value={form.fullName} onChange={set('fullName')} autoComplete="name" required maxLength={120} />
            </label>
            <label className="block text-xs text-slate-600 space-y-1">Email
              <input type="email" className={field} value={form.email} onChange={set('email')} autoComplete="email" required />
            </label>
          </>
        )}
        <label className="block text-xs text-slate-600 space-y-1">Password {mode === 'register' && '(8+ characters)'}
          <input type="password" className={field} value={form.password} onChange={set('password')} autoComplete={mode === 'login' ? 'current-password' : 'new-password'} required minLength={mode === 'login' ? 1 : 8} />
        </label>
        {error && <p role="alert" className="text-xs text-rose-700 bg-rose-50 border border-rose-200 rounded p-2">{error}</p>}
        <Button type="submit" disabled={busy} icon={mode === 'login' ? LogIn : UserPlus} className="w-full">
          {busy ? 'Please wait...' : mode === 'login' ? 'Sign in' : 'Create account'}
        </Button>
      </form>
      <button type="button" className="text-xs text-indigo-700 font-medium" onClick={() => { setMode(mode === 'login' ? 'register' : 'login'); setError(null); }}>
        {mode === 'login' ? 'New here? Create an account' : 'Have an account? Sign in'}
      </button>
    </div>
  );
}
