import React from 'react';
import { render, screen } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { RequireAuth } from '../components/auth/AuthContext';
import { authStore, getToken, currentLearnerId } from '../services/authStore';
import apiClient from '../services/apiClient';

const learner = { id: 7, student_id: 'S7', full_name: 'Test' };

beforeEach(() => authStore.clear());

describe('auth store', () => {
  it('keeps and clears the session', () => {
    authStore.setSession({ token: 't1', learner });
    expect(getToken()).toBe('t1');
    expect(currentLearnerId()).toBe(7);
    authStore.clear();
    expect(getToken()).toBeNull();
    expect(currentLearnerId()).toBeUndefined();
  });
});

describe('RequireAuth', () => {
  const tree = () => (
    <MemoryRouter initialEntries={['/private']}>
      <Routes>
        <Route path="/login" element={<p>login page</p>} />
        <Route path="/private" element={<RequireAuth><p>secret</p></RequireAuth>} />
      </Routes>
    </MemoryRouter>
  );

  it('redirects signed-out visitors to /login', () => {
    render(tree());
    expect(screen.getByText('login page')).toBeTruthy();
    expect(screen.queryByText('secret')).toBeNull();
  });

  it('shows the page when signed in', () => {
    authStore.setSession({ token: 't', learner });
    render(tree());
    expect(screen.getByText('secret')).toBeTruthy();
  });
});

describe('api client', () => {
  const stub = (status, data = {}) => (config) =>
    status < 400
      ? Promise.resolve({ data, status, config, headers: {}, statusText: 'OK' })
      : Promise.reject({ config, response: { status, data, headers: {}, config } });

  it('sends the bearer token', async () => {
    authStore.setSession({ token: 'abc', learner });
    let seen;
    await apiClient.get('/x', { adapter: (c) => { seen = c.headers.Authorization; return stub(200)(c); } });
    expect(seen).toBe('Bearer abc');
  });

  it('drops the session when the server says 401', async () => {
    authStore.setSession({ token: 'abc', learner });
    await expect(apiClient.get('/x', { adapter: stub(401, { message: 'Sign in' }) })).rejects.toMatchObject({ status: 401 });
    expect(getToken()).toBeNull();
  });

  it('normalises server errors', async () => {
    await expect(apiClient.get('/x', { adapter: stub(409, { message: 'Already answered' }) })).rejects.toMatchObject({ message: 'Already answered', status: 409 });
  });
});
