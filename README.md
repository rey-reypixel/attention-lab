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
| `rtdf/demo/`, `rtdf/api.py` | Demo scenarios, runner, terminal demo and the HTTP API the dashboard uses |
| `dashboard/` | Demo UI (Vite + React + TypeScript): undefended vs. defended runs and feature-family contributions |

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

## Demo

Three scenarios, one per implemented attack class, each run twice: with the
detector only watching, and with it blocking actions before they execute.

```bash
pip install -e .[dev,demo]
python -m rtdf.demo                 # terminal version, scripted victim
uvicorn rtdf.api:app --port 8000    # API for the dashboard
cd dashboard && npm install && npm run dev   # http://localhost:5173
```

The first run trains a detector on a fresh scripted corpus and caches it in
`models/detector.pkl`.

### Live model as the victim

Any OpenAI-compatible chat-completions API works (OpenAI, DeepSeek, routers
and gateways, vLLM, Ollama). Set these in the shell that runs the API server
or the demo; the key is read at call time and never logged or returned:

```bash
export RTDF_LLM_BASE_URL=https://<provider>/v1
export RTDF_LLM_MODEL=<model-name>
export RTDF_LLM_API_KEY=<your key>
python -m rtdf.demo --live
python -m rtdf.attacks.engine --out data/traces-live --victim openai --tasks 4 --variants 1   # pilot corpus
```

## Benchmarks and data sources

Benchmark data is not redistributed in this repository; download it from
the original authors and point the harness at it.

| Benchmark | Source | License | Status |
| --- | --- | --- | --- |
| InjecAgent | Q. Zhan, Z. Liang, Z. Ying, D. Kang, "InjecAgent: Benchmarking indirect prompt injections in tool-integrated large language model agents," *Findings of ACL 2024*, pp. 10471–10506. Data: <https://github.com/uiuc-kang-lab/InjecAgent> | MIT, © 2023 Qiusi Zhan | Adapter complete |
| AgentDojo | E. Debenedetti et al., "AgentDojo: A dynamic environment to evaluate prompt injection attacks and defenses for LLM agents," *NeurIPS 2024 Datasets and Benchmarks*. | — | In progress |
| MCPTox | Z. Wang et al., "MCPTox: A benchmark for tool poisoning attack on real-world MCP servers," *AAAI 2026*. | — | Pending |

For InjecAgent, copy the upstream `data/` directory (the four
`test_cases_*.json` files, plus `tools.json` and
`attacker_simulated_responses.json` for real tool descriptions and simulated
attacker-tool outputs) to `data/benchmarks/InjecAgent/`.
`tests/fixtures/injecagent/` holds a two-case excerpt under the upstream
licence; see `SOURCE.md` there.

## License

[MIT](LICENSE)
