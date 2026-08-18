import { render, screen, within } from '@testing-library/react';
import { describe, expect, it } from 'vitest';

import { MatrixVisualizer } from './MatrixVisualizer';

describe('MatrixVisualizer', () => {
  const matrix = [
    [0.1, 0.9],
    [0.5, 0.5],
  ];

  it('renders its title', () => {
    render(<MatrixVisualizer title="Attention Weights" data={matrix} />);

    expect(screen.getByRole('heading', { name: 'Attention Weights' })).toBeInTheDocument();
  });

  it('renders every cell to two decimal places', () => {
    render(<MatrixVisualizer title="Q" data={matrix} />);

    expect(screen.getByText('0.10')).toBeInTheDocument();
    expect(screen.getByText('0.90')).toBeInTheDocument();
    expect(screen.getAllByText('0.50')).toHaveLength(2);
  });

  it('renders row and column labels when supplied', () => {
    render(
      <MatrixVisualizer title="Scores" data={matrix} rowLabels={['the', 'cat']} colLabels={['the', 'cat']} />
    );

    expect(screen.getAllByText('the')).toHaveLength(2);
    expect(screen.getAllByText('cat')).toHaveLength(2);
  });

  it('exposes the unrounded value as a cell tooltip', () => {
    const { container } = render(<MatrixVisualizer title="Q" data={[[0.123456]]} />);
    const cell = within(container).getByText('0.12');

    expect(cell).toHaveAttribute('title', 'Value: 0.123456');
  });

  it('renders nothing but the title for an empty matrix', () => {
    render(<MatrixVisualizer title="Empty" data={[]} />);

    expect(screen.getByRole('heading', { name: 'Empty' })).toBeInTheDocument();
    expect(screen.queryByTitle(/^Value:/)).not.toBeInTheDocument();
  });
});
