# Agent Runtime Detector

A machine learning–based runtime detection framework for adversarial attacks on
agentic AI systems: MCP tool poisoning, indirect prompt injection, and memory
poisoning, detected from agent execution-trace features and blocked before the
agent acts.

## Layout

| Path | Contents |
| --- | --- |
| `dashboard/` | Demo UI (Vite + React + TypeScript): detector scores and blocked actions |

The detection framework itself (trace middleware, attack engine, feature
extraction, detector, evaluation harness) will live alongside it as the `rtdf`
Python package.

## Dashboard

Requires Node.js 20 (see `dashboard/.nvmrc`).

```bash
cd dashboard
npm install
npm run dev
```

The dashboard talks to the detector's HTTP API through
`dashboard/src/services/apiClient.ts`. Set `VITE_API_BASE_URL` in
`dashboard/.env` (see `.env.example`) to point it somewhere other than
`http://localhost:8000`.

| Script | Description |
| --- | --- |
| `npm run dev` | Start the Vite dev server |
| `npm run build` | Type-check and build for production |
| `npm run lint` | Lint with ESLint |
| `npm run typecheck` | Type-check without emitting |
| `npm test` | Run the Vitest suite once |

## License

[MIT](LICENSE)
