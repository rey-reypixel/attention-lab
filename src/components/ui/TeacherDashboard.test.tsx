import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import { TeacherDashboard } from './TeacherDashboard';
import { clearTeacherStats, fetchTeacherStats } from '../../services/progressService';
import type { ProgressEntry } from '../../types/progress';

vi.mock('../../services/progressService', () => ({
  fetchTeacherStats: vi.fn(),
  clearTeacherStats: vi.fn(),
}));

const mockedFetch = vi.mocked(fetchTeacherStats);
const mockedClear = vi.mocked(clearTeacherStats);

const entry = (topic: string, confusion: number, prompt = 'a question'): ProgressEntry => ({
  topic,
  prompt,
  mastery_score: 0,
  confusion_score: confusion,
});

describe('TeacherDashboard', () => {
  beforeEach(() => {
    mockedFetch.mockReset();
    mockedClear.mockReset();
    mockedFetch.mockResolvedValue([]);
    mockedClear.mockResolvedValue(undefined);
    vi.spyOn(console, 'error').mockImplementation(() => {});
  });

  it('reports an empty class before any interactions are logged', async () => {
    render(<TeacherDashboard />);

    expect(await screen.findByText(/0 interactions logged/i)).toBeInTheDocument();
  });

  it('counts the logged interactions', async () => {
    mockedFetch.mockResolvedValue([entry('Softmax', 5), entry('QKV', 3)]);
    render(<TeacherDashboard />);

    expect(await screen.findByText(/2 interactions logged/i)).toBeInTheDocument();
  });

  it('grades a heavily-confused topic as high difficulty', async () => {
    mockedFetch.mockResolvedValue([entry('Softmax denominator', 9)]);
    render(<TeacherDashboard />);

    expect(await screen.findByText('High')).toBeInTheDocument();
  });

  it('grades a well-understood topic as low difficulty', async () => {
    mockedFetch.mockResolvedValue([entry('Softmax denominator', 2)]);
    render(<TeacherDashboard />);

    expect(await screen.findByText('Low')).toBeInTheDocument();
  });

  it('leaves untouched topics ungraded', async () => {
    render(<TeacherDashboard />);

    expect(await screen.findAllByText('N/A')).toHaveLength(3);
  });

  it('raises a friction warning once the class average runs hot', async () => {
    mockedFetch.mockResolvedValue([entry('Softmax', 9), entry('QKV', 8)]);
    render(<TeacherDashboard />);

    expect(await screen.findByText(/high class friction/i)).toBeInTheDocument();
  });

  it('withholds the friction warning for a comfortable class', async () => {
    mockedFetch.mockResolvedValue([entry('Softmax', 2)]);
    render(<TeacherDashboard />);

    await waitFor(() => expect(screen.getByText(/1 interactions logged/i)).toBeInTheDocument());
    expect(screen.queryByText(/high class friction/i)).not.toBeInTheDocument();
  });

  it('streams the most recent roadblock first', async () => {
    mockedFetch.mockResolvedValue([
      entry('Softmax', 4, 'asked first'),
      entry('QKV', 4, 'asked second'),
    ]);
    render(<TeacherDashboard />);

    const prompts = await screen.findAllByText(/^asked/);
    expect(prompts.map((node) => node.textContent)).toEqual(['asked second', 'asked first']);
  });

  it('empties the stream when the log is cleared', async () => {
    const user = userEvent.setup();
    mockedFetch.mockResolvedValue([entry('Softmax', 4, 'asked first')]);
    render(<TeacherDashboard />);

    await screen.findByText('asked first');
    await user.click(screen.getByRole('button', { name: /clear all/i }));

    expect(mockedClear).toHaveBeenCalled();
    await waitFor(() => expect(screen.queryByText('asked first')).not.toBeInTheDocument());
  });

  it('keeps rendering when the stats request fails', async () => {
    mockedFetch.mockRejectedValue(new Error('offline'));
    render(<TeacherDashboard />);

    expect(await screen.findByText(/class vibe check/i)).toBeInTheDocument();
  });
});
