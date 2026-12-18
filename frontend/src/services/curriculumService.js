import apiClient from './apiClient';

export const COURSE_ID = 'web_mobile_app_dev';

export const curriculumService = {
  /** Topics, modules, prerequisites and activity ids for the course. */
  async getCourseTopics(courseId = COURSE_ID) {
    return await apiClient.get(`/courses/${courseId}/topics`);
  },

  /** Activities, optionally filtered by topic id. */
  async getProblems(conceptId = null) {
    const params = conceptId ? { concept_id: conceptId } : {};
    return await apiClient.get('/problems', { params });
  },

  /** Full workspace details for one activity: description, starter code, visible checks. */
  async getProblemDetail(problemId) {
    return await apiClient.get(`/problems/${problemId}`);
  },
};
