import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it } from 'vitest';

import { HeadSelector } from './HeadSelector';
import { useModelStore } from '../../store/useModelStore';
import type { AttentionState } from '../../types/transformer';

const head = (headIndex: number) => ({ headIndex }) as AttentionState;

describe('HeadSelector', () => {
  beforeEach(() => {
    useModelStore.setState({ heads: null, activeHeadIndex: 0 });
  });

  it('renders nothing before any calculation has run', () => {
    const { container } = render(<HeadSelector />);

    expect(container).toBeEmptyDOMElement();
  });

  it('lists one option per attention head', () => {
    useModelStore.setState({ heads: [head(0), head(1), head(2)] });
    render(<HeadSelector />);

    expect(screen.getAllByRole('option')).toHaveLength(3);
  });

  it('is labelled and reflects the active head', () => {
    useModelStore.setState({ heads: [head(0), head(1)], activeHeadIndex: 1 });
    render(<HeadSelector />);

    expect(screen.getByLabelText(/active attention head/i)).toHaveValue('1');
  });

  it('updates the store when a different head is chosen', async () => {
    const user = userEvent.setup();
    useModelStore.setState({ heads: [head(0), head(1)] });
    render(<HeadSelector />);

    await user.selectOptions(screen.getByLabelText(/active attention head/i), '1');

    expect(useModelStore.getState().activeHeadIndex).toBe(1);
  });
});
