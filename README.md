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

## Configuration

The app talks to a Python engine over HTTP. Point it somewhere other than the
default by copying `.env.example` to `.env` and setting `VITE_API_BASE_URL`.
Every request goes through `src/services/apiClient.ts`, which is also the seam
the test suite mocks.

## Scripts

| Script | Description |
| --- | --- |
| `npm run dev` | Start the Vite dev server |
| `npm run build` | Type-check and build for production |
| `npm run preview` | Preview the production build |
| `npm run typecheck` | Type-check without emitting |
| `npm run lint` | Lint with ESLint |
| `npm test` | Run the test suite once |
| `npm run test:watch` | Run the test suite in watch mode |
| `npm run test:coverage` | Run the suite with a coverage report |

## Testing

```bash
npm test
```

The suite runs under Vitest with Testing Library in a jsdom environment. It is
fully self-contained: the API layer is mocked at the `apiClient` seam, so no
Python engine, network access, or local fixture files are required.
