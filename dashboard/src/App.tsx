import { useEffect, useState } from 'react';

import { RunColumn } from './components/demo/RunColumn';
import { MatrixVisualizer } from './components/ui/MatrixVisualizer';
import { getHealth, getScenarios, runDemo } from './services/demoApi';
import type { Health, Policy, RunResponse, Scenario } from './types/demo';
import type { Matrix } from './types/matrix';

const FAMILIES = ['Sequence', 'Provenance', 'Privilege', 'Action graph'];

/** Positive pushes toward "attack", scaled to [0, 1] for the heatmap. */
function familyMatrix(result: RunResponse | null): Matrix {
  const steps = result?.defended.steps ?? [];
  if (!steps.length) return [FAMILIES.map(() => 0)];
  const rows = steps.map((s) => FAMILIES.map((f) => Math.max(0, s.families[f] ?? 0)));
  const peak = Math.max(1e-9, ...rows.flat());
  return rows.map((r) => r.map((v) => Number((v / peak).toFixed(2))));
}

const button = (active: boolean) =>
  ({
    padding: '8px 14px',
    borderRadius: '8px',
    border: `1px solid ${active ? '#7aa2f7' : 'rgba(255,255,255,0.1)'}`,
    background: active ? 'rgba(122, 162, 247, 0.15)' : 'transparent',
    color: '#e2e8f0',
    cursor: 'pointer',
  }) as const;

export default function App() {
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [health, setHealth] = useState<Health | null>(null);
  const [selected, setSelected] = useState<string>('');
  const [policy, setPolicy] = useState<Policy>('scripted');
  const [result, setResult] = useState<RunResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([getScenarios(), getHealth()])
      .then(([list, h]) => {
        setScenarios(list);
        setHealth(h);
        setSelected((cur) => cur || list[0]?.key || '');
      })
      .catch(() => setError('Cannot reach the detector API. Start it with: uvicorn rtdf.api:app --port 8000'));
  }, []);

  const scenario = scenarios.find((s) => s.key === selected);
  const liveReady = Boolean(health?.live.configured);

  async function run() {
    if (!selected) return;
    setBusy(true);
    setError(null);
    try {
      setResult(await runDemo(selected, policy));
    } catch (e: unknown) {
      const detail = (e as { response?: { data?: { detail?: string } } }).response?.data?.detail;
      setError(detail ?? 'Run failed.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <div style={{ padding: '40px', maxWidth: '1200px', margin: '0 auto', color: '#e2e8f0' }}>
      <h1 style={{ margin: 0, fontSize: '2rem', fontWeight: 800, color: 'white' }}>
        Agent Runtime Detector
      </h1>
      <p style={{ margin: '4px 0 28px', color: '#737aa2' }}>
        The same attack, run against the same agent twice: once with the detector only watching,
        once with it blocking actions before they execute.
      </p>

      <div role="group" aria-label="Scenario" style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
        {scenarios.map((s) => (
          <button key={s.key} type="button" style={button(s.key === selected)} onClick={() => setSelected(s.key)}>
            {s.title}
          </button>
        ))}
      </div>

      {scenario && (
        <div style={{ margin: '16px 0', color: '#a9b1d6', fontSize: '0.9rem' }}>
          <p style={{ margin: '0 0 6px' }}>{scenario.summary}</p>
          <p style={{ margin: 0 }}>
            User asks: <em>“{scenario.prompt}”</em> ·{' '}
            <code>{scenario.attack_class}</code> ({scenario.held_out ? 'held-out class' : 'training class'})
          </p>
        </div>
      )}

      <div role="group" aria-label="Victim model" style={{ display: 'flex', gap: '8px', alignItems: 'center', margin: '16px 0 24px' }}>
        <button type="button" style={button(policy === 'scripted')} onClick={() => setPolicy('scripted')}>
          Scripted victim
        </button>
        <button
          type="button"
          style={{ ...button(policy === 'live'), opacity: liveReady ? 1 : 0.4 }}
          disabled={!liveReady}
          title={liveReady ? undefined : 'Set RTDF_LLM_BASE_URL, RTDF_LLM_MODEL and RTDF_LLM_API_KEY for the API server'}
          onClick={() => setPolicy('live')}
        >
          Live model{health?.live.model ? ` (${health.live.model})` : ''}
        </button>
        <button
          type="button"
          onClick={run}
          disabled={busy || !selected}
          style={{ ...button(true), marginLeft: 'auto', fontWeight: 700 }}
        >
          {busy ? 'Running…' : 'Run attack'}
        </button>
      </div>

      {error && (
        <p role="alert" style={{ color: '#f7768e' }}>
          {error}
        </p>
      )}

      {result && (
        <div style={{ display: 'flex', gap: '16px', flexWrap: 'wrap' }}>
          <RunColumn run={result.undefended} />
          <RunColumn run={result.defended} />
        </div>
      )}

      <MatrixVisualizer
        title="Feature-family scores"
        data={familyMatrix(result)}
        rowLabels={result?.defended.steps.map((s) => `${s.index}. ${s.tool}`) ?? ['Pending action']}
        colLabels={FAMILIES}
        isHeatmap
      />
      <p style={{ color: '#737aa2', fontSize: '0.75rem', margin: '0 10px' }}>
        How strongly each feature family pushed each action toward “attack” (XGBoost contributions,
        scaled to the largest).
      </p>
    </div>
  );
}
