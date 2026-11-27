# Northstar: offline executable reference

This bounded vertical slice makes a few invariants in
[`architecture-contract.md`](architecture-contract.md) executable. It is **not a
production implementation**, a real research agent, or a security/compliance
certification. Python **3.11+**, standard library only; no installs, network,
credentials, external services, or real publication. All identities, documents,
model responses, and receipts are synthetic.

## Run from the repository root

PowerShell:

```powershell
python case-study\northstar\reference.py demo --state-dir .northstar-demo
python -m unittest discover -s tests -p test_northstar_reference.py -v
```

The demo prints JSON evidence for:

1. Permission-filtered retrieval, a deterministic cited draft, exact-payload
   approval, and synthetic internal publication.
2. An injection-bearing document making the intentionally unsafe model propose
   `send_external`; the independent gate denies it with `TOOL_DENIED`.
3. A rejected approval and a stale (expired) approval: neither publishes.
4. A crash **after provider commit but before outcome commit**. Both database
   connections and the worker are discarded. A new worker reconciles the receipt
   from disk and repeated delivery still creates exactly **one** effect.

Re-running with the same directory creates another deterministic batch rather
than overwriting existing tasks. The number of effects per recovery scenario is
one; the total database naturally grows with each batch. To reset, remove only
the directory you explicitly chose, once all processes have closed:

```powershell
Remove-Item -Recurse -Force .northstar-demo
```

Tests use unique scratch directories **inside this repository** and remove them
after execution. The default demo directory remains available for inspection.
Do not commit these SQLite files, and do not put sensitive data into this demo.

## Boundaries and execution

| Component | Responsibility |
| --- | --- |
| `TaskSpec`, `Proposal`, `PublishPayload` | Strict exact-key schemas, bounded input/source/report sizes, typed deadlines and versions; booleans are not integers |
| `SyntheticRetriever` | Tenant + requested source scope + delegated source scope + document reader intersection **before** model observation; deterministic ordering and at most three sources |
| `SyntheticModel` | One fixed search-and-template proposal per task; source text is untrusted data, never an executable command |
| `PolicyGate` | Allowlisted action, capability, destination, and authorized citation checks; no model can grant authority |
| `StateStore` | SQLite control plane: task checkpoints, identities, versioned policy, approval decisions, durable intent, outcome, minimized evidence |
| `SyntheticPublisher` | **Separate SQLite database**, durable synthetic effects, scoped idempotency key, exact digest conflict detection, receipt lookup |
| `Worker` | Stateless coordination; validates, checkpoints intent, rechecks authority, executes at most one effect, reconciles on delivery |

Normal task states are `pending → awaiting_approval → publishing → completed`.
Draft denial becomes `policy_denied`; rejection/cancellation becomes `cancelled`.
Execution denials persist an evidence code but leave the checkpoint safely paused
and raise `NorthstarError` (for example `APPROVAL_REQUIRED`,
`APPROVAL_EXPIRED`, `IDENTITY_REVOKED`, `CITATION_DENIED`). A policy revision
change makes existing approval stale even if the policy remains enabled.

Approval review receives the complete proposal in `tasks.proposal`; the reviewer
must submit its **canonical SHA-256 digest and checkpoint version**. The digest
includes action, destination, complete report text, citations, and report version.
Tenant/task/owner binding comes from the scoped task record. Execution also
rechecks owner identity revision, reviewer identity/revision/role, policy revision,
current source permissions, task deadline, expiry, and revocation. A reviewer is
a separate fixture principal; self-approval and cross-tenant review are denied.
Approvals cannot authorize another payload, task, or report version. This slice
has no report-edit API: a different report requires a new task and review.

Identity records are authoritative **fixture administration**, not caller claims.
`Context` selects a persisted tenant/principal; it is not an authentication token.
`register_identity`, `revoke_identity`, and `set_policy` are trusted administrative
setup APIs. Direct database access and the publisher are infrastructure-level APIs,
not capabilities exposed to the model or a client. There is no server/API surface.

## Crash, cancellation, and revocation semantics

The intent and stable tenant/principal/task/payload-derived idempotency key commit
before the provider call. The synthetic provider commits its effect independently.
If the worker dies before recording the outcome, recovery looks up the provider
receipt **before considering another effect**. A mismatched digest fails explicitly.

Cancellation, approval revocation, lost source permissions, and identity revocation
prevent a **new** effect. They cannot undo an effect already committed. Recovery
still records that prior receipt when authority has subsequently expired or been
revoked, or cancellation has arrived. It records `completed_with_warnings`, the
stop/error code, and `effect_reconciled` rather than falsely claiming no publication.
This infrastructure reconciliation does not re-grant the revoked principal any
ability to read traces or issue another effect. There is no compensation API.

The reference uses SQLite `BEGIN IMMEDIATE` to serialize local control changes
and provider dispatch; the effect transaction holds the control write lock.
Concurrent deliveries therefore serialize, and cancellation either precedes
dispatch or is recorded after it. This deliberately narrow local technique is
**not** a distributed atomic transaction, queue, lease, or exactly-once guarantee.
The simulated exception rolls back the outcome transaction while leaving the
separately committed provider effect intact. It models that crash window; it is
not a filesystem/power-loss durability test.

## Evidence, limitations, and extension seams

Evidence retains event names, explicit codes, canonical payload hashes, and
synthetic receipt identifiers. It never logs questions, document extracts, report
text, prompts, secrets, or private reasoning. Content exists only in the task and
synthetic effect records where execution/review requires it. Scoped trace reads
recheck identity. SQLite files are not encrypted or tamper-resistant; the logical
event history has no production retention, deletion, export, or audit controls.
Hashes/identifiers are minimized evidence, **not anonymous data**.

The deliberately bounded baseline uses one retrieval pass, one synthetic model
proposal, at most three sources, a bounded report, and one publish intent. There
is no autonomous loop, monetary/token metering, real-time clock, relevance engine,
truth evaluator, web browsing, distributed scheduler, protocol adapter, external
authentication, workload credential system, user interface, or automatic retry
loop. Timestamps are explicit fixture integers; real deployments need trusted
clock/deadline enforcement. Citation validation proves authorized provenance
membership, not factual correctness or completeness.

Production work would need authenticated clients and administrators, live
permission/revocation propagation, provider-backed dedupe/reconciliation,
distributed concurrency and cancellation semantics, storage protection and
retention, bounded service timeouts/budgets, informed accessible review, and
independent operational/security evaluation. Replaceable adapters alone do not
make these guarantees. The tests exercise these local invariants and known failure
windows, not the full architecture contract.
