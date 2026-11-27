# Chapter 30: Observability and site reliability engineering (SRE)

> Status: reviewing
> Owner: Agentic System Design maintainers
> Last verified: 2026-11-27

**On this page**

- [Understand the idea](#the-problem): problem, objectives, first pass, picture, and vocabulary
- [Build the mechanism](#how-it-works): how it works, engineering detail, and Python
- [Apply it](#microsoft-implementation): implementation choices, failures, safety, and evaluation
- [Practice and continue](#review-questions): review, exercises, lab, recap, and sources

## The problem

A fast application programming interface (API) returns a report with missing citations.
Infrastructure is green, but the user outcome failed. Copying prompts and documents into logs
would add privacy risk without necessarily explaining the failure.

## Learning objectives

The reader can design minimized events, correlate queued work, derive user-centered SLIs and
candidate SLOs, trigger actionable alerts, follow a runbook, and prove redaction offline.

## First pass

Package tracking uses a small identifier and checkpoints to show where a parcel stopped. It
does not copy the package contents at every stop. The analogy stops because telemetry can
expose prompts, documents, identities, approvals, and credentials unless schemas, access,
sampling, and retention are enforced.

## Picture the idea

```mermaid
flowchart LR
    Q[Request ID] --> A[App front door: application programming interface, or API]
    A --> W[Queued worker]
    W --> M[Model gateway]
    W --> E[Evaluation]
    E --> R[Report outcome]
    P[Protected content] -. stays inside .-> W
```

**Takeaway:** correlation follows the request while protected content stays inside its
authorized boundary.

**Equivalent text description:** one tenant-safe request ID crosses the application programming
interface (API), queue, worker, model, evaluation, and outcome checkpoints; source bodies are
not copied into telemetry.

```mermaid
flowchart LR
    E[Emit typed event] --> C[Classify]
    C --> R[Redact and bound]
    R --> S[Sample]
    S --> X[Export]
    X --> A[Authorize access]
    A --> T[Expire by retention]
```

**Takeaway:** privacy controls run before export, not after storage.

**Equivalent text description:** a typed event is classified, allowlisted, redacted, length
bounded, sampled, exported, access controlled, and expired on schedule.

```mermaid
flowchart LR
    S[Service-level indicator, or SLI, breach] --> A[Actionable alert]
    A --> T[Triage with runbook]
    T --> M[Mitigate]
    M --> V[Verify recovery]
    V --> P[Blameless postmortem]
    P --> B[Owned backlog action]
```

**Takeaway:** an alert is useful only when it leads to owned action and verified recovery.

**Equivalent text description:** in site reliability engineering (SRE), a service-level
indicator (SLI) breach pages an owner, the runbook guides diagnosis, mitigation is verified,
evidence feeds a postmortem, and an improvement receives an owner.

## Vocabulary

| Term | Plain-language meaning |
|---|---|
| Metric | Numeric signal aggregated over events. |
| Log | Discrete structured record of an event. |
| Trace / span | Correlated request journey / one timed operation within it. |
| Cardinality | Number of distinct label values a signal can contain. A `tenant_tier` label may have 3 values; an unbounded `request_id` label may create millions and overwhelm storage. |
| SLI / SLO | Measured behavior / target range over a stated window. |
| Error budget | Allowed service-level gap, never permission to violate safety. |
| Burn rate | Speed at which an error budget is being consumed. |
| Runbook | Tested response steps for a known operational condition. |

## How it works

Start with operator questions and user outcomes. Define a stable internal event schema before
mapping it to a backend: schema version, tenant-safe IDs, run, trace, actor class, event type,
timestamp, component version, outcome, duration, and allowlisted attributes. Carry
correlation across queue delivery and resume.

Exclude raw prompts, documents, credentials, personal data, approval payloads, and private
reasoning by default. Prefer hashes, versions, classifications, counts, and policy decision
IDs. Bound lengths and cardinality; redact before export; apply role-based access, encryption,
sampling, and expiry.

## Engineering deep dive

Measure availability, latency, citation quality, accepted-report outcome, durable resume,
queue age, saturation, and dependency health. A fast failed report is not success. Candidate
SLOs state window, population, exclusions, owner, threshold, and action, and remain unmeasured
until representative evidence ratifies them. Safety invariants have no spendable budget.

### Instrument the canonical boundaries

Chapter 28's layers define where to observe, not permission to collect everything. L1 admission
records offered/accepted/rejected work; L2 records queue age, transitions and durable
finalization; L3 records capability duration and policy outcomes; L5 records commit conflicts,
outbox backlog and artifact integrity. Control-plane spans cover rollout, migration and policy
publication, separately from request traces.

| Operation | Span boundary and useful minimized fields |
|---|---|
| `northstar.admit` | Request receipt to durable task/outbox commit; admission outcome, release ID, workload class |
| `northstar.run_attempt` | One lease claim to checkpoint/receipt commit or safe pause; attempt number, checkpoint version, queue age, bounded error type |
| `northstar.context_build` | Authorized source selection and assembly; passage count, selected token estimate, permission-version check outcome |
| Logical model call | Start to full response or failure, including SDK retries; operation/provider/model, reported input/output token counts |
| Logical tool execution | Policy-authorized dispatch through outcome/reconciliation boundary; allowlisted tool name, outcome, intent/receipt reference |
| `northstar.artifact_commit` | Object verification and authoritative reference commit; byte count, version, digest-verification result |
| `northstar.reconcile` | Scoped target lookup to persisted receipt or pause; found/absent/conflict/unavailable, never raw payload |

Use spans to explain time and causal dependency. Durable intent, approval and receipt records
explain whether an effect was authorized and happened. A successful HTTP span can coexist
with a failed citation gate; a missing span can coexist with a completed effect.

```mermaid
flowchart LR
    A[Admission span ends] --> P[Outbox publish span]
    P -. trace context .-> W[Worker attempt 1]
    W --> C[Checkpoint committed]
    C -. saved correlation .-> R[Resumed attempt 2]
    R --> O[Authoritative outcome]
    W -. minimized copy .-> T[Sampled traces]
    O --> U[Durable audit export]
```

**Takeaway:** resumed attempts are correlated timed work; durable outcomes survive trace loss.

**Equivalent text description:** admission ends after durable acceptance; outbox publication
propagates correlation to a worker attempt. A checkpoint lets another attempt resume and
produce an authoritative outcome. Sampled tracing and durable audit export are separate paths.

Carry [W3C `traceparent` and validated `tracestate`](https://www.w3.org/TR/trace-context/) in
message metadata. A single causal consumer may use a propagated parent; batching, fan-in,
redelivery and long-lived resumes can start a new attempt span/trace with links to earlier
contexts. Preserve run/event/attempt IDs independently so investigators can join attempts even
when sampling omitted the originating span. Do not keep a span open for hours of human
approval or reuse a terminated span ID on restart.

Validate trace header format, bound size and strip unsupported vendor fields at trust
boundaries. Never put user names, document titles, credentials or authorization decisions in
trace baggage. Trace IDs are neither tenant identity nor an access capability. External
callers cannot choose tenant scope or force protected content capture with tracing headers.

### Pin the new GenAI repository, not a moving convention name

OpenTelemetry's dedicated
[semantic-conventions-genai repository](https://github.com/open-telemetry/semantic-conventions-genai)
now carries the GenAI documents. This chapter's verified teaching snapshot is commit
**`81b5d438519f868a186bff088d9de24aefdb2f6b`**, checked 2026-11-27. The
[pinned overview](https://github.com/open-telemetry/semantic-conventions-genai/blob/81b5d438519f868a186bff088d9de24aefdb2f6b/docs/gen-ai/README.md)
marks these conventions **Development**, not stable.

At this revision:

- [Client inference](https://github.com/open-telemetry/semantic-conventions-genai/blob/81b5d438519f868a186bff088d9de24aefdb2f6b/docs/gen-ai/client-inference.md)
  represents one logical model call, normally with `CLIENT` kind and name
  `{gen_ai.operation.name} {gen_ai.request.model}`. Required attributes include
  `gen_ai.operation.name` and `gen_ai.provider.name`; request model is conditionally
  required when available. Input/output usage attributes are provider-reported counts,
  not invented zeros when unavailable.
- [Tool execution](https://github.com/open-telemetry/semantic-conventions-genai/blob/81b5d438519f868a186bff088d9de24aefdb2f6b/docs/gen-ai/execute-tool.md)
  uses an `INTERNAL` span named `execute_tool {gen_ai.tool.name}` with
  `gen_ai.operation.name=execute_tool` and an allowlisted tool name. The model/provider's
  tool-call ID is correlation, not Northstar's durable scoped idempotency key.
- [General GenAI spans](https://github.com/open-telemetry/semantic-conventions-genai/blob/81b5d438519f868a186bff088d9de24aefdb2f6b/docs/gen-ai/gen-ai-spans.md)
  cover a logical operation through full response or termination, including automatic
  retries. Nested HTTP attempt spans may explain transport failures; do not double-count
  their latency or token usage as additional logical calls.
- Inference input/output messages, system instructions and prompt variables are **Opt-In**;
  tool arguments/results are **Opt-In**. Northstar disables them by default, including
  content-reference fields. A link to a protected transcript is still sensitive metadata.

These are bounded claims about the pinned documents, not a claim that every installed SDK
or Azure exporter implements that snapshot. Record internal telemetry schema version, GenAI
commit, core convention dependency, instrumentation package versions, exporter version,
content-capture settings, and mapping tests in the release manifest. The pinned documents
reference core semantic conventions `v1.45.0` and trace API guidance `v1.56.0`; an actual
deployment must verify its own supported matrix.

Keep domain fields under `northstar.*`, not fabricated `gen_ai.*` names. Older
instrumentation may emit older span/metric shapes: normalize in a tested adapter, retain a
schema/version discriminator, and rebuild dashboards deliberately. Do not silently combine
old and new metric series or toggle new conventions halfway through a canary comparison.

### Audit evidence is not a sampled trace

| Data product | Truth, reliability and access |
|---|---|
| Trace | Diagnostic timing/causality; sampled and possibly dropped; short retention; operator access to minimized attributes |
| Operational metrics | Aggregated counts/histograms; bounded labels; suitable for alerts, not individual effect proof |
| Domain event/checkpoint | Transactional progress and resume truth; schema compatibility and deduplication; runtime access |
| Audit record | Durable actor class, protected principal reference, policy/approval version, exact payload digest, intent, receipt and outcome; restricted audit access and policy retention |
| Content artifact | Authorized report/source evidence under separate access and lifecycle controls; not copied into traces |

Commit required effect evidence with the outcome and audit-outbox entry before acknowledging
completion. Export audit records with retry and deduplication and monitor export lag. If
mandatory local audit durability fails, pause new effects; if only trace export fails, preserve
business state and diagnose the collector without repeating an effect. Export failure cannot
erase a target receipt already observed.

Use field allowlists before serialization and collector egress. Error strings can embed
prompts, signed URLs or credentials: prefer bounded typed error codes and sanitized stack
metadata. Hashing names or documents is not automatic anonymization; low-entropy values may
be guessed. Use opaque references or tenant-scoped keyed transforms only when justified,
with access and retention controls. Raw principal IDs belong in restricted evidence, not
metric labels. Bound metric dimensions to operation, release cohort, workload class and
outcome; run/trace/document IDs are lookup fields, never unbounded time-series labels.

### Worked outcome SLI and actionable alert

For a **synthetic** 30-day population of 10,000 eligible, durably admitted short-report tasks,
a candidate 99.5% good-draft SLO allows 50 bad outcomes. A good outcome is an authorized,
evaluated, citation-complete draft available within Chapter 29's 30 s budget. Count each run
once at its deadline/terminal outcome; retries are not new successes. Define cancellation,
test traffic and long-report exclusions before collection. Track admission success against
eligible *offered* requests separately so load shedding cannot make the draft SLO look green.
Human approval time is reported separately, not silently excluded from final-outcome latency.

If 72 of 1,000 tasks in a synthetic alert window are bad, the bad fraction is 7.2% and burn
rate is `0.072 / 0.005 = 14.4`. Require evidence in both short and long windows and a minimum
denominator; these inputs illustrate arithmetic, not a measured paging threshold.
Page the runtime owner for user-visible burn, attach release ID, queue age and dependency
saturation, then follow the runbook: halt expansion, reduce admission, isolate the unhealthy
dependency, reconcile unresolved effects, and verify outcome recovery. A policy leak pages
security immediately and blocks promotion; it is not spendable error budget.

Dashboards answer “which boundary consumed the budget?” and “which runs failed the outcome
gate?” Incident evidence remains minimized and leads to owned corrective actions.

## Build it in Python

```python
from dataclasses import dataclass, replace


ALLOWED = {"queue_age_ms", "duration_ms", "outcome"}
FORBIDDEN_MARKERS = ("SECRET-", "document body")


@dataclass(frozen=True)
class Event:
    trace: str
    span: str
    parent: str | None
    attributes: dict[str, str | int]


def process(event: Event) -> Event:
    clean = {key: value for key, value in event.attributes.items() if key in ALLOWED}
    assert not any(marker in str(clean) for marker in FORBIDDEN_MARKERS)
    return replace(event, attributes=clean)


events = [
    process(Event("trace-1", "api", None, {"duration_ms": 40, "secret": "SECRET-123"})),
    process(Event("trace-1", "worker", "api", {"outcome": "failed", "body": "document body"})),
]
availability = sum(e.attributes.get("outcome") != "failed" for e in events[1:]) / 1
burn_alert = availability < 0.995
assert burn_alert and all(e.trace == "trace-1" for e in events)
assert "SECRET-123" not in repr(events) and "document body" not in repr(events)
print("PASS: trace reconstructed, alert fired, protected fields rejected")
```

The deterministic Python 3.11 lab uses synthetic values and no telemetry service.
It checks field rejection and a toy correlation structure; it does not implement SDK
propagation, tail sampling, cardinality storage limits or durable audit export.

## Microsoft implementation

[Azure Monitor's OpenTelemetry enablement guide](https://learn.microsoft.com/en-us/azure/azure-monitor/app/opentelemetry-enable?tabs=python)
documents the Python integration surface. Treat it as a replaceable export adapter, not
proof of GenAI convention compatibility or redaction. Test actual emitted span names,
attributes, sampling and content defaults with the pinned package set. Reverify SDK,
configuration, exporter support and data handling within 30 days of release.

## How leading teams approach it

Google's [Monitoring Distributed Systems](https://sre.google/sre-book/monitoring-distributed-systems/)
distinguishes user-visible monitoring from internal signals and argues for actionable pages.
OpenTelemetry supplies shared diagnostic conventions, not Northstar's audit or authorization
contract. Record observable state, calls, policy decisions and outcomes, never private
chain-of-thought.

## Failure lab

Seed broken queue correlation, a secret in an exception, an unbounded document-ID label,
alert noise, and an SLO that counts fast failed reports as success. Correct them with context
propagation, pre-export rejection, bounded labels, multi-window actionable alerts, and an
outcome SLI.

## Security and safety testing

Insert synthetic API keys, names, document text, oversized values, and unique document IDs.
Expected result: reject, transform, or truncate according to the allowlist before export.
Evidence is zero forbidden markers and cardinality within its declared budget.

## Evaluation

Require complete correlation across queue resume, zero seeded-secret redaction misses, 100%
required spans, bounded label cardinality, useful diagnosis from minimized signals, and an
alert that detects the seeded outcome failure. Track time to detect and mitigate. Candidate
availability of 99.5% monthly and other targets remain unmeasured until ratified.

## Production checklist

- [ ] Events use a versioned internal schema.
- [ ] Classification, redaction, and bounds run before export.
- [ ] Correlation survives queues, retries, and resume.
- [ ] SLIs include quality and user outcomes.
- [ ] Alerts name owner, impact, and action.
- [ ] Runbook, incident, postmortem, access, and expiry are tested.

### Production implications

Telemetry is a protected production data product with schema owners, access reviews,
retention enforcement, cost budgets, and change compatibility. On-call staffing and runbook
drills must exist before an alert can be considered an operational control.

## Review questions

1. Why can green infrastructure hide a failed user outcome?
2. Which fields answer an operator question without source text?
3. Why is a safety invariant not an error budget?

## Try it safely

Sort synthetic fields into allow, transform, or reject bins. Include a trace ID, duration,
document body, credential, policy version, and user name. Success means every field has a
purpose and protected values never reach the export bin.

## Common misunderstanding

Logging everything does not guarantee observability. It can make diagnosis slower, costlier,
and less safe while still omitting the signal that explains user impact.

## Recap and next step

- Ask operational questions before choosing signals.
- Correlate typed, minimized events across durable work.
- Tie objectives and alerts to user outcomes and action.
- Chapter 31 uses these signals as mandatory release gates.

## Design exercise

Specify one quality SLI, one reliability SLI, one safety invariant, and one burn-rate alert.
For each, name population, window, threshold, owner, runbook, and privacy-safe fields.

## Hands-on lab

Use the receipt and denial evidence in the
[offline companion](../../../case-study/northstar/README.md) to distinguish an authoritative
outcome from a trace. Extend the fixture with queue redelivery, resumed-worker spans,
cardinality budgets, two SLO
windows, and a local runbook lookup. Test each seeded leak and false-success case. No service
runs after the script exits.

## Sources

- **SRC-141** - OpenTelemetry, [GenAI overview at commit `81b5d438519f868a186bff088d9de24aefdb2f6b`](https://github.com/open-telemetry/semantic-conventions-genai/blob/81b5d438519f868a186bff088d9de24aefdb2f6b/docs/gen-ai/README.md). Dedicated repository and Development status; evolving, checked 2026-11-27.
- **SRC-142** - OpenTelemetry, [Pinned client inference conventions](https://github.com/open-telemetry/semantic-conventions-genai/blob/81b5d438519f868a186bff088d9de24aefdb2f6b/docs/gen-ai/client-inference.md). Span shape, usage and opt-in content; evolving, checked 2026-11-27.
- **SRC-143** - OpenTelemetry, [Pinned tool execution conventions](https://github.com/open-telemetry/semantic-conventions-genai/blob/81b5d438519f868a186bff088d9de24aefdb2f6b/docs/gen-ai/execute-tool.md). Span shape and opt-in arguments/results; evolving, checked 2026-11-27.
- **SRC-144** - OpenTelemetry, [Pinned GenAI span guidance](https://github.com/open-telemetry/semantic-conventions-genai/blob/81b5d438519f868a186bff088d9de24aefdb2f6b/docs/gen-ai/gen-ai-spans.md). Logical-operation duration, retries and content sensitivity; evolving, checked 2026-11-27.
- **SRC-136** - W3C, [Trace Context](https://www.w3.org/TR/trace-context/). Standard correlation headers; Recommendation, checked 2026-11-27.
- **SRC-145** - Google, [Monitoring Distributed Systems](https://sre.google/sre-book/monitoring-distributed-systems/). User-visible monitoring and actionable pages; durable, checked 2026-11-27.
- **SRC-146** - Microsoft, [Enable OpenTelemetry in Application Insights](https://learn.microsoft.com/en-us/azure/azure-monitor/app/opentelemetry-enable?tabs=python). Export integration, not GenAI compatibility certification; volatile, checked 2026-11-27.

**Navigation:** [Previous: Chapter 29: Reliability Engineering](29-reliability-engineering.md) | [Module 07 overview](../README.md) | [Next: Chapter 31: Deployment and Delivery](31-deployment-and-delivery.md)
