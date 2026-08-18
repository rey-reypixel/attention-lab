import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import { TransformerInput } from './TransformerInput';
import { calculateAttention } from '../../services/transformerService';
import { useModelStore } from '../../store/useModelStore';

vi.mock('../../services/transformerService', () => ({
  calculateAttention: vi.fn(),
}));

const mockedCalculate = vi.mocked(calculateAttention);

describe('TransformerInput', () => {
  beforeEach(() => {
    mockedCalculate.mockReset();
    mockedCalculate.mockResolvedValue([]);
    useModelStore.setState({ heads: null, dimension: 4, isLoading: false });
  });

  it('runs the sentence through the store when the button is pressed', async () => {
    const user = userEvent.setup();
    render(<TransformerInput />);

    await user.type(screen.getByPlaceholderText(/enter a sentence/i), 'the cat sat');
    await user.click(screen.getByRole('button', { name: /run tensors/i }));

    expect(mockedCalculate).toHaveBeenCalledWith('the cat sat', 4);
  });

  it('runs the sentence when Enter is pressed in the field', async () => {
    const user = userEvent.setup();
    render(<TransformerInput />);

    await user.type(screen.getByPlaceholderText(/enter a sentence/i), 'the cat sat{Enter}');

    expect(mockedCalculate).toHaveBeenCalledWith('the cat sat', 4);
  });

  it('ignores a blank or whitespace-only sentence', async () => {
    const user = userEvent.setup();
    render(<TransformerInput />);

    await user.type(screen.getByPlaceholderText(/enter a sentence/i), '   ');
    await user.click(screen.getByRole('button', { name: /run tensors/i }));

    expect(mockedCalculate).not.toHaveBeenCalled();
  });

  it('sends the dimension currently selected on the slider', async () => {
    const user = userEvent.setup();
    useModelStore.setState({ dimension: 12 });
    render(<TransformerInput />);

    await user.type(screen.getByPlaceholderText(/enter a sentence/i), 'the cat sat');
    await user.click(screen.getByRole('button', { name: /run tensors/i }));

    expect(mockedCalculate).toHaveBeenCalledWith('the cat sat', 12);
  });

  it('labels the dimension slider with its current value', () => {
    useModelStore.setState({ dimension: 8 });
    render(<TransformerInput />);

    expect(screen.getByLabelText(/dimension: 8/i)).toHaveValue('8');
  });

  it('disables the run control while a calculation is in flight', () => {
    useModelStore.setState({ isLoading: true });
    render(<TransformerInput />);

    expect(screen.getByRole('button', { name: /calculating/i })).toBeDisabled();
  });
});
