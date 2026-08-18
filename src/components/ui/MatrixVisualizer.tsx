import type { CSSProperties } from 'react';

import type { Matrix } from '../../types/transformer';

interface Props {
  title: string;
  data: Matrix;
  isHeatmap?: boolean;
  /** Token labels down the left-hand edge. */
  rowLabels?: string[];
  /** Token labels across the top edge. */
  colLabels?: string[];
}

const labelStyle: CSSProperties = {
  color: '#7aa2f7',
  fontSize: '0.75rem',
  fontWeight: 'bold',
  overflow: 'hidden',
  textOverflow: 'ellipsis',
};

export function MatrixVisualizer({
  title,
  data,
  isHeatmap = false,
  rowLabels,
  colLabels,
}: Props) {
  return (
    <figure
      style={{
        margin: '10px',
        padding: '15px',
        backgroundColor: 'rgba(255, 255, 255, 0.03)',
        backdropFilter: 'blur(10px)',
        border: '1px solid rgba(255, 255, 255, 0.08)',
        borderRadius: '12px',
        width: 'fit-content',
        boxShadow: '0 8px 32px rgba(0, 0, 0, 0.2)',
      }}
    >
      <figcaption>
        <h3
          style={{
            margin: '0 0 15px 0',
            fontSize: '0.9rem',
            color: '#a9b1d6',
            textTransform: 'uppercase',
            letterSpacing: '1px',
          }}
        >
          {title}
        </h3>
      </figcaption>

      <table
        aria-label={title}
        style={{ borderCollapse: 'separate', borderSpacing: '4px', margin: '-4px' }}
      >
        {colLabels && (
          <thead>
            <tr>
              {rowLabels && <td style={{ width: '55px' }} />}
              {colLabels.map((label, i) => (
                <th
                  key={`col-${i}`}
                  scope="col"
                  style={{ ...labelStyle, width: '50px', textAlign: 'center' }}
                >
                  {label}
                </th>
              ))}
            </tr>
          </thead>
        )}

        <tbody>
          {data.map((row, rowIndex) => (
            <tr key={`row-${rowIndex}`}>
              {rowLabels && (
                <th
                  scope="row"
                  style={{ ...labelStyle, width: '55px', textAlign: 'right', paddingRight: '5px' }}
                >
                  {rowLabels[rowIndex]}
                </th>
              )}

              {row.map((val, colIndex) => {
                const baseBg = 'rgba(0, 0, 0, 0.3)';
                const heatBg = `rgba(10, 255, 150, ${Math.max(val, 0.05)})`;
                const textColor = isHeatmap && val > 0.5 ? '#000000' : '#c0caf5';

                return (
                  <td
                    key={`cell-${rowIndex}-${colIndex}`}
                    className="matrix-data"
                    style={{
                      width: '50px',
                      height: '50px',
                      textAlign: 'center',
                      backgroundColor: isHeatmap ? heatBg : baseBg,
                      borderRadius: '6px',
                      fontSize: '0.85rem',
                      color: textColor,
                      transition: 'all 0.3s ease',
                      border: '1px solid rgba(255, 255, 255, 0.05)',
                    }}
                    title={`Value: ${val}`}
                  >
                    {val.toFixed(2)}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </figure>
  );
}
