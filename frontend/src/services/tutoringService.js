import apiClient from './apiClient';
import { currentLearnerId } from './authStore';

export const tutoringService = {
  /**
   * Requests a scaffolded hint (tiers 1-4) from the tutor. The backend uses the local Ollama
   * model when available and built-in templates otherwise. The result is wording, never a grade.
   */
  async requestScaffold({ learnerId = currentLearnerId(), problemId, currentCode, requestedLevel, compilerError, failingTestInput }) {
    const res = await apiClient.post('/tutoring/hint', {
      student_id: learnerId,
      activity_id: problemId,
      scaffold_level: requestedLevel,
      current_code: currentCode,
      compiler_error: compilerError || null,
      failing_input: failingTestInput || null,
    });
    const d = res.data;
    return {
      success: res.success,
      data: {
        level: d.scaffold_level,
        title: `Tier ${d.scaffold_level} hint`,
        hint_text: d.actionable_next_step ? `${d.content}\n\nNext step: ${d.actionable_next_step}` : d.content,
        code_snippet: null,
        is_llm_generated: !d.is_fallback,
        pedagogical_strategy: d.pedagogical_strategy,
      },
    };
  },

  /** Diagnoses likely misconceptions from student code and errors (rule-based). */
  async diagnoseMisconceptions({ code, problemId, compilerError, failingTestInput }) {
    return await apiClient.post('/tutoring/diagnose', {
      code,
      problem_id: problemId,
      compiler_error: compilerError,
      failing_test_input: failingTestInput,
    });
  },
};
