import { apiClient } from './apiClient';
import type { AttentionState } from '../types/transformer';

/** Run a sentence through the engine and return one entry per attention head. */
export const calculateAttention = async (
  text: string,
  dimension: number
): Promise<AttentionState[]> => {
  const response = await apiClient.post<AttentionState[]>('/transformer/calculate', {
    text,
    dimension,
  });

  return response.data;
};
