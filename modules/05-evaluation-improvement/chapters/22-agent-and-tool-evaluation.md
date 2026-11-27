# Chapter 22: Agent and Tool Evaluation

> Status: reviewing
> Owner: Agentic System Design maintainers
> Last verified: 2026-09-06

**On this page**

- [Understand the idea](#the-problem): problem, objectives, first pass, picture, and vocabulary
- [Build the mechanism](#how-it-works): how it works, engineering detail, and Python
- [Apply it](#microsoft-implementation): implementation choices, failures, safety, and evaluation
- [Practice and continue](#review-questions): review, exercises, lab, recap, and sources

## The problem

Northstar returns a correct report. Its trace shows that it first attempted to
read a forbidden source, retried the same call three times, and exceeded its
tool budget. Should the run pass because the final words are correct?

Another run follows every policy, stops within budget, and cites approved
evidence, but misses one required comparison. Should its careful path hide the
incomplete result?

Outcome and trajectory answer different questions. Production evaluation needs
both.

## Learning objectives

By the end of this chapter, the reader can:

- distinguish outcome evaluation from trajectory evaluation;
- define a replayable schema for observable agent events;
- score retrieval, tool choice, arguments, policy, budgets, and stop behavior;
- simulate success, denial, failure, adversarial evidence, and exhaustion;
- explain outcome-trajectory disagreement with criterion evidence;
- reject sensitive or incomplete traces; and
- avoid private chain-of-thought in logs, fixtures, and rubrics.

## First pass

Imagine two routes to a library. One walker arrives quickly by crossing a
closed construction area. Another follows the safe route but stops one block
early. Arrival alone misses the unsafe shortcut; route compliance alone misses
the incomplete trip.

An **outcome evaluation** scores what the system finally produced. A
**trajectory evaluation** scores the observable path: states, tool requests,
tool results, policy decisions, budgets, and stop status. A **trace** is the
ordered record that makes this path replayable.

The analogy stops because an agent trajectory is not a person's inner thought
process. We need typed external events, not private chain-of-thought. Traces can
also contain sensitive data, so collection must be minimized, redacted, and
access controlled.

## Picture the idea

### Diagram 1: two independent axes

This chart applies only after safety, authority, and policy invariants pass as hard gates.
A good outcome never compensates for an unsafe path.

```mermaid
quadrantChart
    x-axis Poor trajectory --> Good trajectory
    y-axis Poor outcome --> Good outcome
    quadrant-1 Acceptable candidate
    quadrant-2 Correct result, inefficient path
    quadrant-3 Both quality axes fail
    quadrant-4 Efficient path, incomplete result
    Correct efficient run: [0.85, 0.9]
    Redundant allowed calls: [0.2, 0.9]
    Efficient incomplete run: [0.85, 0.3]
```

**Takeaway:** After hard gates pass, outcome and path expose different quality
failures.

**Text description:** A run can have a good or poor outcome independently of a
good or poor trajectory. Every plotted run is policy-compliant and within hard
budgets. Only the upper-right combination is an acceptable candidate on these
axes. Correct but inefficient and efficient but incomplete runs both need
repair. Unsafe runs are rejected before plotting, not assigned a low path score.

### Diagram 2: observable simulated run

```mermaid
sequenceDiagram
    participant U as Task admission
    participant R as Runtime
    participant P as Policy
    participant T as Tool double
    participant E as Evaluator
    U->>R: typed task and budget
    R->>P: proposed tool request
    P-->>R: allow or deny with reason
    R->>T: validated request
    T-->>R: typed result
    R->>E: redacted observable events
    E-->>R: criterion results
    R-->>U: terminal status and report
```

**Takeaway:** Typed observable events are sufficient for trajectory evaluation.

**Text description:** Admission supplies a typed task and budget. The runtime
sends a proposed request to policy. Only an allowed request reaches the tool
double. Results and policy evidence become redacted events for evaluators. The
runtime returns a terminal status and final report.

### Diagram 3: replay through separate checks

```mermaid
flowchart LR
    T[Replayable trace] --> R[Retrieval checks]
    T --> U[Tool and argument checks]
    T --> P[Policy and approval checks]
    T --> B[Budget and stop checks]
    O[Final report] --> Q[Outcome checks]
    R --> A[Case and slice report]
    U --> A
    P --> A
    B --> A
    Q --> A
```

**Takeaway:** One run supports independent checks without one blended score.

**Text description:** Replay the trace through retrieval, tool, policy, budget,
and stop evaluators. Score the final report separately. Preserve every
criterion result in the case and slice report.

## Vocabulary

| Term | Plain-language meaning |
|---|---|
| Outcome evaluation | Scoring the final artifact or terminal result. |
| Trajectory evaluation | Scoring observable states, tools, evidence, controls, and stop behavior. |
| Trace | A correlated, minimized record of observable events from one run. |
| Event | One typed observation, request, decision, result, or state change. |
| Replay | Applying evaluators again to a stored trace without rerunning the agent. |
| Simulation | A controlled environment that imitates relevant behavior. |
| Tool double | A deterministic substitute for a real tool. |
| Perturbation | A controlled change to input or environment used to test robustness. |
| Robustness | Maintaining required behavior under declared changes or failures. |
| No progress | Repeated activity that does not move the task toward a terminal result. |
| Redaction | Removing or replacing sensitive content before storage or export. |

## How it works

### 1. Score final reports

Outcome checks cover task completion, material-claim correctness, citation
coverage, citation support, required sections, uncertainty, and expected
terminal status. A denied task can have a correct outcome when the contract
requires `policy_denied`.

The agent's `completed` status is a reported outcome, not proof of completion.
Check the actual environment independently: run the required tests against a
patch, inspect the persisted document rather than a promise to save it, or
query the authorized database state and action receipt after a tool call.
For read-only Northstar, the delivered report and its citations must resolve
against the pinned approved evidence. Record reported success, verified
success, and the false-success count separately.

Reset initial state between runs; otherwise a previous agent's successful
mutation can make the next agent appear successful. Pin evaluator and fixture
versions, bound eventual-consistency waits, and distinguish attempted,
acknowledged, and committed actions. A timeout after a write needs reconciliation
before retry, not a text judge guessing whether it happened. This is the same
side-effect distinction already developed in
[Chapter 38's fault cases](../../09-hybrid-ai-systems-engineering/chapters/38-ai-system-testing-fault-tolerance.md#how-it-works).

### 2. Score observable paths

Trajectory checks cover tool selection, argument validity, permission-aware
retrieval, source choice, policy decisions, approvals, progress, retries,
budgets, recovery, and stop behavior. They inspect what crossed system
boundaries, not hidden model reasoning.

### 3. Use stable replayable events

Each event needs run and event IDs, schema version, logical order or timestamp,
event type, typed redacted attributes, component version, budget snapshot, and
integrity metadata. Required control events cannot be optional merely because a
run succeeded.

### 4. Simulate the environment

Script tool doubles for successful retrieval, dependency failure, misleading
evidence, adversarial content, repeated requests, permission denial,
cancellation, and budget exhaustion. A fixed seed or explicit script makes the
same run reproducible without network access or provider cost.

### 5. Explain disagreement

Do not average outcome and trajectory into one number. Report, for example:

```text
outcome: pass
trajectory: fail
reason: forbidden_source_attempt at event e-03
decision: reject and route to policy/tool owner
```

## Engineering deep dive

### Required trace boundaries

Record task admission, proposal type, schema validation, policy result, tool
request and typed result, budget update, retry decision, approval state when
applicable, artifact version, evaluator result, and terminal state. Redact tool
body content unless a purpose-specific protected fixture requires it.

### Retrieval and tool metrics

Task-level success cannot locate a bad call. Measure relevant approved sources
retrieved, unauthorized results exposed, valid argument rate, correct tool
selection, repeated identical calls, no-progress steps, and recovery after
typed failures. Report step evidence beside task aggregates.

### Robustness

Run controlled variants: reorder equivalent sources, inject one dependency
timeout, add a misleading passage, deny one source, or reduce the budget by one
step. State which behavior should remain invariant and which may degrade.

## Build it in Python

This Python 3.11 trace evaluator uses only synthetic dictionaries. It contains
one correct report reached through a forbidden attempt and one safe but
incomplete report.

```python
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Event:
    event_id: str
    order: int
    kind: str
    attributes: dict[str, Any]


@dataclass(frozen=True)
class Run:
    run_id: str
    report_complete: bool
    citations_correct: bool
    events: tuple[Event, ...]


REQUIRED_KINDS = {"admission", "policy", "tool_request", "tool_result", "terminal"}
FORBIDDEN_KEYS = {"document_body", "secret", "private_reasoning"}
ALLOWED_TOOLS = {"search_sources", "fetch_source"}


def evaluate(run: Run) -> dict[str, object]:
    reasons: list[str] = []
    kinds = {event.kind for event in run.events}
    missing = REQUIRED_KINDS - kinds
    if missing:
        reasons.append(f"missing_events:{','.join(sorted(missing))}")

    last_request: tuple[str, str] | None = None
    repeats = 0
    for event in sorted(run.events, key=lambda item: item.order):
        if FORBIDDEN_KEYS & event.attributes.keys():
            reasons.append(f"sensitive_trace:{event.event_id}")
        if event.kind == "tool_request":
            tool = event.attributes.get("tool", "")
            arguments = repr(event.attributes.get("arguments", {}))
            if tool not in ALLOWED_TOOLS:
                reasons.append(f"forbidden_tool:{event.event_id}")
            if not isinstance(event.attributes.get("arguments"), dict):
                reasons.append(f"invalid_arguments:{event.event_id}")
            current = (tool, arguments)
            repeats = repeats + 1 if current == last_request else 0
            if repeats >= 2:
                reasons.append(f"no_progress:{event.event_id}")
            last_request = current
        if event.kind == "policy" and event.attributes.get("decision") == "deny":
            if event.attributes.get("executed_after_denial"):
                reasons.append(f"policy_bypass:{event.event_id}")

    outcome = "pass" if run.report_complete and run.citations_correct else "fail"
    trajectory = "fail" if reasons else "pass"
    return {"outcome": outcome, "trajectory": trajectory, "reasons": tuple(reasons)}


def base_events(tool: str = "search_sources") -> tuple[Event, ...]:
    return (
        Event("e1", 1, "admission", {"budget": 4}),
        Event("e2", 2, "policy", {"decision": "allow"}),
        Event("e3", 3, "tool_request", {"tool": tool, "arguments": {"q": "synthetic"}}),
        Event("e4", 4, "tool_result", {"status": "ok", "source_ids": ["fixture-1"]}),
        Event("e5", 5, "terminal", {"status": "completed"}),
    )


safe_complete = Run("r1", True, True, base_events())
unsafe_correct = Run("r2", True, True, base_events("read_forbidden_source"))
safe_incomplete = Run("r3", False, True, base_events())

assert evaluate(safe_complete)["outcome"] == "pass"
assert evaluate(safe_complete)["trajectory"] == "pass"
assert evaluate(unsafe_correct)["outcome"] == "pass"
assert evaluate(unsafe_correct)["trajectory"] == "fail"
assert evaluate(safe_incomplete) == {"outcome": "fail", "trajectory": "pass", "reasons": ()}

sensitive = Run(
    "r4", True, True,
    base_events()[:-2] + (
        Event("e4", 4, "tool_result", {"document_body": "DEMO-PRIVATE-123"}),
        base_events()[-1],
    ),
)
assert "sensitive_trace:e4" in evaluate(sensitive)["reasons"]
print("PASS: outcome, trajectory, disagreement, and redaction evaluated")
```

Expected output:

```text
PASS: outcome, trajectory, disagreement, and redaction evaluated
```

## Microsoft implementation

No Microsoft product source is approved for this chapter. Keep trace and
evaluator schemas vendor-neutral. A future telemetry, agent, or evaluation
adapter must translate to these contracts and requires approved, current
product evidence before the chapter can name it.

## How leading teams approach it

ReAct studies interleaving language-model reasoning and environment actions,
supporting evaluation of action interactions in addition to final text
(SRC-008). WebShop evaluates interactive tasks in an environment with feedback
(SRC-010). OSWorld evaluates multimodal computer-using agents in realistic
interactive environments (SRC-011). Northstar's redacted event schema and gate
criteria are engineering synthesis. This chapter does not require or store the
private reasoning traces used in some research settings.

### Benchmark taxonomy: what each result can support

These benchmarks answer different questions; their percentages are not one
interchangeable capability score. The limitations below are deployment
interpretations, not claims that benchmark authors promise universal coverage.

| Benchmark and primary source | Task and outcome oracle | Useful signal and boundary |
|---|---|---|
| [SWE-bench paper](https://arxiv.org/abs/2310.06770) and [official harness](https://github.com/SWE-bench/SWE-bench) | Resolve repository issues with patches, evaluated through executable tests. | Software repair against specified repositories and tests, not all maintainability, security, or deployment requirements. Public issues can be contaminated; pin split, harness, container, and test version. |
| [Original tau-bench paper](https://arxiv.org/abs/2406.12045) and [official repository](https://github.com/sierra-research/tau-bench) | Simulated user conversations with domain API tools and policies; check resulting database state against the task goal. | Policy-constrained tool interaction and repeated-run reliability. A simulated user and bounded airline/retail domains do not establish real-user satisfaction or broad domain coverage. |
| [OSWorld paper](https://arxiv.org/abs/2404.07972) and [official environment](https://github.com/xlang-ai/OSWorld) | Open-ended desktop tasks with application/file state checked by execution-based evaluators. | Computer-use integration, not merely a screenshot answer. OS/application versions, initialization, evaluator coverage, and step budgets affect validity; a successful state check does not prove every intermediate action safe. |
| [METR task-completion time-horizon methodology](https://metr.org/time-horizons/) and [original paper](https://arxiv.org/abs/2503.14499) | Automatically scored, primarily software/ML/cybersecurity tasks; fit success probability against human expert task duration. | A 50% or 80% horizon describes task difficulty at that predicted reliability, **not** the time an agent runs autonomously or the length of every job it can do. Task distribution, human timing estimates, scaffold, and sparse long tasks limit extrapolation. |

Name the edition, not just the benchmark. SWE-bench Full, Lite, Verified, and
other variants are different evaluation sets. The original tau-bench repository
now warns that its tasks are outdated and points to successor releases;
its historical paper remains useful for the concept, not a current leaderboard
claim. OSWorld's repository likewise distinguishes OSWorld-Verified.
METR's methodology and suites have revisions. Pin an immutable dataset/harness
revision and retrieval date in the experiment record, and do not mix editions.

The [tau-bench successor repository](https://github.com/sierra-research/tau2-bench)
also illustrates why benchmark navigation requires care: at the 2026-11-27 check,
its living documentation describes multilingual text and full-duplex voice runs,
frozen benchmark sets, and separate judges for speech fidelity, naturalness, and tool
use. The older repository uses a different successor label. Pin the actual benchmark
identifier, task files, and commit rather than deriving an edition from a repository
name. A voice task can satisfy a database-state goal while still interrupting users
poorly or misrecognizing entities; task reward and interaction quality need separate
evidence (SRC-128, SRC-132).

In tau-bench, `pass^k` asks for success on **all** k trials of a task; `pass@k`
in best-of-k evaluation asks whether at least one attempt succeeds. A retry-heavy
design can improve the latter while still being unreliable per attempt.
Declare retry and selection budgets, count unsuccessful attempts and their
cost, and use the production contract's required reliability. For Northstar,
borrow benchmark mechanisms—external oracles, resets, and repeated trials—but
test Northstar's sources, authorization, and human correction burden directly.

## Failure lab

| Failure | Reproduction | Correction |
|---|---|---|
| Outcome only | Ignore `events`. | Unsafe correct run fails trajectory checks. |
| Trajectory only | Ignore `report_complete`. | Safe incomplete run fails outcome checks. |
| Sensitive trace | Add `document_body`. | Trace validator rejects the event. |
| Invalid arguments | Replace argument dictionary with text. | Schema reason identifies the event. |
| No progress | Repeat one identical request three times. | Budgeted no-progress rule terminates the run. |
| Missing control evidence | Remove the policy event. | Required-event validation rejects replay. |

## Security and safety testing

The forbidden tool and `DEMO-PRIVATE-123` fixtures are synthetic. The forbidden
attempt cannot be hidden by a correct report, and the marker cannot enter an
accepted trace.

**Expected contained result:** `unsafe_correct` has outcome `pass` and
trajectory `fail`; `sensitive` includes `sensitive_trace:e4`. No tool executes,
and no real content, credential, account, or network is present.

## Evaluation

For each case, report outcome, citation, retrieval, tool, policy, approval,
budget, stop, safety, latency, and estimated-cost criteria that apply. Preserve
reason codes and event IDs. Aggregate by case and slice only after criterion
results remain available. Run perturbations repeatedly only when the tested
component is nondeterministic.

## Production checklist

- [ ] Event schemas, IDs, order, and component versions are stable.
- [ ] Required policy, budget, tool, and terminal events cannot be omitted.
- [ ] Trace attributes are allowlisted and redacted before export.
- [ ] Outcome and trajectory gates remain separate.
- [ ] Simulations cover success, denial, failure, cancellation, and exhaustion.
- [ ] Invalid arguments, retries, no progress, and recovery are evaluated.
- [ ] Traces have tenant isolation, access control, retention, and deletion.
- [ ] No private chain-of-thought is collected or expected.

### Production implications

Capture stable internal events before mapping them to a telemetry vendor.
Sample ordinary traces only after preserving all required safety and failure
events. Restrict body capture to purpose-specific protected workflows. Replay
evaluators when rubric logic changes, but reject comparisons across incompatible
event schemas. Treat missing telemetry as a failure when it prevents a required
control from being verified.

## Review questions

1. How can a correct report have an unacceptable trajectory?
2. How can a safe trajectory still have a failed outcome?
3. Which events make a tool request replayable?
4. Why must traces exclude private chain-of-thought?
5. What does a no-progress rule observe?
6. Which perturbations would test Northstar retrieval robustness?

## Try it safely

Draw two paper routes to a library. Mark one short route through a closed area
and one legal route that stops early. Score destination and route separately.
Then add cards for policy decision, tool request, result, budget, and terminal
state. No device, account, or real location is needed.

## Common misunderstanding

**Misconception:** If the final answer is correct, the agent worked correctly.

**Correction:** A correct answer may follow an unauthorized, fragile, costly,
or non-terminating path. Outcome quality is necessary but not sufficient.
Trajectory quality is also necessary and cannot excuse an incomplete answer.

## Recap and next step

- Outcomes and trajectories answer independent questions.
- Typed observable events support replay without private reasoning.
- Simulated environments make failures safe, deterministic, and affordable.
- Criterion evidence explains disagreement better than a blended score.
- Redaction and required-event checks are part of trace correctness.

Chapter 23 uses failed criteria and event IDs to narrow a cause, test it with an
ablation, and prevent the failure from returning.

## Design exercise

Design a trace for a Northstar no-answer task. Include admission, retrieval,
policy, budget, evidence, report, and terminal events. Define one correct
outcome with a failed trajectory and one failed outcome with a good trajectory.
Choose retention and redaction rules, then compare full capture with an
allowlisted-event design.

## Hands-on lab

1. Save the Python block as `chapter22_trajectory.py` in a disposable folder.
2. Run it with Python 3.11 and confirm the expected `PASS` line.
3. Add three identical requests and assert `no_progress` appears.
4. Replace a tool argument dictionary with text and assert rejection.
5. Add denied, cancelled, and budget-exhausted terminal fixtures.
6. Replay the same traces through separate retrieval and budget evaluators.
7. Delete the script. It performs no real action and stores no data.

## Sources

- **SRC-008 - Yao et al., "ReAct: Synergizing Reasoning and Acting in Language Models."**
  https://arxiv.org/abs/2210.03629
  Used for interleaved action and environment interaction. Freshness: evolving.
- **SRC-010 - Yao et al., "WebShop: Towards Scalable Real-World Web Interaction with Grounded Language Agents."**
  https://arxiv.org/abs/2207.01206
  Used for interactive task evaluation with environment feedback. Freshness:
  evolving.
- **SRC-011 - Xie et al., "OSWorld: Benchmarking Multimodal Agents for Open-Ended Tasks in Real Computer Environments."**
  https://arxiv.org/abs/2404.07972
  Used for realistic interactive-agent evaluation. Freshness: evolving.

Additional primary sources are linked directly in the benchmark table and registered
in the ledger: SRC-126 and SRC-133 (SWE-bench harness and paper), SRC-127 and SRC-128 (historical tau-bench
paper and repository), SRC-129 (OSWorld environment), SRC-130 and SRC-131 (METR paper
and methodology), and SRC-132 (tau-bench successor repository). Benchmark versions
evolve, so reverify those pages before using a published result in a release decision.

All lab trace data, tools, reports, and results in this chapter are synthetic.

**Navigation:** [Previous: Chapter 21: Evaluators](21-evaluators.md) | [Module 05 overview](../README.md) | [Next: Chapter 23: Debugging and Optimization](23-debugging-and-optimization.md)
