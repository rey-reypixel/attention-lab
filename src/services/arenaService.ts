import { apiClient } from './apiClient';
import type {
  BountyResult,
  ChallengeVerdict,
  DetectivePuzzle,
  FixerPuzzle,
} from '../types/arena';

export const submitBounty = async (
  text: string,
  dimension: number
): Promise<BountyResult> => {
  const response = await apiClient.post<BountyResult>('/arena/submit', {
    text,
    dimension,
  });

  return response.data;
};

export const startDetectiveGame = async (): Promise<DetectivePuzzle> => {
  const response = await apiClient.get<DetectivePuzzle>('/arena/detective/start');
  return response.data;
};

export const submitDetectiveGuess = async (guess: string): Promise<ChallengeVerdict> => {
  const response = await apiClient.post<ChallengeVerdict>(
    `/arena/detective/guess?guess=${guess}`
  );

  return response.data;
};

export const startFixerGame = async (sentence: string): Promise<FixerPuzzle> => {
  const response = await apiClient.get<FixerPuzzle>(
    `/arena/fixer/start?sentence=${sentence}`
  );

  return response.data;
};

export const submitFixerDiagnosis = async (
  diagnosis: string
): Promise<ChallengeVerdict> => {
  const response = await apiClient.post<ChallengeVerdict>(
    `/arena/fixer/diagnose?diagnosis=${encodeURIComponent(diagnosis)}`
  );

  return response.data;
};
