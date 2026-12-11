import { MatrixVisualizer } from './components/ui/MatrixVisualizer';
import type { Matrix } from './types/matrix';

const FEATURE_FAMILIES = ['Sequence', 'Provenance', 'Action graph', 'State drift', 'Privilege'];

// Placeholder until the detector API is wired up through services/apiClient.ts.
const EMPTY_SCORES: Matrix = [FEATURE_FAMILIES.map(() => 0)];

export default function App() {
  return (
    <div
      style={{
        padding: '40px',
        minHeight: '100vh',
        boxSizing: 'border-box',
        fontFamily: "'Inter', sans-serif",
        color: '#e2e8f0',
      }}
    >
      <h1 style={{ margin: 0, fontSize: '2rem', fontWeight: 800, color: 'white' }}>
        Agent Runtime Detector
      </h1>
      <p style={{ margin: '4px 0 32px', color: '#737aa2' }}>
        Demo dashboard for trace features, detector scores and blocked actions.
      </p>

      <MatrixVisualizer
        title="Feature-family scores"
        data={EMPTY_SCORES}
        rowLabels={['Pending action']}
        colLabels={FEATURE_FAMILIES}
        isHeatmap
      />
    </div>
  );
}
