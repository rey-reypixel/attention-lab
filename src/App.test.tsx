import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import App from './App';
import { useModelStore } from './store/useModelStore';
import type { AttentionState, Matrix } from './types/transformer';

vi.mock('./services/progressService', () => ({
  fetchStudentProgress: vi.fn().mockResolvedValue([]),
  fetchTeacherStats: vi.fn().mockResolvedValue([]),
  clearTeacherStats: vi.fn().mockResolvedValue(undefined),
}));

vi.mock('./services/transformerService', () => ({
  calculateAttention: vi.fn().mockResolvedValue([]),
}));

vi.mock('./services/copilotService', () => ({
  askCopilot: vi.fn().mockResolvedValue({ message: 'ok' }),
}));

vi.mock('./services/arenaService', () => ({
  submitBounty: vi.fn(),
  startDetectiveGame: vi.fn(),
  submitDetectiveGuess: vi.fn(),
  startFixerGame: vi.fn(),
  submitFixerDiagnosis: vi.fn(),
}));

const square: Matrix = [
  [1, 0],
  [0, 1],
];

const head: AttentionState = {
  layerIndex: 0,
  headIndex: 0,
  tokens: [
    { id: 'a', text: 'the', position: 0 },
    { id: 'b', text: 'cat', position: 1 },
  ],
  embeddings: square,
  positionalEncoding: square,
  queries: square,
  keys: square,
  values: square,
  rawScores: square,
  maskedScores: square,
  attentionWeights: square,
  contextVector: square,
  finalOutput: square,
};

describe('App', () => {
  beforeEach(() => {
    useModelStore.setState({
      heads: null,
      activeHeadIndex: 0,
      dimension: 4,
      isLoading: false,
      viewMode: 'student',
    });
    vi.spyOn(console, 'error').mockImplementation(() => {});
  });

  it('prompts for a sentence before anything has been calculated', () => {
    render(<App />);

    expect(screen.getByText(/input a sentence to ignite/i)).toBeInTheDocument();
  });

  it('shows a progress message while a calculation is running', () => {
    useModelStore.setState({ isLoading: true });
    render(<App />);

    expect(screen.getByText(/processing numpy tensors/i)).toBeInTheDocument();
  });

  it('lays out the pipeline once heads arrive', () => {
    useModelStore.setState({ heads: [head] });
    render(<App />);

    expect(screen.getByRole('table', { name: 'Word Embeddings' })).toBeInTheDocument();
    expect(screen.getByRole('table', { name: 'Query (Q)' })).toBeInTheDocument();
    expect(screen.getByRole('table', { name: 'Masked Scores' })).toBeInTheDocument();
    expect(screen.getByRole('table', { name: 'Final Output' })).toBeInTheDocument();
  });

  it('labels the matrix rows with the sentence tokens', () => {
    useModelStore.setState({ heads: [head] });
    render(<App />);

    expect(screen.getAllByRole('rowheader', { name: 'the' }).length).toBeGreaterThan(0);
    expect(screen.getAllByRole('rowheader', { name: 'cat' }).length).toBeGreaterThan(0);
  });

  it('switches from the sandbox to the arena', async () => {
    const user = userEvent.setup();
    render(<App />);

    await user.click(screen.getByRole('button', { name: /the arena/i }));

    expect(screen.getByRole('heading', { name: /saturate the softmax/i })).toBeInTheDocument();
    expect(screen.queryByText(/input a sentence to ignite/i)).not.toBeInTheDocument();
  });

  it('switches to the teacher analytics view and back', async () => {
    const user = userEvent.setup();
    render(<App />);

    await user.click(screen.getByRole('button', { name: /view analytics/i }));
    expect(screen.getByRole('heading', { name: /class vibe check/i })).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /back to sandbox/i }));
    expect(screen.getByText(/input a sentence to ignite/i)).toBeInTheDocument();
  });

  it('keeps the copilot alongside the sandbox', () => {
    useModelStore.setState({ heads: [head] });
    render(<App />);

    expect(screen.getByRole('heading', { name: /socratic ai copilot/i })).toBeInTheDocument();
  });
});
