import { beforeEach, describe, expect, it, vi } from 'vitest';

import { calculateAttention } from '../services/transformerService';
import { useModelStore } from './useModelStore';
import type { AttentionState } from '../types/transformer';

vi.mock('../services/transformerService', () => ({
  calculateAttention: vi.fn(),
}));

const mockedCalculate = vi.mocked(calculateAttention);

const head = (headIndex: number) => ({ headIndex }) as AttentionState;

const initialState = {
  heads: null,
  activeHeadIndex: 0,
  dimension: 4,
  isLoading: false,
  viewMode: 'student' as const,
};

describe('useModelStore', () => {
  beforeEach(() => {
    mockedCalculate.mockReset();
    useModelStore.setState(initialState);
    vi.spyOn(console, 'error').mockImplementation(() => {});
  });

  it('starts with no heads and the default dimension', () => {
    const state = useModelStore.getState();

    expect(state.heads).toBeNull();
    expect(state.dimension).toBe(4);
    expect(state.isLoading).toBe(false);
  });

  it('toggles between the student and teacher views', () => {
    useModelStore.getState().toggleView();
    expect(useModelStore.getState().viewMode).toBe('teacher');

    useModelStore.getState().toggleView();
    expect(useModelStore.getState().viewMode).toBe('student');
  });

  it('runs the calculation at the currently selected dimension', async () => {
    mockedCalculate.mockResolvedValue([head(0)]);
    useModelStore.getState().setDimension(10);

    await useModelStore.getState().runCalculation('the cat sat');

    expect(mockedCalculate).toHaveBeenCalledWith('the cat sat', 10);
  });

  it('stores the returned heads and clears the loading flag', async () => {
    mockedCalculate.mockResolvedValue([head(0), head(1)]);

    await useModelStore.getState().runCalculation('the cat sat');

    expect(useModelStore.getState().heads).toHaveLength(2);
    expect(useModelStore.getState().isLoading).toBe(false);
  });

  it('resets the active head so a shorter result cannot be indexed out of range', async () => {
    mockedCalculate.mockResolvedValue([head(0), head(1)]);
    useModelStore.getState().setActiveHead(1);

    await useModelStore.getState().runCalculation('the cat sat');

    expect(useModelStore.getState().activeHeadIndex).toBe(0);
  });

  it('clears the loading flag when the engine rejects', async () => {
    mockedCalculate.mockRejectedValue(new Error('offline'));

    await useModelStore.getState().runCalculation('the cat sat');

    expect(useModelStore.getState().isLoading).toBe(false);
    expect(useModelStore.getState().heads).toBeNull();
  });
});
