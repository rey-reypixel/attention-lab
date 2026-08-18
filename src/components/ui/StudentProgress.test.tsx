import { render, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { StudentProgress } from './StudentProgress';
import { fetchStudentProgress } from '../../services/progressService';
import type { ProgressEntry } from '../../types/progress';

vi.mock('../../services/progressService', () => ({
  fetchStudentProgress: vi.fn(),
}));

const mockedFetch = vi.mocked(fetchStudentProgress);

const entry = (topic: string, mastery: number): ProgressEntry => ({
  topic,
  mastery_score: mastery,
  confusion_score: 0,
});

describe('StudentProgress', () => {
  beforeEach(() => {
    mockedFetch.mockReset();
    mockedFetch.mockResolvedValue([]);
    vi.spyOn(console, 'error').mockImplementation(() => {});
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it('lists every tracked topic', async () => {
    render(<StudentProgress />);

    expect(await screen.findByText('Softmax')).toBeInTheDocument();
    expect(screen.getByText('Positional Encoding')).toBeInTheDocument();
    expect(screen.getByText('QKV Matrices')).toBeInTheDocument();
  });

  it('starts every topic at zero before any data arrives', async () => {
    render(<StudentProgress />);

    expect(await screen.findAllByText('0/10')).toHaveLength(3);
  });

  it('averages the mastery scores logged against a topic', async () => {
    mockedFetch.mockResolvedValue([entry('softmax basics', 4), entry('softmax denominator', 6)]);
    render(<StudentProgress />);

    expect(await screen.findByText('5/10')).toBeInTheDocument();
  });

  it('announces a level up once a topic clears the mastery threshold', async () => {
    mockedFetch.mockResolvedValue([entry('softmax basics', 9)]);
    render(<StudentProgress />);

    expect(await screen.findByText(/level up in softmax/i)).toBeInTheDocument();
  });

  it('stays quiet while every topic is below the threshold', async () => {
    mockedFetch.mockResolvedValue([entry('softmax basics', 5)]);
    render(<StudentProgress />);

    expect(await screen.findByText('5/10')).toBeInTheDocument();
    expect(screen.queryByText(/level up/i)).not.toBeInTheDocument();
  });

  it('keeps rendering when the progress request fails', async () => {
    mockedFetch.mockRejectedValue(new Error('offline'));
    render(<StudentProgress />);

    expect(await screen.findByText('Softmax')).toBeInTheDocument();
  });

  it('re-polls on an interval', async () => {
    vi.useFakeTimers();
    render(<StudentProgress />);

    await vi.advanceTimersByTimeAsync(5000);

    expect(mockedFetch.mock.calls.length).toBeGreaterThan(1);
  });

  it('stops polling once unmounted', async () => {
    const clearIntervalSpy = vi.spyOn(globalThis, 'clearInterval');
    const { unmount } = render(<StudentProgress />);

    await waitFor(() => expect(mockedFetch).toHaveBeenCalled());
    unmount();

    expect(clearIntervalSpy).toHaveBeenCalled();
  });
});
