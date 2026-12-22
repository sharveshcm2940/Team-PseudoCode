import apiClient from './apiClient';
import { currentLearnerId } from './authStore';

export const learnerService = {
  async getProfile(learnerId = currentLearnerId()) {
    return await apiClient.get(`/learners/${learnerId}/profile`);
  },

  /** Estimated mastery per topic (BKT estimate, not a grade). */
  async getMastery(learnerId = currentLearnerId()) {
    return await apiClient.get(`/learners/${learnerId}/mastery`);
  },

  /** Paginated attempt history, optionally filtered by topic id. */
  async getAttempts(learnerId = currentLearnerId(), { topicId = null, limit = 20, offset = 0 } = {}) {
    const params = { limit, offset };
    if (topicId) params.topic_id = topicId;
    return await apiClient.get(`/learners/${learnerId}/attempts`, { params });
  },

  /** Evidence-linked knowledge-gap report. */
  async getReport(learnerId = currentLearnerId()) {
    return await apiClient.get(`/learners/${learnerId}/report`);
  },
};
