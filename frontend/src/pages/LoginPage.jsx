import React, { useState, useEffect } from 'react';
import { Navigate, useLocation, useNavigate } from 'react-router-dom';
import { SignIn, UserPlus, Eye, EyeSlash } from '@phosphor-icons/react';
import { authService } from '../services/authService';
import { useAuth } from '../components/auth/AuthContext';
import Button from '../components/ui/Button';
import InputField from '../components/ui/InputField';
import Toast from '../components/ui/Toast';
import StampBadge from '../components/ui/StampBadge';
import { LogoMark, NotebookDoodle, HighlighterMark, HandUnderline } from '../components/ui/Doodles';

const APHORISMS = [
  'Run it, break it, read the error, fix it.',
  'Small working steps beat one giant guess.',
  'Semantic HTML is half of accessibility.',
  'Name variables for the person reading tomorrow.',
  'Test the empty input before you celebrate.',
];

const FIELD_KEY_MAP = {
  student_id: 'studentId',
  full_name: 'fullName',
  email: 'email',
  password: 'password',
};

function getPasswordStrength(password) {
  if (!password) return { segments: 0, label: '8+ characters', barClass: 'bg-hairline', textClass: 'text-ink-muted' };
  if (password.length < 8) {
    return { segments: 1, label: 'Too short', barClass: 'bg-pen-red', textClass: 'text-pen-red-text' };
  }
  const hasLower = /[a-z]/.test(password);
  const hasUpper = /[A-Z]/.test(password);
  const hasDigit = /\d/.test(password);
  const hasSymbol = /[^A-Za-z0-9]/.test(password);
  const checks = [hasLower && hasUpper, hasDigit, hasSymbol, password.length >= 12].filter(Boolean).length;

  if (checks <= 1) return { segments: 1, label: 'Weak', barClass: 'bg-pen-red', textClass: 'text-pen-red-text' };
  if (checks === 2) return { segments: 2, label: 'Fair', barClass: 'bg-highlighter', textClass: 'text-ink' };
  if (checks === 3) return { segments: 3, label: 'Good', barClass: 'bg-sky-blue', textClass: 'text-sky-blue' };
  return { segments: 4, label: 'Strong', barClass: 'bg-margin-green', textClass: 'text-margin-green-text' };
}

function mapServerFieldErrors(details) {
  if (!Array.isArray(details)) return {};
  const mapped = {};
  for (const item of details) {
    const loc = Array.isArray(item?.loc) ? item.loc[item.loc.length - 1] : null;
    const key = FIELD_KEY_MAP[loc];
    if (key && item?.msg) mapped[key] = item.msg;
  }
  return mapped;
}

export default function LoginPage() {
  const { signedIn } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [mode, setMode] = useState('login');
  const [form, setForm] = useState({ studentId: '', fullName: '', email: '', password: '' });
  const [showPassword, setShowPassword] = useState(false);
  const [fieldErrors, setFieldErrors] = useState({});
  const [error, setError] = useState(null);
  const [rateLimited, setRateLimited] = useState(null);
  const [busy, setBusy] = useState(false);
  const [aphorismIndex, setAphorismIndex] = useState(0);

  useEffect(() => {
    const timer = setInterval(() => {
      setAphorismIndex((i) => (i + 1) % APHORISMS.length);
    }, 4500);
    return () => clearInterval(timer);
  }, []);

  if (signedIn) return <Navigate to={location.state?.from || '/'} replace />;

  const set = (k) => (e) => {
    setForm((f) => ({ ...f, [k]: e.target.value }));
    if (fieldErrors[k]) setFieldErrors((fe) => ({ ...fe, [k]: undefined }));
  };

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setRateLimited(null);
    setFieldErrors({});
    try {
      if (mode === 'login') await authService.login(form);
      else await authService.register(form);
      navigate(location.state?.from || '/', { replace: true });
    } catch (err) {
      if (err.status === 429) {
        setRateLimited(
          err.message || 'Too many attempts. Please pause a moment before trying again.'
        );
      } else {
        const perField = mapServerFieldErrors(err.details);
        if (Object.keys(perField).length > 0) {
          setFieldErrors(perField);
        } else {
          const detail = Array.isArray(err.details)
            ? 'Check the highlighted fields: student ID (3+ letters/numbers), a valid email, password of 8+ characters.'
            : null;
          setError(detail || err.message || 'Could not sign in.');
        }
      }
    } finally {
      setBusy(false);
    }
  };

  const strength = getPasswordStrength(form.password);

  return (
    <div className="min-h-screen flex flex-col">
      <div className="flex-1 w-full max-w-[1120px] mx-auto px-5 sm:px-8 lg:px-10 py-10 lg:py-14 flex flex-col justify-between gap-10">
        <div className="flex items-center justify-between gap-4">
          <div className="flex items-center gap-2.5">
            <LogoMark size={32} />
            <span className="flex flex-col leading-none">
              <span className="font-heading text-xl font-bold text-ink leading-none tracking-tight">
                Tandem
              </span>
              <span className="font-hand text-[15px] font-semibold text-ink-muted leading-none mt-0.5">
                campus notebook
              </span>
            </span>
          </div>
          <StampBadge variant="primary" tilt="right">FALL TERM</StampBadge>
        </div>

        <main id="main" className="grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-14 items-center my-auto">
          <section className="lg:col-span-7 space-y-7 page-enter">
            <div className="flex items-center gap-4">
              <NotebookDoodle size={56} className="shrink-0" />
              <StampBadge variant="info" tilt="left">HTML · CSS · JS · SQL</StampBadge>
            </div>

            <h1 className="font-heading text-4xl sm:text-5xl font-bold text-ink leading-[1.1] max-w-xl">
              Learn by building, with a tutor that{' '}
              <HighlighterMark>knows where you are</HighlighterMark>.
            </h1>

            <div className="max-w-lg pt-2">
              <div className="flex items-start gap-3">
                <div className="flex flex-col items-end shrink-0 pt-0.5">
                  <span className="font-hand text-xl font-semibold text-pen-red-text leading-none">
                    margin note
                  </span>
                  <svg
                    width="44"
                    height="24"
                    viewBox="0 0 44 24"
                    fill="none"
                    aria-hidden="true"
                    className="mt-1 text-pen-red"
                  >
                    <path
                      d="M4 3C8 14 20 18 39 17"
                      stroke="currentColor"
                      strokeWidth="2"
                      strokeLinecap="round"
                    />
                    <path
                      d="M33 12L40 17L33 21"
                      stroke="currentColor"
                      strokeWidth="2"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                    />
                  </svg>
                </div>

                <blockquote
                  key={aphorismIndex}
                  aria-live="polite"
                  className="paper-slip-muted px-4 py-3 text-[15px] font-medium text-ink leading-snug page-enter mt-3"
                >
                  &ldquo;{APHORISMS[aphorismIndex]}&rdquo;
                </blockquote>
              </div>
            </div>
          </section>

          <section className="lg:col-span-5 page-enter">
            <div className="paper-slip p-7 sm:p-8 space-y-5 relative">
              <div className="space-y-1 pb-4 ink-rule-b">
                <h2 className="font-heading text-2xl font-bold text-ink">
                  {mode === 'login' ? (
                    <HandUnderline>Welcome back</HandUnderline>
                  ) : (
                    <HandUnderline>Create an account</HandUnderline>
                  )}
                </h2>
                <p className="text-sm text-ink-muted pt-1">
                  {mode === 'login'
                    ? 'Sign in to pick up where you left off.'
                    : 'Set up your coding notebook in under a minute.'}
                </p>
              </div>

              {rateLimited && (
                <div
                  role="alert"
                  className="p-3.5 rounded-[var(--radius-card)] bg-pen-red-tint border-[1.5px] border-pen-red shadow-[var(--shadow-slip-sm)] space-y-2"
                >
                  <div className="flex items-center gap-2">
                    <StampBadge variant="danger" tilt="left">429 · SLOW DOWN</StampBadge>
                  </div>
                  <p className="text-sm text-pen-red-text font-medium leading-snug">
                    {rateLimited}
                  </p>
                </div>
              )}

              <form onSubmit={submit} className="space-y-4">
                <InputField
                  id="login-student-id"
                  label="Student ID"
                  hint={mode === 'register' ? '(3+ chars)' : undefined}
                  value={form.studentId}
                  onChange={set('studentId')}
                  error={fieldErrors.studentId}
                  autoComplete="username"
                  required
                  minLength={mode === 'login' ? 1 : 3}
                  maxLength={30}
                />

                {mode === 'register' && (
                  <>
                    <InputField
                      id="login-full-name"
                      label="Full name"
                      value={form.fullName}
                      onChange={set('fullName')}
                      error={fieldErrors.fullName}
                      autoComplete="name"
                      required
                      maxLength={120}
                    />
                    <InputField
                      id="login-email"
                      type="email"
                      label="Email"
                      value={form.email}
                      onChange={set('email')}
                      error={fieldErrors.email}
                      autoComplete="email"
                      required
                    />
                  </>
                )}

                <div className="space-y-2">
                  <InputField
                    id="login-password"
                    type={showPassword ? 'text' : 'password'}
                    label="Password"
                    value={form.password}
                    onChange={set('password')}
                    error={fieldErrors.password}
                    autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
                    required
                    minLength={mode === 'login' ? 1 : 8}
                    rightSlot={
                      <button
                        type="button"
                        onClick={() => setShowPassword((v) => !v)}
                        aria-label={showPassword ? 'Hide password' : 'Show password'}
                        aria-pressed={showPassword}
                        className="p-1 text-ink-muted hover:text-ink rounded-[4px] cursor-pointer"
                      >
                        {showPassword ? (
                          <EyeSlash size={18} weight="regular" aria-hidden="true" />
                        ) : (
                          <Eye size={18} weight="regular" aria-hidden="true" />
                        )}
                      </button>
                    }
                  />

                  {mode === 'register' && (
                    <div className="space-y-1.5" aria-live="polite">
                      <div className="grid grid-cols-4 gap-1.5" role="meter" aria-valuemin={0} aria-valuemax={4} aria-valuenow={strength.segments} aria-label="Password strength">
                        {[1, 2, 3, 4].map((step) => (
                          <span
                            key={step}
                            className={`h-1.5 rounded-full border border-ink/20 transition-colors duration-[var(--duration-fast)] ${
                              step <= strength.segments ? strength.barClass : 'bg-paper-muted'
                            }`}
                          />
                        ))}
                      </div>
                      <p className={`text-xs font-medium ${strength.textClass}`}>
                        {form.password ? `Password strength: ${strength.label}` : 'Use 8+ characters with a mix of letters, numbers, and symbols.'}
                      </p>
                    </div>
                  )}
                </div>

                {error && <Toast tone="error" message={error} />}

                <Button
                  type="submit"
                  variant="highlighter"
                  loading={busy}
                  icon={mode === 'login' ? SignIn : UserPlus}
                  size="lg"
                  className="w-full"
                >
                  {busy ? 'Please wait...' : mode === 'login' ? 'Sign in' : 'Create account'}
                </Button>
              </form>

              <div className="pt-3 hairline-t">
                <button
                  type="button"
                  className="text-sm font-semibold text-sky-blue hover:underline cursor-pointer"
                  onClick={() => {
                    setMode(mode === 'login' ? 'register' : 'login');
                    setError(null);
                    setRateLimited(null);
                    setFieldErrors({});
                  }}
                >
                  {mode === 'login'
                    ? 'New here? Create an account'
                    : 'Have an account? Sign in'}
                </button>
              </div>
            </div>
          </section>
        </main>

        <p className="text-xs text-ink-muted">
          Tandem · campus notebook for HTML, CSS, JavaScript &amp; SQL.
        </p>
      </div>
    </div>
  );
}
