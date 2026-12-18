import apiClient from './apiClient';

const KEY = 'wm-faculty-key';
export const getFacultyKey = () => {
  try { return sessionStorage.getItem(KEY) || ''; } catch { return ''; }
};
export const setFacultyKey = (v) => {
  try { sessionStorage.setItem(KEY, v); } catch { /* ignore */ }
};
const headers = () => (getFacultyKey() ? { 'X-Faculty-Key': getFacultyKey() } : {});

export const facultyService = {
  async overview() {
    return await apiClient.get('/faculty/overview', { headers: headers() });
  },
  async studentReport(learnerId) {
    return await apiClient.get(`/faculty/students/${learnerId}/report`, { headers: headers() });
  },
  async listActivities() {
    return await apiClient.get('/faculty/activities', { headers: headers() });
  },
  async setVisibility(activityId, hiddenIds) {
    return await apiClient.put(`/faculty/activities/${activityId}/visibility`, { hidden_ids: hiddenIds }, { headers: headers() });
  },
  async getQuizSettings() {
    return await apiClient.get('/faculty/quiz-settings', { headers: headers() });
  },
  async setQuizSettings(timeLimitMinutes) {
    return await apiClient.put('/faculty/quiz-settings', { time_limit_minutes: timeLimitMinutes }, { headers: headers() });
  },
  async review(learnerId, { ruleCode, decision, note }) {
    return await apiClient.post(`/faculty/students/${learnerId}/reviews`, { rule_code: ruleCode, decision, note }, { headers: headers() });
  },
  /** Downloads the CSV with the access key header (a plain link could not send it). */
  async downloadCsv() {
    const res = await apiClient.get('/faculty/export.csv', { headers: headers(), responseType: 'blob', transformResponse: (d) => d });
    // The response interceptor returns `response.data`, which is the Blob here.
    const url = URL.createObjectURL(res);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'class-export.csv';
    a.click();
    URL.revokeObjectURL(url);
  },
};
