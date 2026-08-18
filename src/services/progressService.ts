import { apiClient } from './apiClient';
import type { ProgressEntry } from '../types/progress';

/** Per-learner mastery and confusion scores. */
export const fetchStudentProgress = async (): Promise<ProgressEntry[]> => {
  const response = await apiClient.get<ProgressEntry[]>('/student/progress');
  return response.data;
};

/** Class-wide interaction log backing the teacher dashboard. */
export const fetchTeacherStats = async (): Promise<ProgressEntry[]> => {
  const response = await apiClient.get<ProgressEntry[]>('/teacher/stats');
  return response.data;
};

export const clearTeacherStats = async (): Promise<void> => {
  await apiClient.post('/teacher/clear');
};
