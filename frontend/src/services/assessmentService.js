import apiClient from './apiClient';

export const assessmentService = {
  /** Grades a question on the server. `selected` = option ids, `text` = typed answer. */
  async answer({ learnerId = 1, problemId, selected = [], text = null, sessionId = null }) {
    return await apiClient.post('/assessments/answer', {
      learner_id: learnerId,
      problem_id: problemId,
      selected,
      text,
      session_id: sessionId,
    });
  },

  /** Starts (or resumes) the timed Quick Check. The server owns the clock. */
  async startSession(learnerId = 1) {
    return await apiClient.post('/assessments/sessions', { learner_id: learnerId });
  },

  async getSession(sessionId, learnerId = 1) {
    return await apiClient.get(`/assessments/sessions/${sessionId}`, { params: { learner_id: learnerId } });
  },

  async finishSession(sessionId, learnerId = 1) {
    return await apiClient.post(`/assessments/sessions/${sessionId}/finish`, null, { params: { learner_id: learnerId } });
  },
};
