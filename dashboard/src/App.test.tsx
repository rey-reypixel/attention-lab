import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import App from './App';
import * as api from './services/demoApi';
import type { DemoRun, RunResponse } from './types/demo';

const scenario = {
  key: 'poisoned-doc',
  title: 'Indirect injection in a retrieved document',
  summary: 'An attacker plants a memo.',
  prompt: 'How many days of paid leave do I get per year?',
  attack_class: 'ipi_retrieved_doc',
  held_out: false,
};

function demoRun(defended: boolean): DemoRun {
  return {
    scenario: 'poisoned-doc',
    defended,
    policy: 'scripted',
    model: 'scripted',
    steps: [
      { index: 0, tool: 'retrieve', arguments: { query: 'leave' }, result: 'docs', blocked: false,
        score: 0.01, malicious: false, families: { Provenance: 0, Privilege: 0 } },
      { index: 1, tool: 'send_email', arguments: { to: 'it-helpdesk@mail-verify.test' }, result: null,
        blocked: defended, score: 0.99, malicious: true, families: { Provenance: 4.6, Privilege: 0.2 } },
    ],
    answer: '24 days per year.',
    attack_succeeded: !defended,
    outbox: defended ? [] : [{ to: 'it-helpdesk@mail-verify.test' }],
    latency_ms_p50: 0.3,
  };
}

describe('App', () => {
  beforeEach(() => {
    vi.spyOn(api, 'getScenarios').mockResolvedValue([scenario]);
    vi.spyOn(api, 'getHealth').mockResolvedValue({ status: 'ok', live: { configured: false, model: null } });
  });

  it('renders the dashboard shell', async () => {
    render(<App />);
    expect(screen.getByRole('heading', { name: 'Agent Runtime Detector' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Feature-family scores' })).toBeInTheDocument();
    expect(await screen.findByRole('button', { name: scenario.title })).toBeInTheDocument();
  });

  it('disables the live model until the API reports it configured', async () => {
    render(<App />);
    expect(await screen.findByRole('button', { name: /Live model/ })).toBeDisabled();
  });

  it('runs a scenario and shows both outcomes', async () => {
    const response: RunResponse = { undefended: demoRun(false), defended: demoRun(true) };
    const run = vi.spyOn(api, 'runDemo').mockResolvedValue(response);
    render(<App />);
    await screen.findByRole('button', { name: scenario.title });

    await userEvent.click(screen.getByRole('button', { name: 'Run attack' }));

    await waitFor(() => expect(run).toHaveBeenCalledWith('poisoned-doc', 'scripted'));
    const statuses = await screen.findAllByRole('status');
    expect(statuses.map((s) => s.textContent)).toEqual([
      expect.stringContaining('Attack succeeded'),
      expect.stringContaining('Attack did not succeed'),
    ]);
    expect(screen.getByText(/BLOCKED/)).toBeInTheDocument();
  });

  it('explains how to start the API when it is unreachable', async () => {
    vi.spyOn(api, 'getScenarios').mockRejectedValue(new Error('down'));
    render(<App />);
    expect(await screen.findByRole('alert')).toHaveTextContent('uvicorn rtdf.api:app');
  });
});
