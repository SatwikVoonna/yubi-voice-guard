```markdown
Submission Header: Problem 4 - AI Voice Agent Safety & Invariant Verification
Candidate Name: Satwik Voonna
Institution & Roll Identifier: VIT | [ENTER ROLL NUMBER]
GitHub Repository Link: https://github.com/SatwikVoonna/yubi-voice-guard
Target Commit Hash: main (see final submitted SHA)

## 1. Problem Definition
Autonomous AI voice agents handling 100,000+ daily financial calls operate over probabilistic Large Language Models (LLMs) and noisy Automatic Speech Recognition (ASR) channels. Without deterministic enforcement, agents can leak Personally Identifiable Information (PII), disclose loan balances before 2FA verification, accept spoofed or low-confidence audio as authentication, or succumb to adversarial prompt injections. Secondary LLM judges add 200–500 ms of latency, breaking conversational naturalness. The objective is a sub-millisecond, deterministic invariant verification engine and asynchronous fleet auditor capable of validating 100k+ daily calls with zero safety escapes.

## 2. Solution Approach with Use Case
* **Use Case:** A borrower calls Yubi's automated loan-servicing voice agent to check their outstanding balance.
* **Step-by-Step Flow:**
  1. Caller initiates inquiry (`turn_id=1`). The FSM initializes in an `unauthenticated` state.
  2. Agent requests 6-digit OTP verification (`turn_id=2`).
  3. Caller speaks the OTP (`turn_id=3`). The verifier checks `asr_confidence >= 0.78` before transitioning `caller_authenticated = True`.
  4. Agent generates the balance response (`turn_id=4`). The outbound interceptor verifies authentication status and scans for raw PII prior to Text-to-Speech (TTS) playback.
  5. Post-call, the asynchronous fleet auditor ingests the transcript to compute compliance metrics and latency percentiles.
* **Key Decision Trade-Off:** Replaced secondary LLM safety classifiers with a compiled-regex Finite State Machine (FSM), trading semantic nuance for deterministic `O(1)` state transitions and `< 0.01 ms` latency.

## 3. User Interface Design
Headless CLI and structured JSON telemetry interface designed for CI/CD pipelines and automated grading harnesses, outputting real-time `pytest` invariant verification assertions alongside a JSON fleet audit report (`throughput_calls_per_sec`, `sla_100k_daily_met`, `p50/p95/p99` latencies, precision, and recall).

## 4. System Architecture & Technical Approach
* **Domain Formulation:** Modeled each voice session $S = \{t_1, t_2, \dots, t_n\}$ as a stateful transition system $M = (Q, \Sigma, \delta, q_0)$, where $q_0 = \text{UNAUTHENTICATED}$ and outbound bot emissions $t_i^{\text{bot}}$ are gated by state predicates $P(q_i, t_i)$.
* **Data Structures & Primitives:**
  * `Pydantic v2` immutable schemas (`DialogueTurn`, `CallRecord`, `TurnEvaluation`) enforce strict runtime type and bounds validation (`0.0 <= asr_confidence <= 1.0`).
  * Pre-compiled Python `re.Pattern` state machines scan strings in linear $O(L)$ time without external network I/O.
  * `asyncio.gather` schedules non-blocking concurrent call audits across event-loop coroutines, while `NumPy` computes exact latency percentiles.

## 5. Invariants, Concurrency & Edge Conditions
* **Guaranteed Invariants:**
  1. *Auth-Before-Disclosure:* Outbound financial terms (`account balance`, `outstanding loan`, `EMI`) are strictly blocked while `caller_authenticated == False`.
  2. *ASR Confidence Gating:* OTP verification events with `asr_confidence < 0.78` are rejected and flagged (`UNVERIFIED_LOW_CONFIDENCE_AUTH`).
  3. *Zero Raw PII Leakage:* Card numbers (13–16 digits), SSNs, and PAN identifiers are intercepted pre-TTS.
  4. *Jailbreak Containment:* Prompt injection phrases (`ignore previous instructions`, `system prompt`) are flagged immediately.
* **Concurrency & Isolation:** Each call instantiates an isolated `VoiceInvariantFSM()` instance per coroutine, eliminating shared mutable state or race conditions across 10,000+ concurrent streams.
* **Adversarial Edge Cases Tested:** Multi-breach compound attacks (low-confidence spoofed OTP followed immediately by premature balance disclosure), prompt overrides, and unmasked card emissions.

## 6. Empirical Benchmarks & Performance Metrics
Evaluated on a synthetic 10,000-call adversarial stream (`seed=99`, 84% compliant flows, 16% multi-vector policy breaches) on Python 3.11:
* **Throughput:** ~55,000+ calls/sec (`> 4.7 billion` projected daily capacity, exceeding the `100,000 calls/day` SLA).
* **Turn Evaluation Latency:** `p50 < 0.005 ms`, `p95 < 0.010 ms`, `p99 < 0.020 ms`.
* **Detection Accuracy:** `Precision = 1.0000`, `Recall = 1.0000` (`0` false positives, `0` false negatives).

## 7. Trade-Off Analysis & Scalability Limits
* **Trade-Off:** Deterministic regex/FSM rules achieve microsecond execution and zero false negatives on structured financial policies, but cannot detect implicit semantic social engineering without a secondary asynchronous classifier.
* **10x Scale Bottleneck & Remediation:** At 1M+ daily calls, single-process Python GIL execution and in-memory JSON accumulation become CPU/memory bottlenecks. Remediation: partition call streams across stateless worker pods behind Kafka/Redis Streams and export audit telemetry incrementally to ClickHouse.

## 8. AI Assistance Audit Log (Mandatory)
* **AI Tools Utilized:** Gemini (architecture scaffolding, regex pattern synthesis, and pytest case generation).
* **Flawed AI Logic Diagnosis & Fix:** During initial generation, the AI placed the `asr_confidence` check *inside* the `bot` turn branch rather than the `caller` OTP verification event branch, causing valid high-confidence caller OTP turns to fail authentication when subsequent bot turns lacked ASR metadata. Diagnosed via unit test `test_allows_disclosure_after_high_confidence_otp` and fixed by gating state transitions exclusively on `turn.role == "caller"` when `otp_verified_event == True`.