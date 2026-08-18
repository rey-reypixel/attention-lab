import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import { CopilotChat } from './CopilotChat';
import { askCopilot } from '../../services/copilotService';
import { useModelStore } from '../../store/useModelStore';
import type { AttentionState } from '../../types/transformer';

vi.mock('../../services/copilotService', () => ({
  askCopilot: vi.fn(),
}));

const mockedAsk = vi.mocked(askCopilot);

const ask = async (user: ReturnType<typeof userEvent.setup>, question: string) => {
  await user.type(screen.getByPlaceholderText(/why is the softmax/i), question);
  await user.click(screen.getByRole('button', { name: /send/i }));
};

describe('CopilotChat', () => {
  beforeEach(() => {
    mockedAsk.mockReset();
    mockedAsk.mockResolvedValue({ message: 'What does the denominator sum to?' });
    useModelStore.setState({ heads: null, activeHeadIndex: 0 });
  });

  it('invites a question before anything has been asked', () => {
    render(<CopilotChat />);

    expect(screen.getByText(/ask a question about the current tensor math/i)).toBeInTheDocument();
  });

  it('shows the question and the reply once it arrives', async () => {
    const user = userEvent.setup();
    render(<CopilotChat />);

    await ask(user, 'Why is softmax a fraction?');

    expect(screen.getByText('Why is softmax a fraction?')).toBeInTheDocument();
    expect(await screen.findByText('What does the denominator sum to?')).toBeInTheDocument();
  });

  it('clears the field after sending', async () => {
    const user = userEvent.setup();
    render(<CopilotChat />);

    await ask(user, 'Why is softmax a fraction?');

    expect(screen.getByPlaceholderText(/why is the softmax/i)).toHaveValue('');
  });

  it('ignores a blank question', async () => {
    const user = userEvent.setup();
    render(<CopilotChat />);

    await user.type(screen.getByPlaceholderText(/why is the softmax/i), '   ');
    await user.click(screen.getByRole('button', { name: /send/i }));

    expect(mockedAsk).not.toHaveBeenCalled();
  });

  it('sends the active head as context alongside the question', async () => {
    const user = userEvent.setup();
    const head = { headIndex: 1 } as AttentionState;
    useModelStore.setState({ heads: [{ headIndex: 0 } as AttentionState, head], activeHeadIndex: 1 });
    render(<CopilotChat />);

    await ask(user, 'Why is this row saturated?');

    expect(mockedAsk).toHaveBeenCalledWith('Why is this row saturated?', head);
  });

  it('sends a null context before any calculation has run', async () => {
    const user = userEvent.setup();
    render(<CopilotChat />);

    await ask(user, 'Where do I start?');

    expect(mockedAsk).toHaveBeenCalledWith('Where do I start?', null);
  });

  it('celebrates when the reply reports a high mastery score', async () => {
    const user = userEvent.setup();
    mockedAsk.mockResolvedValue({
      message: 'Exactly right. METADATA: [Softmax], [2], [9]',
    });
    render(<CopilotChat />);

    await ask(user, 'It normalises to one, right?');

    expect(await screen.findByText(/mastered Softmax/i)).toBeInTheDocument();
  });

  it('stays quiet when the mastery score is below the threshold', async () => {
    const user = userEvent.setup();
    mockedAsk.mockResolvedValue({
      message: 'Close. METADATA: [Softmax], [6], [3]',
    });
    render(<CopilotChat />);

    await ask(user, 'Is it just the biggest value?');

    await waitFor(() => expect(screen.getByText(/^Close\./)).toBeInTheDocument());
    expect(screen.queryByText(/mastered/i)).not.toBeInTheDocument();
  });

  it('renders a reply whose metadata is malformed', async () => {
    const user = userEvent.setup();
    mockedAsk.mockResolvedValue({ message: 'Think about it. METADATA: [broken' });
    render(<CopilotChat />);

    await ask(user, 'Why?');

    expect(await screen.findByText(/think about it/i)).toBeInTheDocument();
  });
});

describe('CopilotChat announcements', () => {
  beforeEach(() => {
    mockedAsk.mockReset();
    mockedAsk.mockResolvedValue({ message: 'What does the denominator sum to?' });
    useModelStore.setState({ heads: null, activeHeadIndex: 0 });
  });

  it('exposes the transcript as a polite live region', () => {
    render(<CopilotChat />);

    expect(screen.getByRole('log', { name: /copilot conversation/i })).toBeInTheDocument();
  });

  it('labels the question field', () => {
    render(<CopilotChat />);

    expect(screen.getByLabelText(/ask the copilot a question/i)).toBeInTheDocument();
  });

  it('marks the transcript busy while a reply is pending', async () => {
    const user = userEvent.setup();
    let release: (value: { message: string }) => void = () => {};
    mockedAsk.mockReturnValue(
      new Promise<{ message: string }>((resolve) => {
        release = resolve;
      })
    );
    render(<CopilotChat />);

    await ask(user, 'Why?');

    const log = screen.getByRole('log', { name: /copilot conversation/i });
    await waitFor(() => expect(log).toHaveAttribute('aria-busy', 'true'));
    expect(screen.getByRole('status')).toHaveTextContent(/analyzing tensors/i);

    release({ message: 'Because it normalises.' });
    await waitFor(() => expect(log).toHaveAttribute('aria-busy', 'false'));
  });
});
