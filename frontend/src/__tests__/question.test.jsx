import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import QuestionView from '../components/assessment/QuestionView';
import { assessmentService } from '../services/assessmentService';

const base = { id: 5, title: 'Q', difficulty: 'Easy', description_md: 'Pick **one**.' };
const mcq = { ...base, question: { format: 'mcq', multi: false, options: [{ id: 'a', text: 'Alpha' }, { id: 'b', text: 'Beta' }] } };
const multi = { ...base, question: { format: 'multi_select', multi: true, options: [{ id: 'a', text: 'Alpha' }, { id: 'b', text: 'Beta' }] } };

afterEach(() => vi.restoreAllMocks());

describe('QuestionView', () => {
  it('uses radios for single answers and checkboxes for multi-select', () => {
    const { unmount } = render(<QuestionView problem={mcq} learnerId={1} />);
    expect(screen.getAllByRole('radio')).toHaveLength(2);
    unmount();
    render(<QuestionView problem={multi} learnerId={1} />);
    expect(screen.getAllByRole('checkbox')).toHaveLength(2);
  });

  it('cannot submit before choosing', () => {
    render(<QuestionView problem={mcq} learnerId={1} />);
    expect(screen.getByRole('button', { name: /check answer/i }).disabled).toBe(true);
  });

  it('sends the choice to the server and shows its verdict and explanation', async () => {
    const spy = vi.spyOn(assessmentService, 'answer').mockResolvedValue({ data: { is_correct: false, score: 0, explanation: 'Because B.', estimated_mastery: 0.3, attempt_id: 1 } });
    render(<QuestionView problem={mcq} learnerId={1} sessionId={9} />);
    await userEvent.click(screen.getByLabelText('Alpha'));
    await userEvent.click(screen.getByRole('button', { name: /check answer/i }));
    await waitFor(() => expect(screen.getByText('Because B.')).toBeTruthy());
    expect(spy).toHaveBeenCalledWith(expect.objectContaining({ problemId: 5, selected: ['a'], sessionId: 9 }));
    expect(screen.getByText(/not quite/i)).toBeTruthy();
    expect(screen.getByText(/an estimate, not a grade/i)).toBeTruthy();
  });

  it('reports a server refusal without claiming the learner was wrong', async () => {
    vi.spyOn(assessmentService, 'answer').mockRejectedValue({ status: 409, message: 'Time is up' });
    const onError = vi.fn();
    render(<QuestionView problem={mcq} learnerId={1} onError={onError} />);
    await userEvent.click(screen.getByLabelText('Beta'));
    await userEvent.click(screen.getByRole('button', { name: /check answer/i }));
    await waitFor(() => expect(screen.getByRole('alert').textContent).toContain('Time is up'));
    expect(onError).toHaveBeenCalled();
    expect(screen.queryByText(/not quite/i)).toBeNull();
  });
});
