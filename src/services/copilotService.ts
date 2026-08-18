import { apiClient } from './apiClient';
import type { AttentionState } from '../types/transformer';
import type { CopilotReply } from '../types/progress';

export const askCopilot = async (
  prompt: string,
  state: AttentionState | null
): Promise<CopilotReply> => {
  try {
    const response = await apiClient.post<CopilotReply>('/copilot/ask', {
      userPrompt: prompt,
      tensorContext: state,
    });

    return response.data;
  } catch (error) {
    console.error('Copilot API Error:', error);

    return {
      message:
        'System Error: Unable to reach the Python engine. Is FastAPI running on port 8000?',
    };
  }
};
