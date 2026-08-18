import { beforeEach, describe, expect, it, vi } from 'vitest';

import { apiClient } from './apiClient';
import { clearTeacherStats, fetchStudentProgress, fetchTeacherStats } from './progressService';

vi.mock('./apiClient', () => ({
  apiClient: { post: vi.fn(), get: vi.fn() },
}));

const mockedGet = vi.mocked(apiClient.get);
const mockedPost = vi.mocked(apiClient.post);

describe('progressService', () => {
  beforeEach(() => {
    mockedGet.mockReset();
    mockedPost.mockReset();
  });

  it('reads learner progress from the student endpoint', async () => {
    mockedGet.mockResolvedValue({ data: [{ topic: 'Softmax', mastery_score: 9 }] });

    const progress = await fetchStudentProgress();

    expect(mockedGet).toHaveBeenCalledWith('/student/progress');
    expect(progress[0].mastery_score).toBe(9);
  });

  it('reads the class log from the teacher endpoint', async () => {
    mockedGet.mockResolvedValue({ data: [] });

    await fetchTeacherStats();

    expect(mockedGet).toHaveBeenCalledWith('/teacher/stats');
  });

  it('clears the class log', async () => {
    mockedPost.mockResolvedValue({ data: null });

    await clearTeacherStats();

    expect(mockedPost).toHaveBeenCalledWith('/teacher/clear');
  });
});
