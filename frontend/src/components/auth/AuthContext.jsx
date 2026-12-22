import React, { useSyncExternalStore } from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { authStore } from '../../services/authStore';

export function useAuth() {
  const snap = useSyncExternalStore(authStore.subscribe, authStore.getSnapshot);
  return { user: snap.user, signedIn: Boolean(snap.token && snap.user) };
}

/** Redirects to /login when there is no session. The server still enforces access on every request. */
export function RequireAuth({ children }) {
  const { signedIn } = useAuth();
  const location = useLocation();
  if (!signedIn) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  return children;
}
