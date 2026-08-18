/** A dense 2-D numeric matrix, laid out row-major. */
export type Matrix = number[][];

export interface Token {
  id: string;
  text: string;
  position: number;
}

/**
 * A single attention head's full forward pass, captured stage by stage so the
 * UI can render the pipeline rather than just its result.
 */
export interface AttentionState {
  layerIndex: number;
  headIndex: number;
  tokens: Token[];

  embeddings: Matrix;
  positionalEncoding: Matrix;

  queries: Matrix;
  keys: Matrix;
  values: Matrix;

  rawScores: Matrix;
  maskedScores: Matrix;
  attentionWeights: Matrix;

  contextVector: Matrix;
  finalOutput: Matrix;
}
