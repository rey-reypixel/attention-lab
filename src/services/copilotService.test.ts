import { beforeEach, describe, expect, it, vi } from 'vitest';

import { apiClient } from './apiClient';
import { askCopilot } from './copilotService';

vi.mock('./apiClient', () => ({
  apiClient: { post: vi.fn(), get: vi.fn() },
}));

const mockedPost = vi.mocked(apiClient.post);

describe('askCopilot', () => {
  beforeEach(() => {
    mockedPost.mockReset();
    vi.spyOn(console, 'error').mockImplementation(() => {});
  });

  it('sends the prompt along with the active tensor context', async () => {
    mockedPost.mockResolvedValue({ data: { message: 'Consider the denominator.' } });
    const context = { headIndex: 0 } as never;

    await askCopilot('Why is softmax a fraction?', context);

    expect(mockedPost).toHaveBeenCalledWith('/copilot/ask', {
      userPrompt: 'Why is softmax a fraction?',
      tensorContext: context,
    });
  });

  it('returns the engine reply on success', async () => {
    mockedPost.mockResolvedValue({ data: { message: 'Consider the denominator.' } });

    await expect(askCopilot('why?', null)).resolves.toEqual({
      message: 'Consider the denominator.',
    });
  });

  it('degrades to an explanatory message when the engine is unreachable', async () => {
    mockedPost.mockRejectedValue(new Error('ECONNREFUSED'));

    const reply = await askCopilot('why?', null);

    expect(reply.message).toMatch(/unable to reach the python engine/i);
  });
});
