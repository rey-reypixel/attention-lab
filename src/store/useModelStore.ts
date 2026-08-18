import { create } from 'zustand';

import { calculateAttention } from '../services/transformerService';
import type { AttentionState } from '../types/transformer';

export type ViewMode = 'student' | 'teacher';

interface ModelStore {
  heads: AttentionState[] | null;
  activeHeadIndex: number;
  dimension: number;
  isLoading: boolean;
  viewMode: ViewMode;
  runCalculation: (text: string) => Promise<void>;
  setDimension: (dimension: number) => void;
  setActiveHead: (index: number) => void;
  toggleView: () => void;
}

export const useModelStore = create<ModelStore>((set, get) => ({
  heads: null,
  activeHeadIndex: 0,
  dimension: 4,
  isLoading: false,
  viewMode: 'student',

  runCalculation: async (text: string) => {
    set({ isLoading: true });

    try {
      const heads = await calculateAttention(text, get().dimension);
      set({ heads, activeHeadIndex: 0, isLoading: false });
    } catch (error) {
      console.error(error);
      set({ isLoading: false });
    }
  },

  setDimension: (dimension) => set({ dimension }),
  setActiveHead: (index) => set({ activeHeadIndex: index }),
  toggleView: () =>
    set((state) => ({
      viewMode: state.viewMode === 'student' ? 'teacher' : 'student',
    })),
}));
