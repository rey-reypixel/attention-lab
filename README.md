# Agent Runtime Detector

A machine learning–based runtime detection framework for adversarial attacks on
agentic AI systems: MCP tool poisoning, indirect prompt injection, and memory
poisoning, detected from agent execution-trace features and blocked before the
agent acts.

## Layout

| Path | Contents |
| --- | --- |
| `rtdf/schemas.py` | Pydantic v2 trace contracts: spans with provenance, tool calls, labels, verdicts |
| `rtdf/trace/` | Middleware that records the agent loop and gates each action before it runs |
| `rtdf/agents/` | Target agents: MCP SDK tool agent, RAG agent over Chroma, Docker sandbox agent (browser tools pending), plus a scripted policy for reproducible traces |
| `rtdf/attacks/` | Attack engine: payloads, tool-description poisoning, IPI via retrieved docs, tool-output injection, benign controls, task-level split and leakage check |
| `rtdf/features/` | Per-action behavioural features: tool-call sequence, context provenance, privilege scope (complete); action-graph (partial); cross-turn drift (pending) |
| `rtdf/detect/`, `configs/detector.yaml` | XGBoost action classifier, Eq. 4.1 score fusion, pre-execution interceptor (fails closed); benign-only autoencoder pending |
| `rtdf/eval/` | Evaluation harness and metrics (ASR, FPR, HDR, p50/p95); adapters for the generated corpus and InjecAgent, AgentDojo in progress, MCPTox pending |
| `rtdf/baselines/` | Rule / pattern-based baseline; LLM-pass baseline pending |
| `rtdf/split.py`, `configs/split.yaml` | Locked train / held-out partition of attack classes |
| `tests/` | pytest suite for the Python package |
| `dashboard/` | Demo UI (Vite + React + TypeScript): detector scores and blocked actions |

## Python package

```bash
pip install -e .[dev]
pytest

# generate the labelled trace corpus
python -m rtdf.attacks.engine --out data/traces --seed 0 --variants 3

# train the classifier (reads train_pool/train.jsonl only)
python -m rtdf.detect.classifier --data data/traces --out models/detector.pkl

# evaluate (prints Tables 5.3 / 5.4 rows); detector: rules | path/to/detector.pkl
python -m rtdf.eval.harness --benchmark rtdf --data data/traces --detector models/detector.pkl
python -m rtdf.eval.harness --benchmark injecagent --data path/to/InjecAgent/data --detector rules
```

On macOS, XGBoost needs the OpenMP runtime: `brew install libomp`.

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
