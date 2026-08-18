import type { Matrix } from './transformer';

export type GameMode = 'bounty' | 'detective' | 'fixer';

export interface ArenaTensors {
  attention_weights: Matrix;
  raw_scores: Matrix;
}

export interface BountyResult {
  won: boolean;
  message: string;
  max_attention: number;
  tensors: ArenaTensors;
}

export interface DetectivePuzzle {
  hint: string;
  attention_weights: Matrix;
  labels: string[];
}

export interface FixerPuzzle {
  message: string;
  hint: string;
  tensors: ArenaTensors;
}

/** Shared shape returned by both the detective guess and fixer diagnosis endpoints. */
export interface ChallengeVerdict {
  correct: boolean;
  message: string;
}
