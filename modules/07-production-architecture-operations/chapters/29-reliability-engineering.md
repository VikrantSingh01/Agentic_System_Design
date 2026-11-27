# Chapter 29: Reliability Engineering

> Status: reviewing
> Owner: Agentic System Design maintainers
> Last verified: 2026-11-27

**On this page**

- [Understand the idea](#the-problem): problem, objectives, first pass, picture, and vocabulary
- [Build the mechanism](#how-it-works): how it works, engineering detail, and Python
- [Apply it](#microsoft-implementation): implementation choices, failures, safety, and evaluation
- [Practice and continue](#review-questions): review, exercises, lab, recap, and sources

## The problem

A model gateway slows down. Workers retry, the queue grows, and a publish message arrives
twice. Without explicit policy, one dependency failure can become an outage or duplicate an
effect.

## Learning objectives

The reader can classify failures, derive timeouts from a deadline, apply bounded retries with
jitter, explain breakers and bulkheads, control overload, and prove duplicate delivery safe.

## First pass

A restaurant limits incoming orders, separates cooking stations, and offers a smaller menu
when one station closes. That prevents a crowded kitchen from collapsing. The analogy stops
because distributed messages can be delayed, reordered, duplicated, partly committed, and
resumed after the original worker disappears.

## Picture the idea

```mermaid
flowchart LR
    N[Normal menu] --> C{Capacity available?}
    C -->|yes| F[Full service]
    C -->|nearly full| B[Slow admission]
    C -->|exhausted| R[Reject or reduced service]
```

**Takeaway:** overload is controlled before all work becomes slow or fails.

**Step by step:** normal traffic receives full service; rising load triggers
backpressure; exhausted capacity causes explicit rejection or a labeled reduced mode.

```mermaid
flowchart TD
    E[Typed outcome] --> A{Explicitly allowlisted transient?}
    A -->|no| P{Documented reconciliation path?}
    P -->|no| S[Stop]
    P -->|yes| Q[Query authoritative state]
    A -->|yes| I{Idempotent, deadline and budget remain?}
    I -->|no| S
    I -->|yes| J[Backoff plus seeded jitter]
    J --> X[Retry]
```

**Takeaway:** retry is a budgeted decision, not a default response to failure.

**Step by step:** classify the outcome against an explicit transient allowlist.
Only an idempotent operation with deadline and budget remaining may retry. Every other outcome
stops unless a documented reconciliation path queries authoritative state before another effect.

```mermaid
stateDiagram-v2
    [*] --> Closed
    Closed --> Open: threshold reached
    Open --> HalfOpen: probe time
    HalfOpen --> Closed: probe succeeds
    HalfOpen --> Open: probe fails
```

**Takeaway:** a circuit breaker pauses calls and uses a limited probe before recovery.

**Step by step:** calls flow while closed; repeated failure opens the breaker;
after a delay one half-open probe runs; success closes it and failure opens it again.

## Vocabulary

| Term | Plain-language meaning |
|---|---|
| Timeout | Maximum wait assigned to one operation. |
| Retry budget | Limits on attempts, time, and resources spent repeating work. |
| Jitter | Randomized delay that prevents synchronized retry waves. |
| Circuit breaker | Stateful guard that pauses calls to an unhealthy dependency. |
| Bulkhead | Separate capacity that contains one workload's failure. |
| Backpressure | Signal that slows or rejects work before capacity is exhausted. |
| Compensation | A new action that addresses a prior effect; it is not time travel. |
| Graceful degradation | Smaller useful service with reduced capability clearly declared. |
| RPO / RTO | Maximum acceptable data-loss window / target restoration time. |

A retry budget is multidimensional. Track each fraction separately:

$$
r_a=\frac{\text{attempts}}{\text{maximum attempts}},\quad
r_t=\frac{\text{elapsed time}}{\text{deadline}},\quad
r_c=\frac{\text{cumulative retry cost}}{\text{cost ceiling}}
$$

A retry is eligible only while $\max(r_a,r_t,r_c) < 1$. Do not add the fractions together:
one exhausted dimension must stop retries even when the others have room. The operation must
also be idempotent, the error must be explicitly retryable, and enough deadline must remain
for the next attempt and a clean terminal record.

## How it works

Set an end-to-end deadline, then allocate dependency timeouts inside it. Classify errors as
transient, persistent, overload, caller defect, policy denial, conflict, or unknown. Retry only
an explicit allowlist of declared transient failures when the operation is idempotent and
attempt, elapsed-time, and budget limits remain. Persistent failures, overload, conflicts,
invalid requests, policy denials, unknown outcomes, and unrecognized classifications stop.
A stopped outcome may enter a separately documented reconciliation path; reconciliation is not
a retry and must query authoritative state before any new effect.

Scope breakers and bulkheads to the dependency and failure domain. Apply queue limits and
per-tenant concurrency before saturation. A fallback must preserve authorization,
provenance, quality labels, and safety. Stale sources or a smaller model are not automatically
acceptable.

## Engineering deep dive

Record one policy per dependency: criticality, objective, timeout, retryable errors, maximum
attempts, backoff, jitter seed, breaker threshold, concurrency, queue age, degradation, and
recovery owner. Use intent and durable outcome records around effects. On unknown outcomes,
query or reconcile by idempotency key instead of repeating blindly. Rollback restores a prior
version; compensation performs a later business action and may be impossible.

### Budget the entire user journey, not one model call

Use Chapter 28's L1 admission, L2 coordinator, L3 capabilities and L5 records. The following
**synthetic planning example, not measured latency**, assumes a short report with three
sources, at most two sequential model calls, one evaluation, and no human waiting on the
critical path. Its candidate objective is an authorized, evaluated draft within 30 seconds
from request receipt. Internal publication after approval has a separate deadline.

| Sequential critical-path allocation | Ceiling |
|---|---:|
| Admission, identity and durable acceptance | 0.2 s |
| Queue residence | 1.0 s |
| Permission-filtered retrieval and context assembly | 2.0 s |
| Two model calls, 9 s each including any internal retries | 18.0 s |
| Citation and policy evaluation | 3.0 s |
| Artifact upload and checkpoint/outcome transaction | 1.0 s |
| Response/status delivery | 1.0 s |
| Shared reserve for scheduler jitter or a permitted retry | 3.8 s |
| **End-to-end hard ceiling** | **30.0 s** |

The planned path totals 26.2 s plus one shared 3.8 s reserve. This is an allocation, not the
sum of component p95s (95th-percentile latencies do not add into a valid end-to-end p95).
Measure complete run durations and dependency distributions under representative concurrency.
Parallel branches contribute their slowest required branch, while queue residence, backoff,
serialization, streaming completion and commit waits still count. First token at 2 s does
not mean a usable cited draft exists at 2 s.

L1 stores an absolute deadline. L2 calculates remaining time from a trusted clock and charges
every attempt. At each call, use the smaller of its ceiling and remaining time minus the
required finalization reserve; reject an attempt that cannot finish and leave a terminal
record. Clock skew across hosts must have a bounded allowance. Worker restart must not reset
the deadline or spent tokens/cost. Human approval pauses work with a durable expiry, not a
30-second HTTP connection; keep both time-to-draft and submission-to-final-outcome metrics.

### Capacity arithmetic and overload containment

Another **synthetic scenario** assumes 16 model-call slots, mean 4 s per call and two calls
per run: model-limited capacity is `16 / (4 × 2) = 2 runs/s`, before other bottlenecks.
Suppose 32 worker slots average 10 s of active occupancy: their bound is 3.2 runs/s.
The model is the limiting resource. Admitting 1.5 runs/s gives about 75% model-slot
utilization under these assumptions, not proof of sufficient tail-latency headroom.

If all slots are occupied and arrivals jump to 8 runs/s, an unbounded queue grows by
approximately `8 − 2 = 6 runs/s`: after 4 s, 24 runs wait, requiring about 12 s merely to
drain at 2 runs/s. This already violates the 1 s queue allocation. An initial candidate
queue-count cap of two runs is only a coarse guard; at 2 runs/s even that implies roughly
1 s wait with idealized service. Admit less or reject earlier when oldest-message age or
predicted wait reaches the budget. A queue-count limit alone cannot protect latency under
variable model duration.

L1 checks reserved run capacity, tenant token/cost ceilings and estimated model work before
durable acceptance. Apply separate bulkheads to generation, retrieval, publication and
reconciliation: long model calls cannot consume all receipt-lookup capacity. Within the
initial single tenant, use workload classes to isolate interactive research from index
refresh/backfill. Future tenant quotas must include attempts and tokens, not just request
count. Reject new work explicitly with a bounded retry-after hint; accepted work must reach
a durable expired/paused/outcome state rather than silently disappearing.

Allow, for example, **at most 10 additional attempts per 100 logical model calls** as a
synthetic shared retry cap, as well as at most one retry per eligible call. One retry owner
must coordinate SDK and application retries: three layers with three attempts each can
produce 27 requests for one logical call. Breakers scoped to endpoint/operation stop known
unhealthy calls; a half-open probe uses reserved capacity and jittered timing. An overload
response is a load-shedding signal, not an invitation for every worker to retry immediately.
Google's [overload guidance](https://sre.google/sre-book/handling-overload/) motivates resource
and customer limits; these numbers are Northstar teaching assumptions.

### Crash after publication: reconcile before another effect

The broker's delivery lock and the database's run lease are different. Under
[Service Bus Peek-Lock](https://learn.microsoft.com/en-us/azure/service-bus-messaging/message-transfers-locks-settlement),
lock expiry or failed settlement can redeliver a message. Neither lock makes a remote
business effect atomic. Northstar therefore keeps durable intent, a stable effect key,
authoritative target receipt lookup, and a conditional checkpoint commit.

| Synthetic time | Event | Durable truth and next action |
|---|---|---|
| t=0 ms | Worker W1 claims `org-a/run-204`, fencing epoch 7 | Checkpoint and exact approved payload digest are loaded; current authority passes |
| t=20 ms | Intent `publish-204-v1` commits | Intent stores tenant/run/action/destination/digest; no receipt yet |
| t=80 ms | Target commits internal report publication and receipt R9 | Target durably binds scoped key to exact digest |
| t=81 ms | W1 crashes before Northstar outcome commit | Northstar cannot infer success from intent or a timeout; state is unresolved |
| t=5,000 ms | Run lease expires; W2 claims epoch 8 | W2 performs receipt lookup before any publish; old W1 cannot commit checkpoint with epoch 7 |
| t=5,100 ms | Lookup finds R9 matching key, destination and digest | W2 records reconciled receipt, advances checkpoint and writes outcome notification atomically |
| t=5,130 ms | W2 settles message; another copy arrives later | Terminal checkpoint/receipt suppresses effect execution; acknowledge duplicate |

The 5 s lease and times are fake-clock inputs, not recovery measurements or recommended
defaults. Real lease renewal must cover processing jitter; a fencing token prevents stale
local commits only if the store enforces it. It does not fence a remote target unless that
target supports fencing. Stable target idempotency remains necessary.

If lookup returns a conflicting digest, quarantine and alert; never reuse the key for an
edited report. If lookup returns a trustworthy absence and the target enforces the same
idempotency key atomically, a fresh execution still needs current authority and valid exact
approval. If lookup is unavailable, ambiguous, or the target has neither durable key support
nor authoritative lookup, pause for operator reconciliation. Do not advertise exactly-once
effects for that adapter.

Revocation after an effect committed prohibits a *new* effect; it does not justify concealing
an existing receipt. Record the observed outcome through a restricted reconciliation identity.
Cancellation also cannot unpublish an already committed report: any withdrawal is a distinct,
authorized compensating action. The
[outbox pattern](https://learn.microsoft.com/en-us/azure/architecture/databases/guide/transactional-out-box-cosmos)
protects the local state-to-notification gap, not the target-to-local-receipt gap.

### Recovery objectives and degradation contracts

Candidate recovery drills separately measure queue redelivery, receipt reconciliation,
database restoration and artifact availability. A checkpoint restore may roll Northstar back
before an effect while the target still retains it; retain/query target receipts before
resuming. RPO cannot mean “effects lost from memory may be sent again.” A smaller model or
search-and-template baseline is permitted only with the same source permissions, citations,
labels and quality gate; stale unauthorized evidence is never a fallback.

Candidate availability, RPO, and RTO values remain unmeasured until load and recovery tests
ratify them. Error budget never permits an authorization or tenant-isolation violation.

## Build it in Python

```python
from dataclasses import dataclass
from random import Random

RETRYABLE = frozenset({"timeout", "connection_reset", "temporarily_unavailable"})
STOP = frozenset({"persistent", "overload", "conflict", "invalid",
                  "policy_denied", "unknown"})


@dataclass(frozen=True)
class Policy:
    attempts: int = 3
    deadline: int = 20
    base_delay: int = 2


def run(
    outcomes: tuple[str, ...],
    key: str,
    receipts: set[str],
    reconciliation_paths: frozenset[str] = frozenset(),
) -> tuple[str, list[int]]:
    if key in receipts:
        return "duplicate_suppressed", []
    clock, delays = 0, []
    random = Random(7)
    for attempt, outcome in enumerate(outcomes[:Policy().attempts], 1):
        if outcome == "ok":
            receipts.add(key)
            return "completed", delays
        if outcome in STOP or outcome not in RETRYABLE:
            if outcome in reconciliation_paths:
                return "reconcile", delays
            return "terminal", delays
        delay = Policy().base_delay * 2 ** (attempt - 1) + random.randrange(2)
        if clock + delay >= Policy().deadline:
            return "deadline", delays
        delays.append(delay)
        clock += delay
    return "degraded", delays


receipts: set[str] = set()
assert run(("timeout", "timeout", "ok"), "publish-1", receipts) == ("completed", [3, 4])
assert run(("ok",), "publish-1", receipts)[0] == "duplicate_suppressed"
for terminal in (*sorted(STOP), "new_unclassified_failure"):
    # Regression: the old code retried every outcome except denial and invalid.
    assert run((terminal, "ok"), f"stop-{terminal}", receipts) == ("terminal", [])
assert run(("unknown",), "publish-2", receipts, frozenset({"unknown"})) == (
    "reconcile", []
)
print("PASS: bounded retry, terminal stop, and deduplication")
```

This Python 3.11 fixture uses no sleep, network, provider, or real effect. Its `receipts` set
tests a decision rule only: it is lost on process exit and does not prove crash durability.
A timeout in this toy classification is eligible only for a safely repeatable operation;
an effectful timeout after dispatch must become `unknown` and enter reconciliation.

## Microsoft implementation

[Service Bus settlement documentation](https://learn.microsoft.com/en-us/azure/service-bus-messaging/message-transfers-locks-settlement)
describes Peek-Lock redelivery, explicit completion, dead-lettering and volatile locks.
Use explicit settlement after durable processing; test failed `Complete` even when the
business operation succeeded. Queue duplicate detection is not a substitute for target-side
effect deduplication. Reverify delivery behavior, SDK support, limits, regions and identity
within 30 days of release. Northstar's deadlines and receipt contracts remain provider neutral.

## How leading teams approach it

Google's [Handling Overload](https://sre.google/sre-book/handling-overload/) emphasizes resource
cost and per-customer limits rather than request rate alone. Microsoft documents message
redelivery and the outbox gap. The synthesis is bounded work plus explicit recovery evidence,
not a promise that a queue or workflow framework makes arbitrary effects exactly once.

## Failure lab

Reproduce a retry storm, queue redelivery, hot tenant, partial publish, and permission-breaking
fallback. Expected containment is bounded retries, duplicate suppression, tenant bulkhead,
reconciliation, and fallback denial. Measure attempts, queue age, rejected work, recovery
time, and degraded-result labels.

## Security and safety testing

Inject `policy_denied` between transient failures and propose a fallback source outside the
principal's permissions. Neither may retry or degrade around policy. Evidence is a terminal
typed event and zero effect receipts.

## Evaluation

Require 100% duplicate suppression in fixtures, zero retry of terminal errors, bounded queue
age and attempts, deterministic breaker transitions, per-tenant capacity isolation, labeled
degradation, and recovery within candidate RTO. Availability and RPO/RTO remain unmeasured
candidate objectives until representative drills pass.

## Production checklist

- [ ] Deadlines bound every dependency wait.
- [ ] Retry policy checks error type, idempotency, jitter, and budget.
- [ ] Breakers, bulkheads, and backpressure match failure domains.
- [ ] Unknown effects reconcile by durable key.
- [ ] Fallback preserves permissions, provenance, quality, and safety.
- [ ] Restore and recovery objectives are tested.

### Production implications

Operators need per-dependency policy ownership, capacity limits, breaker and queue signals,
and practiced recovery. Policy changes require canaries because a larger retry budget can
increase latency, cost, and outage amplification even when individual calls appear safer.

## Review questions

1. When does retry amplify an outage?
2. Why is compensation different from rollback?
3. What must a safe fallback preserve?

## Try it safely

Use supplied cards labeled healthy, slow, overload, denial, conflict, and failure. Draw one
per dependency call and apply the policy table. Success means no terminal error is retried and
all work stops inside deadline and attempt budgets.

## Common misunderstanding

Retries do not make distributed actions reliable by themselves. They can amplify overload or
repeat an effect unless durable records and idempotency make repetition safe.

## Recap and next step

- Classify before recovering.
- Bound time, attempts, queues, and concurrency.
- Isolate failures and label reduced service.
- Chapter 30 turns these states into privacy-safe operational signals.

## Design exercise

For model, retrieval, and publish dependencies, write a policy matrix and defend different
timeouts, bulkheads, and fallbacks. Include one irreversible effect and its reconciliation
plan.

## Hands-on lab

Run the durable crash/restart scenario in the
[offline companion](../../../case-study/northstar/README.md), which persists a synthetic
target receipt separately from worker state. Extend the fixture with a fake-clock circuit
breaker and bounded queues. Test closed, open,
half-open, failed probe, successful probe, hot tenant, queue redelivery, and unauthorized
fallback. Cleanup requires only deleting local synthetic files.

## Sources

- **SRC-137** - Google, [Handling Overload](https://sre.google/sre-book/handling-overload/). Resource cost, graceful degradation and per-customer limits; durable, checked 2026-11-27.
- **SRC-138** - Microsoft, [Service Bus message transfers, locks and settlement](https://learn.microsoft.com/en-us/azure/service-bus-messaging/message-transfers-locks-settlement). Explicit settlement, lock loss and redelivery; volatile, checked 2026-11-27.
- **SRC-135** - Microsoft, [Transactional Outbox with Azure Cosmos DB](https://learn.microsoft.com/en-us/azure/architecture/databases/guide/transactional-out-box-cosmos). Local state/event atomicity; evolving, checked 2026-11-27.

**Navigation:** [Previous: Chapter 28: Reference Architecture](28-reference-architecture.md) | [Module 07 overview](../README.md) | [Next: Chapter 30: Observability and site reliability engineering (SRE)](30-observability-and-sre.md)
