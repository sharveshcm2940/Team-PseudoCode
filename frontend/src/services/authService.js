import apiClient from './apiClient';
import { authStore } from './authStore';

export const authService = {
  async login({ studentId, password }) {
    const res = await apiClient.post('/auth/login', { student_id: studentId, password });
    authStore.setSession(res.data);
    return res.data;
  },
  async register({ studentId, fullName, email, password }) {
    const res = await apiClient.post('/auth/register', { student_id: studentId, full_name: fullName, email, password });
    authStore.setSession(res.data);
    return res.data;
  },
  logout() {
    authStore.clear();
  },
};
