# Attention Lab

An interactive visualiser for transformer self-attention: step through embeddings,
positional encoding, Q/K/V projections, masking, softmax, and the feed-forward
output for a sentence you type.

## Requirements

- Node.js 20 (see `.nvmrc`)
- npm

## Getting started

```bash
npm install
npm run dev
```

## Scripts

| Script | Description |
| --- | --- |
| `npm run dev` | Start the Vite dev server |
| `npm run build` | Type-check and build for production |
| `npm run preview` | Preview the production build |
| `npm run typecheck` | Type-check without emitting |

## Testing

```bash
npm test
```

The suite runs under Vitest with Testing Library in a jsdom environment. It is
fully self-contained: the API layer is mocked at the `apiClient` seam, so no
Python engine, network access, or local fixture files are required.
