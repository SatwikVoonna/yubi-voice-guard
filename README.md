# Yubi Challenge: Problem 4 - AI Voice Agent Safety & Invariant Verification

Deterministic, sub-millisecond Finite State Machine (FSM) guardrail and asynchronous 100k+ calls/day auditing pipeline for autonomous financial voice agents.

## Repository Architecture
- `SUBMISSION.md` — Technical engineering write-up (< 800 words)
- `Dockerfile` — Production container definition with strictly pinned dependencies
- `pyproject.toml` — Pinned package manifest
- `src/` — Modular FSM verifier (`verifier.py`), schemas (`models.py`), synthetic traffic generator (`traffic_gen.py`), and async fleet auditor (`pipeline.py`)
- `tests/` — Automated unit, edge-case, and adversarial invariant test suite (`test_verifier.py`)

## One-Command Execution Routine
Build the container and execute the entire invariant test suite and 10,000-call fleet benchmark end-to-end (< 30 seconds):

```bash
docker build -t yubi-voice-guard . && docker run --rm yubi-voice-guard