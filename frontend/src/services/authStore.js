/** Tiny external store for the signed-in learner. Token and profile live in localStorage when available. */
const KEY = 'wm-auth';
const listeners = new Set();

function read() {
  try {
    const raw = localStorage.getItem(KEY);
    return raw ? JSON.parse(raw) : { token: null, user: null };
  } catch {
    return { token: null, user: null };
  }
}

let state = read();

function emit() {
  listeners.forEach((l) => l());
}

export const authStore = {
  getSnapshot: () => state,
  subscribe(fn) {
    listeners.add(fn);
    return () => listeners.delete(fn);
  },
  setSession({ token, learner }) {
    state = { token, user: { id: learner.id, studentId: learner.student_id, fullName: learner.full_name } };
    try {
      localStorage.setItem(KEY, JSON.stringify(state));
    } catch {
      /* private mode: the session lasts until reload */
    }
    emit();
  },
  clear() {
    state = { token: null, user: null };
    try {
      localStorage.removeItem(KEY);
    } catch {
      /* ignore */
    }
    emit();
  },
};

export const getToken = () => state.token;
export const currentLearnerId = () => state.user?.id;
