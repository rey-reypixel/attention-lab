import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import { Arena } from './Arena';
import {
  startDetectiveGame,
  startFixerGame,
  submitBounty,
  submitDetectiveGuess,
  submitFixerDiagnosis,
} from '../../services/arenaService';

vi.mock('../../services/arenaService', () => ({
  submitBounty: vi.fn(),
  startDetectiveGame: vi.fn(),
  submitDetectiveGuess: vi.fn(),
  startFixerGame: vi.fn(),
  submitFixerDiagnosis: vi.fn(),
}));

const mockedSubmitBounty = vi.mocked(submitBounty);
const mockedStartDetective = vi.mocked(startDetectiveGame);
const mockedSubmitGuess = vi.mocked(submitDetectiveGuess);
const mockedStartFixer = vi.mocked(startFixerGame);
const mockedSubmitDiagnosis = vi.mocked(submitFixerDiagnosis);

const tensors = {
  attention_weights: [
    [0.98, 0.02],
    [0.5, 0.5],
  ],
  raw_scores: [
    [1, 0],
    [0, 1],
  ],
};

const chooseMode = async (user: ReturnType<typeof userEvent.setup>, value: string) => {
  await user.selectOptions(screen.getByLabelText(/challenge/i), value);
};

describe('Arena', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.spyOn(console, 'error').mockImplementation(() => {});
    mockedSubmitBounty.mockResolvedValue({
      won: true,
      message: 'The softmax is saturated.',
      max_attention: 0.98,
      tensors,
    });
    mockedStartDetective.mockResolvedValue({
      hint: 'Three tokens, one dominant.',
      attention_weights: tensors.attention_weights,
      labels: ['the', 'cat'],
    });
    mockedSubmitGuess.mockResolvedValue({ correct: true, message: 'Exactly right.' });
    mockedStartFixer.mockResolvedValue({
      message: 'Weights do not sum to one.',
      hint: 'Something is missing before the softmax.',
      tensors,
    });
    mockedSubmitDiagnosis.mockResolvedValue({ correct: false, message: 'Not quite.' });
  });

  it('opens on the bounty challenge', () => {
    render(<Arena />);

    expect(screen.getByRole('heading', { name: /saturate the softmax/i })).toBeInTheDocument();
    expect(screen.getByText(/run a sentence to generate tensors/i)).toBeInTheDocument();
  });

  it('submits a bounty attempt and reports the verdict', async () => {
    const user = userEvent.setup();
    render(<Arena />);

    await user.type(screen.getByPlaceholderText(/enter your sentence/i), 'the cat sat');
    await user.click(screen.getByRole('button', { name: /submit to arena/i }));

    expect(mockedSubmitBounty).toHaveBeenCalledWith('the cat sat', 4);
    expect(await screen.findByText('The softmax is saturated.')).toBeInTheDocument();
    expect(screen.getByText(/98\.0%/)).toBeInTheDocument();
  });

  it('ignores a blank bounty submission', async () => {
    const user = userEvent.setup();
    render(<Arena />);

    await user.click(screen.getByRole('button', { name: /submit to arena/i }));

    expect(mockedSubmitBounty).not.toHaveBeenCalled();
  });

  it('keeps rendering when a bounty submission fails', async () => {
    const user = userEvent.setup();
    mockedSubmitBounty.mockRejectedValue(new Error('offline'));
    render(<Arena />);

    await user.type(screen.getByPlaceholderText(/enter your sentence/i), 'the cat sat');
    await user.click(screen.getByRole('button', { name: /submit to arena/i }));

    await waitFor(() => expect(mockedSubmitBounty).toHaveBeenCalled());
    expect(screen.getByRole('heading', { name: /saturate the softmax/i })).toBeInTheDocument();
  });

  it('fetches a detective puzzle on request', async () => {
    const user = userEvent.setup();
    render(<Arena />);

    await chooseMode(user, 'detective');
    await user.click(screen.getByRole('button', { name: /generate new puzzle/i }));

    expect(await screen.findByText(/three tokens, one dominant/i)).toBeInTheDocument();
  });

  it('grades a detective guess', async () => {
    const user = userEvent.setup();
    render(<Arena />);

    await chooseMode(user, 'detective');
    await user.click(screen.getByRole('button', { name: /generate new puzzle/i }));
    await user.type(await screen.findByPlaceholderText(/guess the exact sentence/i), 'the cat');
    await user.click(screen.getByRole('button', { name: /submit guess/i }));

    expect(mockedSubmitGuess).toHaveBeenCalledWith('the cat');
    expect(await screen.findByText('Exactly right.')).toBeInTheDocument();
  });

  it('ignores an empty detective guess', async () => {
    const user = userEvent.setup();
    render(<Arena />);

    await chooseMode(user, 'detective');
    await user.click(screen.getByRole('button', { name: /generate new puzzle/i }));
    await user.click(await screen.findByRole('button', { name: /submit guess/i }));

    expect(mockedSubmitGuess).not.toHaveBeenCalled();
  });

  it('deploys a fixer puzzle for the sentence under test', async () => {
    const user = userEvent.setup();
    render(<Arena />);

    await chooseMode(user, 'fixer');
    await user.click(screen.getByRole('button', { name: /deploy bugged code/i }));

    expect(mockedStartFixer).toHaveBeenCalledWith('Break the matrix');
    expect(await screen.findByText(/something is missing before the softmax/i)).toBeInTheDocument();
  });

  it('grades a fixer diagnosis', async () => {
    const user = userEvent.setup();
    render(<Arena />);

    await chooseMode(user, 'fixer');
    await user.click(screen.getByRole('button', { name: /deploy bugged code/i }));
    await user.type(await screen.findByPlaceholderText(/causal mask/i), 'no scaling');
    await user.click(screen.getByRole('button', { name: /push fix/i }));

    expect(mockedSubmitDiagnosis).toHaveBeenCalledWith('no scaling');
    expect(await screen.findByText('Not quite.')).toBeInTheDocument();
  });

  it('hides the bounty proof panel outside the bounty challenge', async () => {
    const user = userEvent.setup();
    render(<Arena />);

    await chooseMode(user, 'detective');

    expect(screen.queryByText(/run a sentence to generate tensors/i)).not.toBeInTheDocument();
  });
});
