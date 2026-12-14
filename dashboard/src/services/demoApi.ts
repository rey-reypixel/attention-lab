import { apiClient } from './apiClient';
import type { Health, Policy, RunResponse, Scenario } from '../types/demo';

export async function getHealth(): Promise<Health> {
  return (await apiClient.get<Health>('/health')).data;
}

export async function getScenarios(): Promise<Scenario[]> {
  return (await apiClient.get<Scenario[]>('/scenarios')).data;
}

export async function runDemo(scenario: string, policy: Policy): Promise<RunResponse> {
  return (await apiClient.post<RunResponse>('/demo/run', { scenario, policy })).data;
}
