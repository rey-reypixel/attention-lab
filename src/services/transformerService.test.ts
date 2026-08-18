import { beforeEach, describe, expect, it, vi } from 'vitest';

import { apiClient } from './apiClient';
import { calculateAttention } from './transformerService';

vi.mock('./apiClient', () => ({
  apiClient: { post: vi.fn(), get: vi.fn() },
}));

const mockedPost = vi.mocked(apiClient.post);

describe('calculateAttention', () => {
  beforeEach(() => {
    mockedPost.mockReset();
  });

  it('posts the sentence and dimension to the calculate endpoint', async () => {
    mockedPost.mockResolvedValue({ data: [] });

    await calculateAttention('the cat sat', 8);

    expect(mockedPost).toHaveBeenCalledWith('/transformer/calculate', {
      text: 'the cat sat',
      dimension: 8,
    });
  });

  it('returns one entry per attention head', async () => {
    mockedPost.mockResolvedValue({ data: [{ headIndex: 0 }, { headIndex: 1 }] });

    const heads = await calculateAttention('the cat sat', 4);

    expect(heads).toHaveLength(2);
    expect(heads[1].headIndex).toBe(1);
  });

  it('propagates transport failures to the caller', async () => {
    mockedPost.mockRejectedValue(new Error('connection refused'));

    await expect(calculateAttention('the cat sat', 4)).rejects.toThrow('connection refused');
  });
});
