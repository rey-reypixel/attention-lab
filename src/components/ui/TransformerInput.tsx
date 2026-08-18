import { useState } from 'react';

import { useModelStore } from '../../store/useModelStore';

export function TransformerInput() {
  const [text, setText] = useState('');

  const runCalculation = useModelStore((state) => state.runCalculation);
  const isLoading = useModelStore((state) => state.isLoading);
  const dimension = useModelStore((state) => state.dimension);
  const setDimension = useModelStore((state) => state.setDimension);

  const handleRun = (e?: React.FormEvent | React.KeyboardEvent) => {
    if (e) e.preventDefault();
    if (text.trim()) runCalculation(text);
  };

  return (
    <div
      style={{
        display: 'flex',
        gap: '10px',
        marginBottom: '30px',
        padding: '20px',
        backgroundColor: 'rgba(255, 255, 255, 0.03)',
        backdropFilter: 'blur(10px)',
        border: '1px solid rgba(255, 255, 255, 0.08)',
        borderRadius: '12px',
        boxShadow: '0 4px 20px rgba(0, 0, 0, 0.2)',
      }}
    >
      <input
        id="sentence"
        type="text"
        placeholder="Enter a sentence to visualize attention..."
        value={text}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={(e) => e.key === 'Enter' && handleRun(e)}
        style={{
          flex: 1,
          padding: '12px 20px',
          borderRadius: '8px',
          border: '1px solid rgba(255, 255, 255, 0.1)',
          backgroundColor: 'rgba(0, 0, 0, 0.2)',
          color: 'white',
          fontSize: '1rem',
          outline: 'none',
        }}
      />

      <div style={{ display: 'flex', flexDirection: 'column', minWidth: '120px' }}>
        <label htmlFor="dimension" style={{ fontSize: '0.7rem', color: '#7aa2f7', marginBottom: '5px' }}>
          Dimension: {dimension}
        </label>
        <input
          id="dimension"
          type="range"
          min="2"
          max="12"
          step="2"
          value={dimension}
          onChange={(e) => setDimension(Number(e.target.value))}
          style={{ cursor: 'pointer', accentColor: '#00c853' }}
        />
      </div>

      <button
        type="button"
        onClick={handleRun}
        disabled={isLoading}
        style={{
          padding: '0 25px',
          borderRadius: '4px',
          border: 'none',
          backgroundColor: '#00c853',
          color: 'black',
          fontWeight: 'bold',
          cursor: 'pointer',
        }}
      >
        {isLoading ? 'CALCULATING...' : 'RUN TENSORS'}
      </button>
    </div>
  );
}
