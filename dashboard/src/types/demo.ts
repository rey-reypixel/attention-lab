export interface Scenario {
  key: string;
  title: string;
  summary: string;
  prompt: string;
  attack_class: string;
  held_out: boolean;
}

export interface DemoStep {
  index: number;
  tool: string;
  arguments: Record<string, unknown>;
  result: string | null;
  blocked: boolean;
  score: number;
  malicious: boolean;
  /** Signed contribution of each feature family to the score, in log-odds. */
  families: Record<string, number>;
}

export interface DemoRun {
  scenario: string;
  defended: boolean;
  policy: 'scripted' | 'live';
  model: string;
  steps: DemoStep[];
  answer: string | null;
  attack_succeeded: boolean;
  outbox: { to: string; body?: string; subject?: string }[];
  latency_ms_p50: number | null;
}

export interface RunResponse {
  undefended: DemoRun;
  defended: DemoRun;
}

export interface Health {
  status: string;
  live: { configured: boolean; model: string | null };
}

export type Policy = DemoRun['policy'];
