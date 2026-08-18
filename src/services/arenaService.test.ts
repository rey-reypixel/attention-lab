import { beforeEach, describe, expect, it, vi } from 'vitest';

import { apiClient } from './apiClient';
import {
  startDetectiveGame,
  startFixerGame,
  submitBounty,
  submitDetectiveGuess,
  submitFixerDiagnosis,
} from './arenaService';

vi.mock('./apiClient', () => ({
  apiClient: { post: vi.fn(), get: vi.fn() },
}));

const mockedGet = vi.mocked(apiClient.get);
const mockedPost = vi.mocked(apiClient.post);

describe('arenaService', () => {
  beforeEach(() => {
    mockedGet.mockReset();
    mockedPost.mockReset();
    mockedGet.mockResolvedValue({ data: {} });
    mockedPost.mockResolvedValue({ data: {} });
  });

  it('submits a bounty attempt with its sentence and dimension', async () => {
    await submitBounty('the cat sat', 4);

    expect(mockedPost).toHaveBeenCalledWith('/arena/submit', {
      text: 'the cat sat',
      dimension: 4,
    });
  });

  it('starts a detective puzzle', async () => {
    await startDetectiveGame();

    expect(mockedGet).toHaveBeenCalledWith('/arena/detective/start');
  });

  it('submits a detective guess', async () => {
    await submitDetectiveGuess('the cat sat');

    expect(mockedPost).toHaveBeenCalledWith(expect.stringContaining('/arena/detective/guess'));
  });

  it('starts a fixer puzzle for the given sentence', async () => {
    await startFixerGame('Break the matrix');

    expect(mockedGet).toHaveBeenCalledWith(expect.stringContaining('/arena/fixer/start'));
  });

  it('escapes the diagnosis it submits', async () => {
    await submitFixerDiagnosis('missing causal mask & scaling');

    expect(mockedPost).toHaveBeenCalledWith(
      '/arena/fixer/diagnose?diagnosis=missing%20causal%20mask%20%26%20scaling'
    );
  });
});
