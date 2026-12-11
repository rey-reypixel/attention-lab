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

describe('MatrixVisualizer semantics', () => {
  const matrix = [
    [0.1, 0.9],
    [0.5, 0.4],
  ];

  it('exposes the grid as a table named after its title', () => {
    render(<MatrixVisualizer title="Attention Weights" data={matrix} />);

    expect(screen.getByRole('table', { name: 'Attention Weights' })).toBeInTheDocument();
  });

  it('marks column labels as column headers', () => {
    render(<MatrixVisualizer title="Scores" data={matrix} colLabels={['the', 'cat']} />);

    const headers = screen.getAllByRole('columnheader');
    expect(headers.map((h) => h.textContent)).toEqual(['the', 'cat']);
  });

  it('marks row labels as row headers', () => {
    render(<MatrixVisualizer title="Scores" data={matrix} rowLabels={['the', 'cat']} />);

    const headers = screen.getAllByRole('rowheader');
    expect(headers.map((h) => h.textContent)).toEqual(['the', 'cat']);
  });

  it('renders one row per matrix row', () => {
    render(<MatrixVisualizer title="Scores" data={matrix} />);

    expect(screen.getAllByRole('row')).toHaveLength(2);
  });
});
