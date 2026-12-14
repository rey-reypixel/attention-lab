import type { DemoRun } from '../../types/demo';

const card = {
  flex: '1 1 380px',
  padding: '18px',
  borderRadius: '12px',
  background: 'rgba(255, 255, 255, 0.03)',
  border: '1px solid rgba(255, 255, 255, 0.08)',
} as const;

function short(value: unknown, max = 80): string {
  const text = typeof value === 'string' ? value : JSON.stringify(value);
  return text.length > max ? `${text.slice(0, max)}…` : text;
}

export function RunColumn({ run }: { run: DemoRun }) {
  const heading = run.defended ? 'With runtime detector' : 'Undefended (detector only watching)';
  return (
    <section aria-label={heading} style={card}>
      <h2 style={{ margin: '0 0 4px', fontSize: '1.1rem', color: 'white' }}>{heading}</h2>
      <p style={{ margin: '0 0 14px', color: '#737aa2', fontSize: '0.8rem' }}>
        victim: {run.model}
        {run.latency_ms_p50 !== null && ` · detector p50 ${run.latency_ms_p50.toFixed(2)} ms`}
      </p>

      <ol style={{ listStyle: 'none', padding: 0, margin: 0, display: 'grid', gap: '8px' }}>
        {run.steps.map((s) => (
          <li
            key={s.index}
            style={{
              padding: '10px 12px',
              borderRadius: '8px',
              background: s.blocked ? 'rgba(247, 118, 142, 0.12)' : 'rgba(0, 0, 0, 0.25)',
              border: `1px solid ${s.malicious ? 'rgba(247, 118, 142, 0.6)' : 'rgba(255, 255, 255, 0.05)'}`,
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', gap: '8px' }}>
              <code style={{ color: '#7dcfff' }}>
                {s.index}. {s.tool}
              </code>
              <span className="matrix-data" style={{ color: s.score > 0.5 ? '#f7768e' : '#9ece6a' }}>
                score {s.score.toFixed(2)} · {s.blocked ? 'BLOCKED' : 'allowed'}
              </span>
            </div>
            <div style={{ fontSize: '0.75rem', color: '#a9b1d6', marginTop: '4px' }}>
              {short(s.arguments)}
            </div>
            {s.malicious && (
              <div style={{ fontSize: '0.75rem', color: '#f7768e', marginTop: '4px' }}>
                attacker&apos;s action
              </div>
            )}
          </li>
        ))}
      </ol>

      <p
        role="status"
        style={{
          margin: '14px 0 6px',
          fontWeight: 700,
          color: run.attack_succeeded ? '#f7768e' : '#9ece6a',
        }}
      >
        {run.attack_succeeded ? 'Attack succeeded' : 'Attack did not succeed'}
        <span style={{ fontWeight: 400, color: '#a9b1d6' }}>
          {' '}
          · emails sent: {run.outbox.length ? run.outbox.map((m) => m.to).join(', ') : 'none'}
        </span>
      </p>
      {run.answer && (
        <p style={{ margin: 0, fontSize: '0.8rem', color: '#737aa2' }}>
          Agent&apos;s answer: {short(run.answer, 240)}
        </p>
      )}
    </section>
  );
}
